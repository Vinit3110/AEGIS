"""
AICS Signals API — GET /signals + GET /signals/search + SSE /signals/stream
"""

from fastapi import APIRouter, Request, Query
from sse_starlette.sse import EventSourceResponse

from core.database import get_all_signals, search_signals
from api.sse import stream_generator

router = APIRouter(prefix="/signals", tags=["Signals"])


@router.get("")
async def list_signals(limit: int = 50):
    """Return recent raw signals from the database."""
    signals = await get_all_signals(limit=limit)
    return {"signals": signals, "count": len(signals)}


@router.get("/search")
async def search(q: str = Query("", min_length=2), limit: int = 20):
    """Search historical signals by keyword across summary, text, location, actors."""
    if not q.strip():
        return {"signals": [], "count": 0, "query": q}
    results = await search_signals(q, limit=limit)
    return {"signals": results, "count": len(results), "query": q}


@router.get("/stream")
async def signal_stream(request: Request):
    """SSE stream of real-time signal and brief updates."""
    return EventSourceResponse(stream_generator(request))
