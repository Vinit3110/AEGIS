"""
AICS Background Refinement Loop — Continually refines session briefs.
"""
import asyncio
from datetime import datetime
from config import settings
from core.database import get_latest_versioned_brief, get_all_sessions
from pipeline.orchestrator import pipeline_graph, OrchestratorState
from core.schemas import VersionedBrief

async def refinement_loop():
    """
    Background loop running every REFINEMENT_INTERVAL.
    Finds sessions that need progression (e.g. from v1 to v2, or v2 to v3)
    and pushes them through the remaining phases.
    """
    while True:
        await asyncio.sleep(settings.REFINEMENT_INTERVAL)
        
        try:
            sessions = await get_all_sessions()
            for session_dict in sessions:
                session_id = session_dict["session_id"]
                try:
                    latest_dict = await get_latest_versioned_brief(session_id)
                    if not latest_dict:
                        continue
                    
                    vbrief = VersionedBrief.model_validate(latest_dict)
                    if vbrief.version >= settings.MAX_BRIEF_VERSIONS:
                        continue
                    
                    # If last brief was Phase 1 (initial), we auto-trigger Phase 2
                    if vbrief.status == "initial":
                        initial_state = OrchestratorState(
                            events=vbrief.brief.top_events,
                            signals=[],
                            session_id=session_id,
                            phase=1,
                            preds=[],
                            gov_result=None,
                            meta_result=None
                        )
                        asyncio.create_task(pipeline_graph.ainvoke(initial_state))
                    
                    # If last brief was Phase 2 (refined), we auto-trigger Phase 3
                    elif vbrief.status == "refined":
                        initial_state = OrchestratorState(
                            events=vbrief.brief.top_events,
                            signals=[],
                            session_id=session_id,
                            phase=2,
                            preds=vbrief.brief.predictions,
                            gov_result=None,
                            meta_result=None
                        )
                        asyncio.create_task(pipeline_graph.ainvoke(initial_state))
                        
                except Exception as e:
                    print(f"[RefinementLoop] Error for session {session_id}: {e}")
        except Exception as e:
            print(f"[RefinementLoop] Global error: {e}")
