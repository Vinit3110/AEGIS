"""
AICS Briefing Agent — Call #6: Final Intelligence Brief.

Generates a commander-grade intelligence brief from events and predictions.
"""

import json
import uuid
from datetime import datetime
from typing import Literal, List, Optional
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




# ═══════════════════════════════════════════════════════
#  Mode 1: Multi-Signal Output Schema (>=3 signals)
# ═══════════════════════════════════════════════════════

class ThemeOutput(BaseModel):
    name: str
    analysis: str
    second_order_implication: str  
    non_obvious_insight: str       
    event_refs: List[str]
    priority: Literal["low", "medium", "high"] = "medium"
    priority_justification: str


class ActionOutput(BaseModel):
    action: str
    trigger: str
    target: str
    expected_outcome: str
    priority: Literal["low", "medium", "high"] = "medium"
    priority_justification: str


class BriefOutput(BaseModel):
    situation_summary: str
    threat_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    uncertainty_level: Literal["low", "medium", "high"]
    system_confidence: float
    themes: List[ThemeOutput]
    key_insights: List[str]
    recommended_actions: List[ActionOutput]
    civilian_impact: str


SYSTEM_PROMPT = """You are a senior intelligence officer writing a commander-grade brief.
Based ONLY on the provided events and predictions, produce a structured intelligence assessment.

STRICT NEGATIVE CONSTRAINTS (DO NOT USE):
- "may increase", "could lead to", "monitor the situation", "stay vigilant", "increase awareness", "tensions may rise"

REQUIRED STRUCTURE & LOGIC:

1. SITUATION SUMMARY (5-7 sentences):
   - Synthesize WHAT is happening and WHY it matters. Describe connections between themes. Do not repeat raw signals.

2. THEMES (Max 3 themes, <= 3 sentences per reasoning field):
   - AT LEAST ONE theme must combine multiple signals.
   - Second-order implication: MUST introduce a new domain impact (economic, political, military) occurring AFTER the immediate outcome.
   - Non-obvious insight: MUST directly depend on >= 2 signals, include concrete implications, and be falsifiable. If it cannot be traced, do not generate it.
   - List supporting signal IDs/summaries in event_refs.

3. CONTRADICTIONS, UNCERTAINTY & OVERALL CONFIDENCE:
   - Identify if signals conflict. Explicitly assign `uncertainty_level: "medium" | "high"` if conflicts exist.
   - Provide `system_confidence` (0.0 to 1.0), adjusting it downward heavily if uncertainty is high.

4. KEY INSIGHTS (Max 3 insights, <= 2 sentences each):
   - Must be non-obvious analytical observations, grounded in data.

5. RECOMMENDED ACTIONS (Max 3 actions):
   - Element checklist: Action + Trigger + Target + Expected Outcome.
   - Feasibility Constraint: Action must be realistically executable by a government/system. Avoid abstract recommendations.

6. PRIORITY & JUSTIFICATION (Required for Themes and Actions):
   - High = high impact + near-term
   - Medium = either high impact OR near-term
   - Low = neither
   - MUST include a 1-sentence `priority_justification` defending this rating based on scale/time.

All claims MUST be traceable to the input data. Prioritize high-impact elements."""



prompt_template_full = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", """EVENTS:
{events}

PREDICTIONS:
{predictions}

CONTEXT:
- Total corroborating signals: {source_count}
- Governance confidence: {gov_confidence}
- Flagged claims requiring review: {flagged_claims}

Generate a structured intelligence brief (max 3 themes, 3 insights, 3 actions).""")
])


# ═══════════════════════════════════════════════════════
#  Generator — Routes between modes
# ═══════════════════════════════════════════════════════

async def generate(
    events: list[Event],
    predictions: list[EscalationScenario],
    gov: GovernanceResult,
    meta: MetaGovernanceResult,
    phase: int = 1,
) -> Brief:
    """Generate an intelligence brief."""
    signal_count = sum(e.signal_count for e in events)

    prompt = prompt_template_full.invoke({
        "events": json.dumps([e.model_dump() for e in events[:5]], default=str),
        "predictions": json.dumps([p.model_dump() for p in predictions], default=str),
        "source_count": signal_count,
        "gov_confidence": gov.confidence_score,
        "flagged_claims": str(gov.flagged_claims)
    })

    data = {"threat_level": "LOW", "uncertainty_level": "low", "system_confidence": 0.5,
            "situation_summary": "Processing...", "civilian_impact": "Pending"}

    try:
        response: BriefOutput | None = await llm.generate_structured(
            prompt=prompt, schema=BriefOutput, tier="70b", max_tokens=900, use_cache=False
        )
        if response:
            data = response.model_dump()
            data["themes"] = data.get("themes", [])[:3]
            data["key_insights"] = data.get("key_insights", [])[:3]
            data["recommended_actions"] = data.get("recommended_actions", [])[:3]
    except Exception as e:
        print(f"[Briefing] Error: {e}")

    actions_dict = {"civilian": [], "diplomatic": [], "military": []}
    for act in data.get("recommended_actions", []):
        if isinstance(act, dict):
            action_text = f"[{act.get('priority', 'medium').upper()}] {act.get('action', '')} — Trigger: {act.get('trigger', '')} | Target: {act.get('target', '')} | Outcome: {act.get('expected_outcome', '')} | {act.get('priority_justification', '')}"
        else:
            action_text = str(act)
        actions_dict["civilian"].append(action_text)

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
        recommended_actions=actions_dict,
        civilian_impact=data.get("civilian_impact", ""),
        themes=data.get("themes", []),
        key_insights=data.get("key_insights", []),
        uncertainty_level=data.get("uncertainty_level", "low"),
        system_confidence=data.get("system_confidence", 0.65)
    )

