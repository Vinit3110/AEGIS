"""
AICS Pipeline Orchestrator — Master pipeline runner (LangGraph).

Sequences all agents through the core flow, updating versions progressively.
Phase 1: Fast basic brief (v1)
Phase 2: Add predictions & strategy (v2)
Phase 3: Full governance & meta-governance (v3)

Supports session-scoped routing.
"""

import asyncio
from typing import TypedDict, List, Optional
import uuid
from datetime import datetime

from langgraph.graph import StateGraph, START, END

from agents import (
    sentinel,
    analyst,
    correlator,
    predictor,
    strategist,
    governance,
    meta_governance,
    briefing,
)
from services import scorer, geocoder
from services.actor_graph import add_event_actors, get_avg_actor_capability
from services.suggestions import generate_suggestions
from core.schemas import (
    RawSignal, AnalyzedSignal, GovernanceResult, MetaGovernanceResult,
    VersionedBrief, StructuredOutput, StructuredBlock, Brief
)
from core.database import (
    store_analyzed_signal, store_event, store_brief, 
    store_versioned_brief, store_suggestion, get_latest_brief
)
from core.session import get_session, update_session
from api.sse import broadcast
from config import settings

_analyst_buffer: list[AnalyzedSignal] = []
_analyst_buffer_lock = asyncio.Lock()

async def push_to_analyst_buffer(signal: AnalyzedSignal):
    async with _analyst_buffer_lock:
        _analyst_buffer.append(signal)
        
async def pop_analyst_buffer() -> list[AnalyzedSignal]:
    async with _analyst_buffer_lock:
        snapshot = _analyst_buffer[:]
        _analyst_buffer.clear()
        return snapshot

class OrchestratorState(TypedDict):
    events: List
    signals: List
    session_id: str
    phase: int
    preds: List
    gov_result: Optional[GovernanceResult]
    meta_result: Optional[MetaGovernanceResult]


def build_structured_output(brief: Brief, phase: int) -> StructuredOutput:
    # Build insights from themes + key_insights instead of raw event summaries
    insights_data = {
        "themes": brief.themes,
        "key_insights": brief.key_insights,
        "top_events": [e.summary for e in brief.top_events],
    }

    return StructuredOutput(
        summary=StructuredBlock(content=brief.situation_summary, confidence=1.0 if phase > 1 else 0.5, phase=phase),
        insights=StructuredBlock(
            content=insights_data,
            confidence=brief.top_events[0].avg_confidence if brief.top_events else 0.5,
            phase=phase
        ),
        predictions=StructuredBlock(
            content={"scenarios": [p.model_dump() for p in brief.predictions]},
            confidence=0.7 if phase > 1 else 0.0,
            phase=phase
        ),
        actions=StructuredBlock(
            content=brief.recommended_actions,
            confidence=0.8 if phase > 2 else 0.4,
            phase=phase
        )
    )


async def generate_and_store_versioned_brief(
    events: list, preds: list, gov: GovernanceResult, meta: MetaGovernanceResult,
    phase: int, session_id: str, old_version: int = 0
):
    brief = await briefing.generate(events, preds, gov, meta, phase=phase)
    await store_brief(brief)
    
    version = old_version + 1
    status = "initial" if phase == 1 else ("refined" if phase == 2 else "final")
    blocks = build_structured_output(brief, phase)
    
    improvements = []
    if phase == 2:
        # Use actual prediction content instead of generic metadata
        pred_summaries = [p.description[:80] for p in preds[:3]] if preds else []
        if pred_summaries:
            improvements.append(f"Generated {len(preds)} grounded escalation scenarios")
            for ps in pred_summaries:
                improvements.append(f"Scenario: {ps}")
        improvements.append("Refined threat level via strategist critique loop")
    elif phase == 3:
        # Use actual governance findings instead of system metadata
        if gov.flagged_claims:
            for claim in gov.flagged_claims[:3]:
                improvements.append(f"Governance flag: {claim}")
        else:
            improvements.append("All claims passed governance validation")
        improvements.append(f"Final confidence: {meta.final_confidence:.0%} — {'Requires review' if meta.needs_review else 'Validated'}")

    sess = await get_session(session_id)
    suggestions = await generate_suggestions(brief, sess) if sess else []
    for s in suggestions:
        await store_suggestion(s)

    vbrief = VersionedBrief(
        version_id=str(uuid.uuid4()),
        session_id=session_id,
        brief=brief,
        version=version,
        status=status,
        improvements=improvements,
        created_at=datetime.utcnow(),
        blocks=blocks,
        meta={
            "total_events": len(events),
            "threat_level": brief.threat_level,
            "flagged_claims": gov.flagged_claims,
            "governance_status": "validated" if phase == 3 else "pending"
        },
        suggestions=suggestions
    )
    
    await store_versioned_brief(vbrief)
    if sess:
        sess.context_data["versions_generated"] = version
        sess.context_data["last_brief_id"] = brief.brief_id
        await update_session(sess)

    await broadcast("brief_update", vbrief.model_dump(mode='json'), session_id)
    return vbrief


async def node_phase1(state: OrchestratorState):
    events = state["events"]
    signals = state["signals"]
    session_id = state["session_id"]
    
    await broadcast("phase_update", {"phase": 1, "status": "started"}, session_id)
    if not events or state.get("phase", 0) >= 1:
        return {"phase": 1}

    for event in events:
        coords = await geocoder.geocode(event.location_string)
        if coords:
            event.lat, event.lon = coords

        event.threat_score = scorer.compute_threat_score(
            signal_type=signals[0].signal_type if signals else "military",
            frequency_spike=min(len(signals) / 10, 1.0),
            source_tier_avg=sum(s.tier for s in signals) / len(signals) if signals else 2.0,
            actor_capability=get_avg_actor_capability(event.actors),
        )
        add_event_actors(event.event_id, event.actors)
        await store_event(event)

    gov = GovernanceResult(confidence_score=0.5, flagged_claims=[], needs_review=False)
    meta = MetaGovernanceResult(final_confidence=0.5, needs_review=False, reason="Pending")

    await generate_and_store_versioned_brief(events, [], gov, meta, 1, session_id, old_version=0)
    await broadcast("phase_update", {"phase": 1, "status": "complete"}, session_id)
    return {"phase": 1}


async def node_phase2(state: OrchestratorState):
    events = state["events"]
    session_id = state["session_id"]
    
    if not events or state.get("phase", 0) >= 2:
        return {"preds": state.get("preds", []), "phase": 2}
    await broadcast("phase_update", {"phase": 2, "status": "started"}, session_id)



    # Feedback Loop: fetch latest brief's predictions to pass for historical context
    latest_brief = await get_latest_brief()
    past_predictions = []
    if latest_brief and "predictions" in latest_brief:
        past_predictions = latest_brief["predictions"]
        # Include original generation time so the model knows how old this prediction is
        for p in past_predictions:
            p["generated_at"] = latest_brief.get("generated_at", "")

    async def process_event(event):
        preds = await predictor.predict(event, past_predictions=past_predictions)
        return await strategist.critique(event, preds)

    # Run predictor/strategist loops concurrently for all events
    results = await asyncio.gather(*[process_event(e) for e in events])
    all_predictions = [p for r in results for p in r]

    gov = GovernanceResult(confidence_score=0.5, flagged_claims=[], needs_review=False)
    meta = MetaGovernanceResult(final_confidence=0.5, needs_review=False, reason="Pending")

    await generate_and_store_versioned_brief(events, all_predictions, gov, meta, 2, session_id, old_version=1)
    await broadcast("phase_update", {"phase": 2, "status": "complete"}, session_id)
    return {"preds": all_predictions, "phase": 2}


async def node_phase3(state: OrchestratorState):
    events = state["events"]
    all_predictions = state["preds"]
    session_id = state["session_id"]
    
    if not events:
        return {"phase": 3}
    await broadcast("phase_update", {"phase": 3, "status": "started"}, session_id)

    gov_results = await asyncio.gather(*[governance.validate(e, all_predictions) for e in events])
    
    all_flags = [flag for g in gov_results for flag in g.flagged_claims]
    avg_confidence = sum(g.confidence_score for g in gov_results) / len(gov_results) if gov_results else 0.5
    gov = GovernanceResult(
        confidence_score=avg_confidence, 
        flagged_claims=all_flags, 
        needs_review=any(g.needs_review for g in gov_results)
    )

    meta = await meta_governance.evaluate(gov)

    await generate_and_store_versioned_brief(events, all_predictions, gov, meta, 3, session_id, old_version=2)
    await broadcast("phase_update", {"phase": 3, "status": "complete"}, session_id)
    return {"gov_result": gov, "meta_result": meta, "phase": 3}


# Compile LangGraph
graph_builder = StateGraph(OrchestratorState)
graph_builder.add_node("phase1", node_phase1)
graph_builder.add_node("phase2", node_phase2)
graph_builder.add_node("phase3", node_phase3)

graph_builder.add_edge(START, "phase1")
graph_builder.add_edge("phase1", "phase2")
graph_builder.add_edge("phase2", "phase3")
graph_builder.add_edge("phase3", END)
pipeline_graph = graph_builder.compile()


async def cluster_loop():
    """Timer-driven orchestrator trigger."""
    while True:
        await asyncio.sleep(settings.CLUSTER_TRIGGER_INTERVAL)
        try:
            events = await correlator.run_clustering()
            if events:
                signals_snapshot = await pop_analyst_buffer()
                
                initial_state = OrchestratorState(
                    events=events,
                    signals=signals_snapshot,
                    session_id="global",
                    phase=0,
                    preds=[],
                    gov_result=None,
                    meta_result=None
                )
                
                await pipeline_graph.ainvoke(initial_state)
        except Exception as e:
            print(f"[ClusterLoop] Error: {e}")
