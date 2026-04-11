"""
AICS Predictor Agent — Call #2: Escalation Scenarios.

Takes an Event and generates up to 3 grounded escalation scenarios.
Enforces strict cause->mechanism->outcome reasoning chains,
priority rules (with justification), feedback loop output structures,
and hard token caps.
"""

from typing import List, Literal, Optional
from pydantic import BaseModel

from langchain_core.prompts import ChatPromptTemplate
from core.schemas import Event, EscalationScenario, PredictionUpdate
from services.llm_service import llm

class PredictorOutput(BaseModel):
    scenarios: List[EscalationScenario]

SYSTEM_PROMPT = """You are a conflict escalation analyst.
Given a specific event with its actors, location, and supporting signals, predict up to 3 possible escalation scenarios.

STRICT NEGATIVE CONSTRAINTS (DO NOT USE):
- "may increase", "could lead to", "monitor the situation", "stay vigilant", "increase awareness", "tensions may rise"

RULES for PREDICTIONS:
1. HARD CAPS: MAX 3 PREDICTIONS. Each reasoning block MUST be <= 3 sentences.
2. LINKED THEMES ONLY: Each prediction MUST reference an existing event theme by name.
3. CAUSAL REASONING CHAIN: Reasoning must explicitly follow: Cause (trigger signal) -> Mechanism (how it changes) -> Outcome (what happens).
4. TIMEFRAME: Specify a clear timeframe (e.g., "within 7-14 days"). Describe concrete events.
5. PRIORITY & JUSTIFICATION:
   - High = high impact + near-term
   - Medium = either high impact OR near-term
   - Low = neither
   - MUST provide a 1-sentence priority_justification.
6. EXPLICIT CONFIDENCE SCORING (<0.4 weak, 0.4-0.7 moderate, >0.7 strong).

FEEDBACK LOOP LOGIC:
You may receive historical predictions. For each relevant past prediction:
- If new signals strengthen, weaken, or contradict it, generate a `prediction_update` block.
- Adjust new_confidence vs previous_confidence.
- Explicitly state `change_reason` detailing the mechanism shift.
- If no historical context connects, leave prediction_update null/empty."""

prompt_template = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", """Event Summary: {summary}
Actors Involved: {actors}
Location: {location}
Number of corroborating signals: {signal_count}
Current threat assessment: {threat_score}

HISTORICAL PREDICTIONS TO EVALUATE:
{historical}

Generate <= 3 specific, grounded scenarios following causal mechanism rules.""")
])

async def predict(event: Event, past_predictions: Optional[List[dict]] = None) -> list[EscalationScenario]:
    """Generate grounded escalation scenarios for an event, outputting feedback visibility."""
    past_preds_str = "None"
    if past_predictions:
        import json
        past_preds_str = json.dumps(past_predictions, default=str)

    prompt = prompt_template.invoke({
        "summary": event.summary,
        "actors": str(event.actors),
        "location": event.location_string,
        "signal_count": event.signal_count,
        "threat_score": event.threat_score,
        "historical": past_preds_str
    })

    try:
        response: PredictorOutput | None = await llm.generate_structured(
            prompt=prompt,
            schema=PredictorOutput,
            tier="8b",
            max_tokens=600,
            use_cache=True
        )
        
        if not response:
            return []
            
        return response.scenarios[:3]
    except Exception as e:
        print(f"[Predictor] Error: {e}")
        return []
