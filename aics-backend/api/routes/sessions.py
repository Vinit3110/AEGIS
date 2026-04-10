"""
AICS Sessions API — POST /sessions and GET /sessions/{id}/*
"""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import EventSourceResponse
from core.session import create_session as create_new_session, get_session
from core.database import get_versioned_briefs, get_session_suggestions, delete_session as db_delete_session
from api.sse import stream_generator

router = APIRouter(prefix="/sessions", tags=["Sessions"])

@router.post("")
async def create_session():
    """Create a new interactive session."""
    session = await create_new_session()
    return {"session": session.model_dump()}

@router.get("")
async def list_sessions():
    """List all active sessions."""
    from core.database import get_all_sessions as db_get_all_sessions
    sessions = await db_get_all_sessions()
    return {"sessions": sessions}

@router.get("/{session_id}")
async def get_session_info(session_id: str):
    """Get session state and context."""
    session = await get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"session": session.model_dump()}

@router.get("/{session_id}/versions")
async def get_session_versions(session_id: str):
    """Get all versioned briefs for this session."""
    versions = await get_versioned_briefs(session_id)
    return {"versions": versions}

@router.get("/{session_id}/suggestions")
async def get_suggestions(session_id: str):
    """Get smart suggestions available for this session."""
    suggestions = await get_session_suggestions(session_id)
    return {"suggestions": suggestions}

@router.get("/{session_id}/stream")
async def sse_session_stream(session_id: str, request: Request):
    """Session-scoped Server-Sent Events stream."""
    return EventSourceResponse(stream_generator(request, session_id))

@router.delete("/{session_id}")
async def end_session(session_id: str):
    """End a session and clear its data."""
    await db_delete_session(session_id)
    return {"status": "deleted"}
