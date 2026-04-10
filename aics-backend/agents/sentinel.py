"""
AICS Sentinel Agent — First line of defense.

Responsibilities:
  1. Deduplicate incoming signals (L1 hash + L2 MinHash).
  2. Compute urgency score from keyword presence.
  3. Persist to database.
  4. Forward clean signals to the next stage.
"""

import asyncio

from core.schemas import RawSignal
from core.database import store_raw_signal
from services.dedup import l1_check, l2_check

MILITARY_KEYWORDS = {
    "troop", "airstrike", "missile", "tank", "invasion", "border",
    "military", "artillery", "shelling", "drone", "combat", "deploy",
    "offensive", "strike", "bombardment", "ceasefire", "conscription",
}

POLITICAL_KEYWORDS = {
    "sanction", "protest", "election", "coup", "government",
    "diplomat", "embargo", "resolution", "treaty", "summit",
    "negotiation", "referendum", "regime",
}

CYBER_KEYWORDS = {
    "cyber", "hack", "breach", "malware", "ransomware",
    "infrastructure", "ddos", "phishing",
}


def _urgency(text: str) -> tuple[float, bool]:
    """
    Compute urgency score and early-signal flag from keyword presence.
    Returns (urgency_score, is_early_signal).
    """
    lower = text.lower()
    mil_hits = sum(1 for kw in MILITARY_KEYWORDS if kw in lower)
    pol_hits = sum(1 for kw in POLITICAL_KEYWORDS if kw in lower)
    cyber_hits = sum(1 for kw in CYBER_KEYWORDS if kw in lower)

    total_hits = mil_hits + pol_hits + cyber_hits
    urgency = min(0.4 + total_hits * 0.08, 1.0)
    is_early = mil_hits >= 2 or total_hits >= 3
    return urgency, is_early


async def process(signal: RawSignal, out_queue: asyncio.Queue):
    """
    Process a single raw signal:
      - Skip if duplicate (L1 or L2).
      - Compute urgency + early signal flag.
      - Persist to database.
      - Push to output queue for downstream processing.
    """
    if l1_check(signal.id) or l2_check(signal.id, signal.text):
        return

    urgency, is_early = _urgency(signal.text)
    signal.urgency_score = max(signal.urgency_score, urgency)
    signal.is_early_signal = is_early

    await store_raw_signal(signal)
    await out_queue.put(signal)
