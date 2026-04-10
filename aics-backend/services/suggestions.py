"""
AICS Suggestion Engine — Generates smart 'Try this next' suggestions.
"""
import uuid
from core.schemas import Suggestion, Brief, Session

async def generate_suggestions(brief: Brief, session: Session) -> list[Suggestion]:
    """Analyze the brief and session context to generate smart next-action prompts."""
    suggestions = []
    
    # 1. Investigate Region (if there are events with low confidence)
    weak_locations = set()
    for e in brief.top_events:
        if e.avg_confidence < 0.6 and e.location_string:
            weak_locations.add(e.location_string)
    
    for loc in list(weak_locations)[:2]:
        suggestions.append(Suggestion(
            id=str(uuid.uuid4()),
            session_id=session.session_id,
            brief_id=brief.brief_id,
            type="explore_region",
            prompt=f"Deep dive into signals from {loc}",
            reason=f"Detected events in {loc} with low confidence."
        ))

    # 2. What-If Scenario (if threat level is HIGH or CRITICAL)
    if brief.threat_level in ("HIGH", "CRITICAL"):
        suggestions.append(Suggestion(
            id=str(uuid.uuid4()),
            session_id=session.session_id,
            brief_id=brief.brief_id,
            type="what_if",
            prompt=f"Simulate escalation scenarios for high threat events",
            reason="Current threat level warrants simulation."
        ))
        
    # 3. Related Actors (if there are prominent actors)
    actors = set()
    for e in brief.top_events:
        actors.update(e.actors)
    
    if len(actors) >= 2:
        top_actor = list(actors)[0]
        suggestions.append(Suggestion(
            id=str(uuid.uuid4()),
            session_id=session.session_id,
            brief_id=brief.brief_id,
            type="related_actors",
            prompt=f"Analyze network connections for {top_actor}",
            reason=f"{top_actor} appears centrally in recent events."
        ))

    # 4. Deeper verification (if there are flagged claims)
    if brief.flagged_claims:
        suggestions.append(Suggestion(
            id=str(uuid.uuid4()),
            session_id=session.session_id,
            brief_id=brief.brief_id,
            type="deeper_analysis",
            prompt="Run enhanced governance validation on flagged claims",
            reason="Governance flagged potential hallucinations."
        ))
        
    # Fallback default
    if not suggestions:
        suggestions.append(Suggestion(
            id=str(uuid.uuid4()),
            session_id=session.session_id,
            brief_id=brief.brief_id,
            type="refine_query",
            prompt="Wait for more signals to arrive",
            reason="System needs more data to form definitive conclusions."
        ))

    return suggestions[:3] # Return top 3
