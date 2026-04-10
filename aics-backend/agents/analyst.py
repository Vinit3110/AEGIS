"""
AICS Analyst Agent — Call #1: Signal Classification.

Classifies a raw signal into type, actors, location, and confidence.
Uses CAMEO direct mapping for GDELT signals (no LLM needed).
Falls back to LangChain routing for unstructured sources.
"""

from typing import Literal
from pydantic import BaseModel

from langchain_core.prompts import ChatPromptTemplate
from core.schemas import RawSignal, AnalyzedSignal
from services.llm_service import llm
import json
import os

CAMEO_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "cameo_codes.json")
try:
    with open(CAMEO_PATH, "r") as f:
        CAMEO_MAP = json.load(f)
except Exception:
    CAMEO_MAP = {}


class AnalystOutput(BaseModel):
    signal_type: Literal["military", "political", "economic", "cyber", "civilian"]
    actors: list[str]
    location_string: str
    confidence: float
    summary: str


SYSTEM_PROMPT = """You are a conflict intelligence analyst.
Classify the signal and return the extracted structured fields."""

prompt_template = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "Signal: {signal_text}")
])


# CAMEO root code → signal type direct map (no LLM needed)
# CAMEO Map loaded from data/cameo_codes.json


async def analyze(signal: RawSignal) -> AnalyzedSignal | None:
    """
    Classify a raw signal. Uses CAMEO mapping for GDELT sources,
    LLM fallback for everything else.
    """
    # Fast path: GDELT signals have structured CAMEO data — skip LLM
    # Fast path: GDELT signals have structured CAMEO data — skip LLM
    if signal.source in ("gdelt_events", "gdelt_gkg", "gdelt"):
        try:
            meta = json.loads(signal.text)
            cameo = str(meta.get("cameo", ""))
            
            c_info = CAMEO_MAP.get(cameo, {"label": "Conflict", "type": "military"})
            actors = []
            if meta.get("actor1"): actors.append(meta["actor1"])
            if meta.get("actor2"): actors.append(meta["actor2"])
            
            # Format a nice summary
            summary_text = c_info.get("label", "Event")
            if actors:
                summary_text += " involving " + " and ".join(actors)
            
            return AnalyzedSignal(
                **signal.model_dump(),
                signal_type=c_info.get("type", "military"),
                actors=actors,
                location_string=meta.get("location", ""),
                confidence=0.85,
                summary=summary_text,
            )
        except Exception as e:
            print(f"[Analyst] GDELT parsing fallback: {e}")
            pass # Fallback to LLM if JSON fails

    prompt = prompt_template.invoke({"signal_text": signal.text[:800]})

    try:
        response: AnalystOutput | None = await llm.generate_structured(
            prompt=prompt,
            schema=AnalystOutput,
            tier="8b",
            max_tokens=150,
            use_cache=True
        )
        
        if not response:
            raise ValueError("No generative response returned.")

        return AnalyzedSignal(
            **signal.model_dump(),
            signal_type=response.signal_type,
            actors=response.actors,
            location_string=response.location_string,
            confidence=response.confidence,
            summary=response.summary[:200],
        )
    except Exception as e:
        print(f"[Analyst] Error: {e}")
        # Fallback
        return AnalyzedSignal(
            **signal.model_dump(),
            signal_type="civilian",
            actors=[],
            location_string="",
            confidence=0.3,
            summary=signal.text[:200],
        )
