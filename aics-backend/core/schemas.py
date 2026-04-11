"""
AICS Schemas — All Pydantic models (single source of truth).
Every data shape in the system is defined here.
"""

from pydantic import BaseModel
from typing import Literal, Optional
from datetime import datetime


class RawSignal(BaseModel):
    """Raw signal as captured from any ingestor before analysis."""
    id: str                                     # SHA256(url + text)
    source: str
    tier: Literal[1, 2, 3]
    timestamp: datetime
    text: str
    url: str
    urgency_score: float = 0.0
    is_early_signal: bool = False


class AnalyzedSignal(RawSignal):
    """Signal after Analyst agent classification."""
    signal_type: Literal["military", "political", "economic", "cyber", "civilian"]
    actors: list[str]
    location_string: str
    lat: Optional[float] = None
    lon: Optional[float] = None
    confidence: float
    summary: str


class Event(BaseModel):
    """Correlated cluster of signals forming a single event."""
    event_id: str
    signal_ids: list[str]
    summary: str
    location_string: str
    lat: Optional[float] = None
    lon: Optional[float] = None
    actors: list[str]
    signal_count: int
    avg_confidence: float
    threat_score: float = 0.0
    is_weak_signal: bool = False
    source_urls: list[str] = []


class PredictionUpdate(BaseModel):
    previous_confidence: float
    new_confidence: float
    change_reason: str

class EscalationScenario(BaseModel):
    """A single predicted escalation scenario."""
    description: str
    probability: float
    timeframe: str                              # "1h", "6h", "24h"
    reasoning: str = ""                         # causal reasoning for why this will happen
    linked_theme: str = ""                      # which theme/event this prediction stems from
    priority: Literal["low", "medium", "high"] = "medium"
    priority_justification: str = ""
    prediction_update: Optional[PredictionUpdate] = None


class GovernanceResult(BaseModel):
    """Output of the governance hallucination check."""
    confidence_score: float
    flagged_claims: list[str]
    needs_review: bool


class MetaGovernanceResult(BaseModel):
    """Output of the meta-governance confidence verdict."""
    final_confidence: float
    needs_review: bool
    reason: str


class Brief(BaseModel):
    """Final intelligence brief — the end product of the pipeline."""
    brief_id: str
    generated_at: datetime
    situation_summary: str
    threat_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    top_events: list[Event]
    predictions: list[EscalationScenario]
    recommended_actions: dict                   # {civilian: [], diplomatic: [], military: []}
    civilian_impact: str
    confidence_score: float
    flagged_claims: list[str]
    sources: list[str]
    phase: Literal[1, 2, 3]                     # which phase generated this
    themes: list[dict] = []                     # [{name, analysis, event_refs}]
    key_insights: list[str] = []                # grounded intelligence insights
    uncertainty_level: Literal["low", "medium", "high"] = "low"
    system_confidence: float = 0.65


class StructuredBlock(BaseModel):
    """A struct for progressive UI blocks."""
    content: str | list | dict
    confidence: float
    phase: int


class StructuredOutput(BaseModel):
    """Structured AI output with tagged sections."""
    summary: StructuredBlock
    insights: StructuredBlock
    predictions: StructuredBlock
    actions: StructuredBlock


class Session(BaseModel):
    """Represents a progressive interactive session."""
    session_id: str
    created_at: datetime
    last_active: datetime
    context_data: dict  # Accumulates context over the session


class Suggestion(BaseModel):
    """Smart suggestions for the user."""
    id: str
    session_id: str
    brief_id: str
    type: Literal["explore_region", "what_if", "refine_query", "related_actors", "deeper_analysis"]
    prompt: str
    reason: str
    used: bool = False


class VersionedBrief(BaseModel):
    """A brief with tracking of versions in a session."""
    version_id: str
    session_id: str
    brief: Brief # the wrapped brief
    version: int
    status: Literal["initial", "refined", "final"]
    improvements: list[str] = []
    created_at: datetime
    blocks: Optional[StructuredOutput] = None
    meta: Optional[dict] = None
    suggestions: list[Suggestion] = []
