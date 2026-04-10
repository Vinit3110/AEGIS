import asyncio
from fastapi import APIRouter
from core.database import get_all_signals
from typing import Dict

from datetime import datetime, timedelta

router = APIRouter(prefix="/heatmap", tags=["Heatmap"])

_cache = {
    "data": None,
    "expires": datetime.min
}

@router.get("")
async def get_heatmap():
    """
    Returns aggregated signal intensity by coordinate grid.
    Used by the frontend Leaflet maps.
    Cached for 60 seconds to prevent DB lockout and redundant GIS mapping.
    """
    now = datetime.utcnow()
    if _cache["data"] is not None and now < _cache["expires"]:
        return _cache["data"]

    records = await get_all_signals(limit=200)
    
    cutoff = now - timedelta(hours=24)
    
    grid: Dict[str, dict] = {}
    max_intensity = 0.0

    for rec in records:
        lat = rec.get("lat")
        lon = rec.get("lon")
        
        if lat is None or lon is None:
            continue
            
        try:
            ts = datetime.fromisoformat(rec.get("timestamp", ""))
            ts = ts.replace(tzinfo=None)
            if ts < cutoff:
                continue
        except:
            pass # fallback if ts unparseable
            
        grid_lat = round(lat, 1)
        grid_lon = round(lon, 1)
        
        key = f"{grid_lat},{grid_lon}"
        
        urgency = float(rec.get("urgency_score", 0.5)) * 10
        tier = rec.get("tier", 3)
        tier_boost = 3 if tier == 1 else (2 if tier == 2 else 1)
        
        # We don't have frequency or exact source directly in analyzed_signal, 
        # but we do have source!
        source = rec.get("source", "")
        if source == "gdelt":
            source_weight = 1.5
        elif source == "rss":
            source_weight = 1.2
        elif source == "reddit":
            source_weight = 1.0
        else:
            source_weight = 1.0
            
        # Hardcoding pseudo frequency/recency since we are pulling sequential records
        intensity = (urgency * 8) + tier_boost + source_weight
        
        if key not in grid:
            grid[key] = {
                "lat": grid_lat,
                "lon": grid_lon,
                "intensity": intensity,
                "count": 1,
                "top_event": rec.get("text", "")[:100],
                "_max_local_intensity": intensity
            }
        else:
            grid[key]["intensity"] += intensity
            grid[key]["count"] += 1
            if intensity > grid[key]["_max_local_intensity"]:
                grid[key]["_max_local_intensity"] = intensity
                grid[key]["top_event"] = rec.get("text", "")[:100]
                
        if grid[key]["intensity"] > max_intensity:
            max_intensity = grid[key]["intensity"]

    # Normalization Pass
    results = []
    for cell in grid.values():
        if max_intensity > 0:
            cell["intensity"] = cell["intensity"] / max_intensity
        del cell["_max_local_intensity"]
        results.append(cell)

    _cache["data"] = results
    _cache["expires"] = now + timedelta(seconds=60)
    
    return results
