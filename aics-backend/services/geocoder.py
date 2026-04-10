"""
AICS Geocoder Service — Nominatim location → lat/lon resolution.
Uses aiohttp for async HTTP requests with a polite User-Agent header.
"""

import aiohttp
import asyncio

# Simple in-memory cache to avoid hammering Nominatim for repeated locations
_cache: dict[str, tuple[float, float] | None] = {}


async def geocode(location_string: str) -> tuple[float, float] | None:
    """
    Resolve a location string to (lat, lon) via Nominatim.
    Returns None if the location cannot be resolved.
    """
    if not location_string or not location_string.strip():
        return None

    location_string = location_string.strip()

    # Check cache first
    if location_string in _cache:
        return _cache[location_string]

    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": location_string, "format": "json", "limit": 1}
    headers = {"User-Agent": "AICS-Backend/1.0 (conflict-prediction-system)"}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, headers=headers) as r:
                data = await r.json()
                if data:
                    result = (float(data[0]["lat"]), float(data[0]["lon"]))
                    _cache[location_string] = result
                    return result
    except Exception as e:
        print(f"Geocoder error for '{location_string}': {e}")

    _cache[location_string] = None
    return None
