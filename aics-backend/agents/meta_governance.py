"""
AICS Meta-Governance Agent — Call #5: Confidence Verdict.

Reviews the governance agent's own output to determine if the
governance assessment itself is reliable. Meta-level quality check.
"""

import json
from langchain_core.prompts import ChatPromptTemplate
from core.schemas import GovernanceResult, MetaGovernanceResult
from services.llm_service import llm

SYSTEM_PROMPT = """You review a governance report and give a final verdict.
Is the governance assessment itself reliable? Did it catch real issues or over-flag?"""

prompt_template = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Governance Report: {gov}")
])

async def evaluate(gov: GovernanceResult) -> MetaGovernanceResult:
    """
    Evaluate the governance result itself for reliability.
    Returns a MetaGovernanceResult with final confidence verdict.
    """
    prompt = prompt_template.invoke({
        "gov": json.dumps(gov.model_dump(), default=str)
    })

    try:
        response: MetaGovernanceResult | None = await llm.generate_structured(
            prompt=prompt,
            schema=MetaGovernanceResult,
            tier="70b",
            max_tokens=150,
            use_cache=True
        )
        
        if not response:
            return MetaGovernanceResult(
                final_confidence=0.4,
                needs_review=True,
                reason="No generative response",
            )
            
        return response
    except Exception as e:
        print(f"[MetaGovernance] Error: {e}")
        return MetaGovernanceResult(
            final_confidence=0.4,
            needs_review=True,
            reason=f"Meta-governance parse error: {e}",
        )
