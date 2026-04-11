"""
AICS Batched Ingestion Pipeline.
Replaces async queue with a linear Fetch -> Normalize -> Dedup -> Enrich -> Agents run.
"""
import asyncio
from datetime import datetime
from typing import List, Dict, Any

from ingestors.fetchers import fetch_rss, fetch_reddit, fetch_gdelt, fetch_gnews
from ingestors.telegram_monitor import fetch_telegram
from ingestors.normalization import normalize, deduplicate
from core.schemas import RawSignal, AnalyzedSignal
from core.database import store_raw_signal, store_analyzed_signal
from api.sse import broadcast

async def run_pipeline() -> List[AnalyzedSignal]:
    """
    Main ingestion execution run.
    Must be called from an async context so it doesn't block the ASGI loop.
    """
    # 1. Fetchers
    print("[Pipeline] Fetching data...")
    # Wrap sync fetchers in threads if needed, or just let them block briefly
    loop = asyncio.get_event_loop()
    data = []
    
    rss_data, reddit_data, gdelt_data, gnews_data, telegram_data = await asyncio.gather(
        fetch_rss(),
        fetch_reddit(),
        fetch_gdelt(),
        fetch_gnews(),
        fetch_telegram(),
    )
    
    data.extend(rss_data)
    data.extend(reddit_data)
    data.extend(gdelt_data)
    data.extend(gnews_data)
    data.extend(telegram_data)
    
    print(f"[Pipeline] Fetched {len(data)} items total.")

    # 2. Normalize
    normalized = [normalize(x) for x in data]

    # 3. Deduplicate
    unique = deduplicate(normalized)
    
    # 4. Fair interleave: ensure each source gets representation before capping
    MAX_ENRICH = 10
    by_source: dict[str, list] = {}
    for item in unique:
        by_source.setdefault(item["source"], []).append(item)
    
    interleaved = []
    source_lists = list(by_source.values())
    max_len = max((len(lst) for lst in source_lists), default=0)
    for i in range(max_len):
        for lst in source_lists:
            if i < len(lst):
                interleaved.append(lst[i])
    unique = interleaved[:MAX_ENRICH]
    
    print(f"[Pipeline] Deduplicated to {len(unique)} unique items (interleaved from {len(by_source)} sources).")

    # Convert unique items to RawSignals
    raw_signals = []
    for u in unique:
        raw_signals.append(RawSignal(
            id=u["id"],
            source=u["source"],
            tier={"gdelt": 1, "rss": 1, "gnews": 2, "telegram": 2, "reddit": 3}.get(u["source"], 3),
            timestamp=datetime.utcnow(),
            text=u.get("content", ""),
            url=u["url"],
            urgency_score=0.0,
            is_early_signal=False
        ))

    # Pre-LLM Batching via Cosine Similarity
    import numpy as np
    from services.embeddings import embed
    from agents.analyst import analyze

    print(f"[Pipeline] Running Pre-LLM Batching...")
    texts = [rs.text[:200] for rs in raw_signals]
    if texts:
        vectors = embed(texts)
    else:
        vectors = np.array([])

    clusters = [] # list of lists of indices
    visited = set()
    
    for i, v1 in enumerate(vectors):
        if i in visited: continue
        cluster = [i]
        visited.add(i)
        for j, v2 in enumerate(vectors):
            if j in visited: continue
            if np.dot(v1, v2) > 0.90:
                cluster.append(j)
                visited.add(j)
        clusters.append(cluster)

    analyzed_signals = []
    print(f"[Pipeline] Formed {len(clusters)} clusters for {len(unique)} signals.")

    # Call Analyst exactly once per cluster
    from services.geocoder import geocode
    for cluster_indices in clusters:
        rep_idx = cluster_indices[0]
        rep_raw = raw_signals[rep_idx]
        
        analyzed_rep = await analyze(rep_raw)
        
        if analyzed_rep and analyzed_rep.location_string:
            coords = await geocode(analyzed_rep.location_string)
            if coords:
                lat, lon = coords
                if -90 <= lat <= 90 and -180 <= lon <= 180:
                    analyzed_rep.lat = lat
                    analyzed_rep.lon = lon
                    
        if not analyzed_rep:
            analyzed_rep = AnalyzedSignal(
                **rep_raw.model_dump(),
                signal_type="civilian",
                actors=[],
                location_string="",
                confidence=0.3,
                summary=rep_raw.text[:200]
            )

        # Fan out to cluster
        for idx in cluster_indices:
            member_raw = raw_signals[idx]
            sig = AnalyzedSignal(
                **member_raw.model_dump(),
                signal_type=analyzed_rep.signal_type,
                actors=analyzed_rep.actors,
                location_string=analyzed_rep.location_string,
                lat=analyzed_rep.lat,
                lon=analyzed_rep.lon,
                confidence=analyzed_rep.confidence,
                summary=analyzed_rep.summary,
            )
            analyzed_signals.append(sig)

            await store_analyzed_signal(sig)
            
            await broadcast("new_signal", {
                "id": sig.id,
                "source": sig.source,
                "text": sig.text[:200],
                "urgency": sig.urgency_score,
                "timestamp": sig.timestamp.isoformat(),
                "location": sig.location_string,
                "lat": sig.lat,
                "lon": sig.lon
            })

            await broadcast("signal_analyzed", {
                "id": sig.id,
                "signal_type": sig.signal_type,
                "actors": sig.actors,
                "location": sig.location_string,
                "confidence": sig.confidence,
            })
            
    return analyzed_signals
