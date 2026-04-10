"""
AICS Brief API — GET /brief + POST /brief/trigger
"""

import asyncio
from typing import Optional
from fastapi import APIRouter
from core.database import get_latest_brief, get_latest_versioned_brief
from pipeline.orchestrator import pipeline_graph, OrchestratorState

router = APIRouter(prefix="/brief", tags=["Brief"])

@router.get("")
async def get_brief(session_id: Optional[str] = None):
    """Return the most recent intelligence brief."""
    if session_id:
        brief = await get_latest_versioned_brief(session_id)
    else:
        brief = await get_latest_brief()
        
    if brief is None:
        return {"message": "No briefs generated yet", "brief": None}
    return {"brief": brief}

@router.post("/trigger")
async def trigger_brief(session_id: Optional[str] = None):
    """
    Manually trigger a pipeline run to start a new brief or session brief.
    We just call run_phase1 global or session scoped, which will process the current buffer
    or force a clustering of existing signals.
    """
    from pipeline.orchestrator import _analyst_buffer
    
    signals = _analyst_buffer[:] # in real app we'd fetch from DB for the session
    if not signals:
        # fetch recent signals from DB
        from core.database import get_all_signals
        from core.schemas import AnalyzedSignal
        raws = await get_all_signals(10)
        # We need AnalyzedSignals, to cheat we just cast them if they have signal_type inside DB,
        # but simpler is to let orchestrator cluster what it has.
        from agents.correlator import run_clustering
        events = await run_clustering()
        if events:
            # Send them right to phase 1 logic
            from pipeline.orchestrator import generate_and_store_versioned_brief, broadcast
            from core.schemas import GovernanceResult, MetaGovernanceResult
            
            gov = GovernanceResult(confidence_score=0.5, flagged_claims=["Pending"], needs_review=True)
            meta = MetaGovernanceResult(final_confidence=0.5, needs_review=True, reason="Pending")
            
            sid = session_id or "global"
            await broadcast("phase_update", {"phase": 1, "status": "started"}, sid)
            await generate_and_store_versioned_brief(events, [], gov, meta, 1, sid, 0)
            await broadcast("phase_update", {"phase": 1, "status": "complete"}, sid)
            
            return {"status": "triggered", "events_queued": len(events)}

    else:
        sid = session_id or "global"
        
        # Build initial struct
        initial_state = OrchestratorState(
            events=[], # No events yet, but normally would fetch
            signals=signals,
            session_id=sid,
            phase=0,
            preds=[],
            gov_result=None,
            meta_result=None
        )
        
        asyncio.create_task(pipeline_graph.ainvoke(initial_state))
        return {"status": "triggered", "signals_processed": len(signals)}
