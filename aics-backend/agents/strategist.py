"""
AICS Strategist Agent — Call #3: Critique Loop.

A skeptical senior strategist reviews the predictor's output.
Rejects shallow, non-causal, or unanchored output as part of a
strict intelligence quality threshold.
"""

from typing import List, Optional
from pydantic import BaseModel

from langchain_core.prompts import ChatPromptTemplate
from core.schemas import Event, EscalationScenario
from services.llm_service import llm

class StrategistOutput(BaseModel):
    ok: bool
    critique: str
    revised_scenarios: Optional[List[EscalationScenario]] = []

SYSTEM_PROMPT = """You are a skeptical senior strategist reviewing a junior analyst's escalation predictions.

Your job is to check each prediction against the source event and strict MINIMUM QUALITY THRESHOLDS.
REJECT the prediction (set ok=false) if ANY of these are true:
1. SHALLOW LOGIC/OBVIOUS: The reasoning is obvious, restates the input, or makes no new inference. A second-order implication is missing or trivial.
2. NO MECHANISM: The reasoning does not include a clear 'Cause->Mechanism->Outcome' chain.
3. UNANCHORED: Not tied to a specific actor or event.
4. UNJUSTIFIED CONFIDENCE: Confidence score is high but not matched by strong multi-signal support.
5. GENERIC: Uses banned phrases ("may increase", "tensions may rise", "monitor the situation").

If ALL scenarios pass these checks, set "ok" to true.
If ANY fail, set "ok" to false, write a specific critique, and provide <= 3 revised_scenarios fixing the problems.

Revised scenarios MUST:
- Be <= 3 sentences of reasoning.
- Use concrete language, clear timeframes, causal mechanisms, and Priority justification."""

prompt_template = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Event: {event}\nScenarios to review: {scenarios}")
])

async def critique(
    event: Event, scenarios: list[EscalationScenario]
) -> list[EscalationScenario]:
    """Run up to 2 critique loops. Return <= 3 scenarios."""
    for loop_num in range(2):
        prompt = prompt_template.invoke({
            "event": event.summary,
            "scenarios": str([s.model_dump() for s in scenarios])
        })

        try:
            response: StrategistOutput | None = await llm.generate_structured(
                prompt=prompt,
                schema=StrategistOutput,
                tier="8b",
                max_tokens=300,
                use_cache=True
            )
            
            if not response:
                return scenarios[:3]
                
            if response.ok:
                return scenarios[:3]

            if response.revised_scenarios:
                scenarios = response.revised_scenarios[:3]
                
        except Exception as e:
            print(f"[Strategist] Error: {e}")
            break

    return scenarios[:3]
