"""
AICS Scorer Service — Threat score computation formula.

Combines signal type weight, frequency spike, source tier, and actor
capability into a single 0–1 threat score.
"""

TYPE_WEIGHTS: dict[str, float] = {
    "military": 1.0,
    "cyber": 0.85,
    "political": 0.65,
    "economic": 0.5,
    "civilian": 0.4,
}

TIER_WEIGHTS: dict[int, float] = {
    1: 0.6,
    2: 0.85,
    3: 1.0,
}


def compute_threat_score(
    signal_type: str,
    frequency_spike: float,         # 0–1, signal count vs baseline
    source_tier_avg: float,         # avg tier of contributing signals
    actor_capability: float,        # 0–1, lookup from actors list
) -> float:
    """
    Weighted threat score formula:
      35% signal type · 25% frequency · 20% source tier · 20% actor capability
    """
    type_w = TYPE_WEIGHTS.get(signal_type, 0.5)
    tier_w = TIER_WEIGHTS.get(round(source_tier_avg), 0.85)

    score = (
        type_w * 0.35
        + frequency_spike * 0.25
        + tier_w * 0.20
        + actor_capability * 0.20
    )
    return round(min(score, 1.0), 3)
