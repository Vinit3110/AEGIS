"""
AICS Events API — GET /events
"""

from fastapi import APIRouter

from core.database import get_all_events

router = APIRouter(prefix="/events", tags=["Events"])


@router.get("")
async def list_events(limit: int = 50):
    """Return recent correlated events from the database."""
    events = await get_all_events(limit=limit)
    return {"events": events, "count": len(events)}
