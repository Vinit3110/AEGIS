"""
AICS Strategist Agent — Call #3: Critique Loop.

A skeptical senior strategist reviews the predictor's output.
Runs up to 2 critique loops to refine scenarios.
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

SYSTEM_PROMPT = """You are a skeptical senior strategist reviewing a junior analyst's prediction about an event.
Check: is it realistic? missing factors? over-confident?
If the scenarios are acceptable, set "ok" to true and leave revised_scenarios empty."""

prompt_template = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Event: {event}\nScenarios: {scenarios}")
])

async def critique(
    event: Event, scenarios: list[EscalationScenario]
) -> list[EscalationScenario]:
    """
    Run up to 2 critique loops on the provided scenarios.
    Returns the final (possibly revised) scenarios.
    """
    for loop_num in range(2):  # max 2 loops
        prompt = prompt_template.invoke({
            "event": event.summary,
            "scenarios": str([s.model_dump() for s in scenarios])
        })

        try:
            response: StrategistOutput | None = await llm.generate_structured(
                prompt=prompt,
                schema=StrategistOutput,
                tier="8b",
                max_tokens=200,
                use_cache=True
            )
            
            if not response:
                return scenarios
                
            if response.ok:
                return scenarios

            if response.revised_scenarios:
                scenarios = response.revised_scenarios
                
        except Exception as e:
            print(f"[Strategist] Loop {loop_num + 1} error: {e}")
            break

    return scenarios
