"""
AICS Health API — GET /health
"""

from fastapi import APIRouter
from datetime import datetime

from api.sse import get_subscriber_count
from services.actor_graph import get_graph_summary

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health():
    """Health check endpoint with system status."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "sse_subscribers": get_subscriber_count(),
        "actor_graph": get_graph_summary(),
    }
