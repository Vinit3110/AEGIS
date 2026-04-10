"""
AICS Predictor Agent — Call #2: Escalation Scenarios.

Takes an Event and generates 3 escalation scenarios with probabilities
and timeframes.
"""

from typing import List
from pydantic import BaseModel

from langchain_core.prompts import ChatPromptTemplate
from core.schemas import Event, EscalationScenario
from services.llm_service import llm

class PredictorOutput(BaseModel):
    scenarios: List[EscalationScenario]

SYSTEM_PROMPT = """You are a conflict escalation analyst.
Given an event summary, actors, and location, predict 3 possible escalation scenarios."""

prompt_template = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Event: {summary}\nActors: {actors}\nLocation: {location}\nSignal count: {signal_count}\nThreat score: {threat_score}")
])

async def predict(event: Event) -> list[EscalationScenario]:
    """Generate escalation scenarios for an event."""
    prompt = prompt_template.invoke({
        "summary": event.summary,
        "actors": str(event.actors),
        "location": event.location_string,
        "signal_count": event.signal_count,
        "threat_score": event.threat_score
    })

    try:
        response: PredictorOutput | None = await llm.generate_structured(
            prompt=prompt,
            schema=PredictorOutput,
            tier="8b",
            max_tokens=300,
            use_cache=True
        )
        
        if not response:
            return []
            
        return response.scenarios
    except Exception as e:
        print(f"[Predictor] Error: {e}")
        return []
