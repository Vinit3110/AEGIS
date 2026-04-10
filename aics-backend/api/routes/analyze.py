import asyncio
import uuid
from typing import Optional
from fastapi import APIRouter, Request
from fastapi.responses import EventSourceResponse
from pydantic import BaseModel
from datetime import datetime

from core.session import create_session as create_new_session, get_session
from core.database import get_latest_versioned_brief
from api.sse import stream_generator

router = APIRouter(prefix="", tags=["Analyze New API"])

class AnalyzeRequest(BaseModel):
    summary: str
    location: str = ""
    actors: list[str] = []


def _flatten_actions(actions_raw) -> list:
    """Normalize actions from either a dict of lists or a flat list into a flat string list."""
    if isinstance(actions_raw, dict):
        return [a for group in actions_raw.values() if isinstance(group, list) for a in group]
    if isinstance(actions_raw, list):
        return actions_raw
    return []


def adapt_old_to_new(versioned_brief_dict: dict) -> dict:
    """Map the VersionedBrief into the strictly locked schema."""
    if not versioned_brief_dict:
        return {
            "status": "processing",
            "stage": "starting",
            "summary": "",
            "signals": [],
            "insights": [],
            "predictions": [],
            "actions": []
        }
        
    status_map = {
        "initial": "processing",
        "refined": "processing",
        "final": "complete"
    }
    stage_map = {
        "initial": "analyzing",
        "refined": "strategizing",
        "final": "final"
    }
    
    st = versioned_brief_dict.get("status", "initial")
    blocks = versioned_brief_dict.get("blocks", {})
    
    return {
        "status": status_map.get(st, "processing"),
        "stage": stage_map.get(st, "analyzing"),
        "summary": blocks.get("summary", {}).get("content", ""),
        "signals": blocks.get("insights", {}).get("content", {}).get("top_events", []),
        "insights": versioned_brief_dict.get("improvements", []),
        "predictions": blocks.get("predictions", {}).get("content", {}).get("scenarios", []),
        "actions": _flatten_actions(blocks.get("actions", {}).get("content", []))
    }


@router.post("/analyze")
async def analyze_scenario(scenario: AnalyzeRequest):
    """
    New locked endpoint for interactive analysis.
    Returns fast initial response (id, summary) and streams rest.
    """
    from core.schemas import Event
    from pipeline.orchestrator import generate_and_store_versioned_brief, broadcast
    from agents import predictor, strategist, governance, meta_governance, briefing
    from core.schemas import GovernanceResult, MetaGovernanceResult
    
    session = await create_new_session()
    sid = session.session_id

    event = Event(
        event_id=str(uuid.uuid4()),
        signal_ids=[],
        summary=scenario.summary,
        location_string=scenario.location,
        lat=None,
        lon=None,
        actors=scenario.actors,
        signal_count=1,
        avg_confidence=0.5,
    )

    # 1. Fast preliminary response:
    gov_temp = GovernanceResult(confidence_score=0.5, flagged_claims=["Pending"], needs_review=True)
    meta_temp = MetaGovernanceResult(final_confidence=0.5, needs_review=True, reason="Pending")
    
    # Store initial V1 to database synchronously before returning so polling works
    vbrief = await generate_and_store_versioned_brief(
        events=[event], 
        preds=[], 
        gov=gov_temp, 
        meta=meta_temp, 
        phase=1, 
        session_id=sid,
        old_version=0
    )

    # 2. Fire background task for deep analysis (Phase 3 equivalent)
    async def deep_background_worker():
        await asyncio.sleep(0.5) # Give the client time to connect to SSE
        await broadcast("stage", {"stage": "strategizing"}, sid)
        
        preds = await predictor.predict(event)
        preds = await strategist.critique(event, preds)
        
        await broadcast("stage", {"stage": "governance"}, sid)
        
        gov = await governance.validate(event, preds)
        meta = await meta_governance.evaluate(gov)
        
        final_brief = await generate_and_store_versioned_brief(
            events=[event], 
            preds=preds, 
            gov=gov, 
            meta=meta, 
            phase=3, 
            session_id=sid,
            old_version=vbrief.version
        )
        await broadcast("final", adapt_old_to_new(final_brief.model_dump()), sid)

    asyncio.create_task(deep_background_worker())

    return {
        "session_id": sid,
        "summary": vbrief.blocks.summary.content,
        "signals": [event.summary] # Initial signals list
    }


@router.get("/stream/{session_id}")
async def get_stream(session_id: str, request: Request):
    """Locked schema SSE stream."""
    return EventSourceResponse(stream_generator(request, session_id))


@router.get("/result/{session_id}")
async def get_result(session_id: str):
    """Returns the locked schema response for the given session."""
    vbrief_dict = await get_latest_versioned_brief(session_id)
    if not vbrief_dict:
        return {"error": "Session Not Found"}
    
    return adapt_old_to_new(vbrief_dict)
