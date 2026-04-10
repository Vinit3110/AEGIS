"""
AICS Fallback Loader — Replays static conflict datasets for demo/testing.

Loads pre-built JSON datasets (Ukraine Feb 2022, Israel Oct 2023) and
drip-feeds them into the signal queue to simulate real-time ingestion.
"""

import asyncio
import json
import hashlib
from datetime import datetime
from pathlib import Path

from core.schemas import RawSignal


async def replay(
    queue: asyncio.Queue,
    path: str = "data/fallback/ukraine_feb2022.json",
):
    """
    Load a static dataset and replay it into the queue with a delay
    between each signal to simulate real-time ingestion.
    """
    data_path = Path(path)
    if not data_path.exists():
        print(f"[Fallback] Dataset not found: {path}")
        return

    with open(data_path) as f:
        items = json.load(f)

    print(f"[Fallback] Replaying {len(items)} signals from {path}")

    for item in items:
        try:
            text = item.get("text", "")
            url = item.get("url", "")
            sig_id = hashlib.sha256((url + text).encode()).hexdigest()

            signal = RawSignal(
                id=sig_id,
                source=item.get("source", "fallback"),
                tier=item.get("tier", 2),
                timestamp=datetime.fromisoformat(item["timestamp"]),
                text=text,
                url=url,
                urgency_score=item.get("urgency_score", 0.75),
                is_early_signal=item.get("is_early_signal", True),
            )
            await queue.put(signal)
            await asyncio.sleep(0.5)  # simulate real-time drip

        except Exception as e:
            print(f"[Fallback] Error processing item: {e}")
            continue

    print(f"[Fallback] Replay complete for {path}")
