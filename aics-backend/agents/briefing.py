"""
AICS Briefing Agent — Call #6: Final Intelligence Brief.

Generates a commander-grade intelligence brief from events, predictions,
governance results, and meta-governance verdict.
"""

import json
import uuid
from datetime import datetime
from typing import Literal
from pydantic import BaseModel

from langchain_core.prompts import ChatPromptTemplate
from core.schemas import (
    Brief,
    Event,
    EscalationScenario,
    GovernanceResult,
    MetaGovernanceResult,
)
from services.llm_service import llm


class BriefOutput(BaseModel):
    situation_summary: str
    threat_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    recommended_actions: dict  # {civilian: [], diplomatic: [], military: []}
    civilian_impact: str


SYSTEM_PROMPT = """You are a senior intelligence officer writing a commander-grade brief.
Synthesize the events, predictions, and source reliability into a clear, actionable brief."""

prompt_template = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Events: {events}\nPredictions: {predictions}\nSource count: {source_count}\nGovernance confidence: {gov_confidence}\nFlagged claims: {flagged_claims}")
])

async def generate(
    events: list[Event],
    predictions: list[EscalationScenario],
    gov: GovernanceResult,
    meta: MetaGovernanceResult,
    phase: int = 1,
) -> Brief:
    """
    Generate a full intelligence brief from all pipeline outputs.
    """
    prompt = prompt_template.invoke({
        "events": json.dumps([e.model_dump() for e in events[:5]], default=str),
        "predictions": json.dumps([p.model_dump() for p in predictions], default=str),
        "source_count": sum(e.signal_count for e in events),
        "gov_confidence": gov.confidence_score,
        "flagged_claims": str(gov.flagged_claims)
    })

    data = {
        "situation_summary": "Automated brief — processing",
        "threat_level": "LOW",
        "recommended_actions": {"civilian": [], "diplomatic": [], "military": []},
        "civilian_impact": "Assessment pending",
    }

    try:
        response: BriefOutput | None = await llm.generate_structured(
            prompt=prompt,
            schema=BriefOutput,
            tier="70b",
            max_tokens=600,
            use_cache=True
        )
        if response:
            data = {
                "situation_summary": response.situation_summary,
                "threat_level": response.threat_level,
                "recommended_actions": response.recommended_actions,
                "civilian_impact": response.civilian_impact
            }
    except Exception as e:
        print(f"[Briefing] Error: {e}")
        data["situation_summary"] = f"Brief generation error: {e}"

    return Brief(
        brief_id=str(uuid.uuid4()),
        generated_at=datetime.utcnow(),
        top_events=events[:5],
        predictions=predictions,
        confidence_score=meta.final_confidence,
        flagged_claims=gov.flagged_claims,
        sources=list(set(url for e in events for url in e.source_urls)),
        phase=phase,
        situation_summary=data.get("situation_summary", ""),
        threat_level=data.get("threat_level", "LOW"),
        recommended_actions=data.get("recommended_actions", {}),
        civilian_impact=data.get("civilian_impact", ""),
    )
