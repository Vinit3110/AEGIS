"""
AICS Correlator Agent — Embeddings + DBSCAN clustering (NO LLM).

Buffers analyzed signals, then clusters them into Events using
semantic similarity (cosine distance via DBSCAN).
"""

import uuid
import asyncio
from datetime import datetime

import numpy as np
from sklearn.cluster import DBSCAN

from services.embeddings import embed
from core.schemas import AnalyzedSignal, Event
from config import settings

_buffer: list[AnalyzedSignal] = []
_buffer_lock = asyncio.Lock()

async def add(signal: AnalyzedSignal):
    """Add an analyzed signal to the clustering buffer."""
    async with _buffer_lock:
        _buffer.append(signal)

async def run_clustering() -> list[Event]:
    """
    Run DBSCAN clustering on all buffered signals.
    Returns a list of Event objects (clusters + singletons).
    Clears the buffer after processing.
    """
    async with _buffer_lock:
        if len(_buffer) < 2:
            return []
        signals = _buffer.copy()
        _buffer.clear()

    # Embed all signal texts
    texts = [s.summary or s.text for s in signals]
    vectors = embed(texts)

    # DBSCAN with cosine metric — eps=0.25 means signals within
    # cosine distance 0.25 are considered neighbors
    clustering = DBSCAN(
        eps=settings.DBSCAN_EPS,
        min_samples=settings.DBSCAN_MIN_SAMPLES,
        metric="cosine",
    ).fit(vectors)

    labels = clustering.labels_

    # Group signals by cluster label
    clusters: dict[str, list[AnalyzedSignal]] = {}
    for i, label in enumerate(labels):
        if label == -1:
            key = f"singleton_{i}"
        else:
            key = str(label)
        if key not in clusters:
            clusters[key] = []
        clusters[key].append(signals[i])

    # Build Event objects from clusters
    events: list[Event] = []
    for key, sigs in clusters.items():
        actors = list(set(a for s in sigs for a in s.actors))
        avg_conf = sum(s.confidence for s in sigs) / len(sigs)

        # Pick the best summary (highest confidence signal)
        best = max(sigs, key=lambda s: s.confidence)

        # Propagate lat/lon from the best geo-tagged signal in the cluster
        geo_sig = next((s for s in sigs if s.lat is not None and s.lon is not None), None)
        event_lat = geo_sig.lat if geo_sig else None
        event_lon = geo_sig.lon if geo_sig else None

        event = Event(
            event_id=str(uuid.uuid4()),
            signal_ids=[s.id for s in sigs],
            summary=best.summary,
            location_string=best.location_string,
            lat=event_lat,
            lon=event_lon,
            actors=actors,
            signal_count=len(sigs),
            avg_confidence=round(avg_conf, 3),
            is_weak_signal=key.startswith("singleton"),
            source_urls=list(set(s.url for s in sigs if s.url))
        )
        events.append(event)

    return events
