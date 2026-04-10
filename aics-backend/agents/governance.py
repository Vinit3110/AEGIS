"""
AICS Governance Agent — Call #4: Hallucination Check.

Reviews the event assessment for:
  - Single-source claims
  - Hallucinations
  - Unsupported geographic assertions
  - Overconfident predictions
"""

import json
from langchain_core.prompts import ChatPromptTemplate
from core.schemas import Event, GovernanceResult
from services.llm_service import llm

SYSTEM_PROMPT = """You are an intelligence quality controller.
Review the event assessment for: single-source claims, hallucinations,
unsupported geographic assertions, overconfident predictions."""

prompt_template = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Event: {event}\nPredictions: {predictions}")
])

async def validate(event: Event, predictions: list) -> GovernanceResult:
    """
    Validate an event and its predictions for hallucinations and quality.
    Returns a GovernanceResult with confidence score and flagged claims.
    """
    prompt = prompt_template.invoke({
        "event": json.dumps(event.model_dump(), default=str),
        "predictions": json.dumps([p.model_dump() for p in predictions], default=str)
    })

    try:
        response: GovernanceResult | None = await llm.generate_structured(
            prompt=prompt,
            schema=GovernanceResult,
            tier="70b",
            max_tokens=200,
            use_cache=False  # Governance needs fresh eyes, no caching
        )
        
        if not response:
            return GovernanceResult(
                confidence_score=0.5,
                flagged_claims=["No generative response"],
                needs_review=True,
            )
            
        return response
    except Exception as e:
        print(f"[Governance] Error: {e}")
        return GovernanceResult(
            confidence_score=0.5,
            flagged_claims=["Governance parse error"],
            needs_review=True,
        )
