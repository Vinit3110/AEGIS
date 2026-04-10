"""
AICS Simulate API — POST /simulate (what-if engine)
"""

import uuid
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

from core.schemas import Event
from agents import predictor, strategist, governance, meta_governance, briefing

router = APIRouter(prefix="/simulate", tags=["Simulate"])


class SimulationRequest(BaseModel):
    """What-if scenario input."""
    summary: str
    location: str = ""
    actors: list[str] = []
    session_id: Optional[str] = None


@router.post("")
async def simulate(scenario: SimulationRequest):
    """
    What-if engine — takes a hypothetical scenario and runs the
    full agent chain (Predictor → Strategist → Governance →
    Meta-Governance → Briefing) to produce a speculative brief.
    """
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

    # Fast initial fake response
    from pipeline.orchestrator import generate_and_store_versioned_brief
    sid = scenario.session_id or "global"

    # Run full agent chain
    preds = await predictor.predict(event)
    preds = await strategist.critique(event, preds)
    gov = await governance.validate(event, preds)
    meta = await meta_governance.evaluate(gov)
    
    # Generate a versioned brief directly at phase 3
    vbrief = await generate_and_store_versioned_brief(
        events=[event], 
        preds=preds, 
        gov=gov, 
        meta=meta, 
        phase=3, 
        session_id=sid,
        old_version=0
    )

    return {
        "simulation": True,
        "brief": vbrief.model_dump(),
        "suggestions": [s.model_dump() for s in vbrief.suggestions]
    }
