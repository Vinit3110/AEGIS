"""
AICS SSE Broadcaster — Server-Sent Events event distribution.

Manages a list of subscriber queues and broadcasts events to all
connected SSE clients in real time.
"""

import asyncio
import json
from starlette.requests import Request
from typing import Optional

_global_subscribers: list[asyncio.Queue] = []
_session_subscribers: dict[str, list[asyncio.Queue]] = {}
_session_last_event: dict[str, dict] = {}


async def broadcast(event_type: str, data: dict, session_id: Optional[str] = None):
    """
    Broadcast an event to connected SSE subscribers.
    If session_id is given, broadcasts only to that session.
    Else, broadcasts to all global subscribers.
    """
    payload = {
        "event": event_type,
        "data": json.dumps(data, default=str)
    }
    
    targets = []
    if session_id:
        _session_last_event[session_id] = payload
        targets = _session_subscribers.get(session_id, [])
    else:
        # If it's a global event, we broadcast to global ones,
        # plus maybe to all session specific ones too?
        # Actually, let's keep it clean: if no session_id, broadcast to global only,
        # or maybe we want global events to reach everyone. Let's broadcast to globally connected ones.
        targets = _global_subscribers

    dead = []
    for q in targets:
        try:
            q.put_nowait(payload)
        except asyncio.QueueFull:
            dead.append(q)

    # Clean up dead subscribers
    for q in dead:
        try:
            targets.remove(q)
        except ValueError:
            pass


async def stream_generator(request: Request, session_id: Optional[str] = None):
    """
    Async generator that yields SSE events for a client.
    """
    q: asyncio.Queue = asyncio.Queue(maxsize=100)
    
    if session_id:
        if session_id not in _session_subscribers:
            _session_subscribers[session_id] = []
        _session_subscribers[session_id].append(q)
        
        if session_id in _session_last_event:
            q.put_nowait(_session_last_event[session_id])
    else:
        _global_subscribers.append(q)
        
    try:
        while True:
            if await request.is_disconnected():
                break
            try:
                payload = await asyncio.wait_for(q.get(), timeout=30)
                yield f"event: {payload['event']}\ndata: {payload['data']}\n\n"
            except asyncio.TimeoutError:
                # Keepalive ping
                yield "event: ping\ndata: ping\n\n"
    finally:
        if session_id and session_id in _session_subscribers:
            if q in _session_subscribers[session_id]:
                _session_subscribers[session_id].remove(q)
            if not _session_subscribers[session_id]:
                del _session_subscribers[session_id]
        else:
            if q in _global_subscribers:
                _global_subscribers.remove(q)


def get_subscriber_count() -> int:
    """Return the number of active SSE subscribers."""
    total = len(_global_subscribers)
    for sub_list in _session_subscribers.values():
        total += len(sub_list)
    return total
