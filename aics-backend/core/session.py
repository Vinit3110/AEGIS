"""
AICS Session Management — Handles user sessions and progressive context.
"""
import uuid
import asyncio
from datetime import datetime
from core.schemas import Session
from core.database import store_session, get_session as db_get_session, delete_session as db_delete_session
from config import settings

_active_sessions: dict[str, Session] = {}

async def create_session() -> Session:
    """Create a new interactive session."""
    session_id = str(uuid.uuid4())
    now = datetime.utcnow()
    session = Session(
        session_id=session_id,
        created_at=now,
        last_active=now,
        context_data={
            "signals_processed": 0,
            "events_analyzed": 0,
            "versions_generated": 0,
            "queries": []
        }
    )
    _active_sessions[session_id] = session
    await store_session(session)
    return session

async def get_session(session_id: str) -> Session | None:
    """Retrieve an active session, falling back to database."""
    if session_id in _active_sessions:
        session = _active_sessions[session_id]
        session.last_active = datetime.utcnow()
        return session
    
    # Try db
    row = await db_get_session(session_id)
    if row:
        session = Session(
            session_id=row["session_id"],
            created_at=datetime.fromisoformat(row["created_at"]),
            last_active=datetime.utcnow(),
            context_data=row["context_data"]
        )
        _active_sessions[session_id] = session
        return session
    
    return None

async def update_session(session: Session) -> None:
    """Update a session's last active time and persist to database."""
    session.last_active = datetime.utcnow()
    _active_sessions[session.session_id] = session
    await store_session(session)

async def cleanup_loop():
    """Background task to remove idle sessions."""
    while True:
        await asyncio.sleep(600)  # Check every 10 min
        now = datetime.utcnow()
        expired = []
        for sid, sess in _active_sessions.items():
            if (now - sess.last_active).total_seconds() > settings.SESSION_TTL_SECONDS:
                expired.append(sid)
        
        for sid in expired:
            del _active_sessions[sid]
            # Optionally leave them in DB, or delete. Let's just remove from memory to save RAM.
