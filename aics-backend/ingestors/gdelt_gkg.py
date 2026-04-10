"""
AICS GDELT GKG Ingestor — Polls GDELT v2 Global Knowledge Graph for
enriched conflict themes and tone data.

GKG entries provide theme-level context (CRISISLEX, TAX_POLITICAL_VIOLENCE, etc.)
that supplements the event-level data from gdelt_events.py.

GDELT v2 serves compressed (.zip) export files — this ingestor handles
decompression before parsing.
"""

import asyncio
import hashlib
import zipfile
import io
import aiohttp
import pandas as pd
from io import StringIO
from datetime import datetime

from core.schemas import RawSignal
from services.dedup import l1_check, l2_check
from config import settings

# GKG themes that indicate conflict-relevant content
GKG_THEME_FILTER = {
    "TAX_POLITICAL_VIOLENCE",
    "CRISISLEX_CRISISLEXREC",
    "CRISISLEX_C04_CAUTION",
    "CRISISLEX_C07_SAFETY",
    "KILL",
    "WOUND",
    "TAX_MILITARY",
    "TAX_TERROR",
    "WMD",
    "ARMEDCONFLICT",
}


async def poll(queue: asyncio.Queue):
    """
    Continuously poll GDELT v2 GKG file every GDELT_POLL_INTERVAL seconds.
    Filters for conflict-related themes and enqueues raw signals.
    """
    while True:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "http://data.gdeltproject.org/gdeltv2/lastupdate.txt"
                ) as r:
                    lines = (await r.text()).strip().split("\n")
                    # GKG is typically the third line in the manifest
                    gkg_url = None
                    for line in lines:
                        if "gkg" in line.lower():
                            gkg_url = line.split()[-1]
                            break

                    if not gkg_url:
                        await asyncio.sleep(settings.GDELT_POLL_INTERVAL)
                        continue

                async with session.get(gkg_url) as r:
                    raw_bytes = await r.read()

            # Decompress if it's a ZIP file
            if gkg_url.endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                    csv_name = zf.namelist()[0]
                    content = zf.read(csv_name).decode("utf-8", errors="replace")
            else:
                content = raw_bytes.decode("utf-8", errors="replace")

            df = pd.read_csv(
                StringIO(content), sep="\t", header=None, low_memory=False
            )

            # GKG columns:
            #  3 = SourceCommonName
            #  4 = DocumentIdentifier (URL)
            #  7 = Themes (semicolon-separated)
            #  11 = Persons
            #  14 = Tone (comma-separated: tone, positive, negative, ...)
            count = 0
            for _, row in df.iterrows():
                try:
                    themes_raw = str(row[7]) if pd.notna(row[7]) else ""
                    themes = set(themes_raw.split(";"))

                    # Check if any conflict-relevant theme is present
                    if not themes.intersection(GKG_THEME_FILTER):
                        continue

                    source = str(row[3]) if pd.notna(row[3]) else "gdelt_gkg"
                    url = str(row[4]) if pd.notna(row[4]) else ""
                    persons = str(row[11]) if pd.notna(row[11]) else ""

                    # Extract tone score for urgency
                    tone_str = str(row[14]) if pd.notna(row[14]) else "0"
                    try:
                        tone = float(tone_str.split(",")[0])
                    except (ValueError, IndexError):
                        tone = 0.0

                    matched_themes = themes.intersection(GKG_THEME_FILTER)
                    text = f"[GKG] Themes: {', '.join(matched_themes)}. Persons: {persons}"
                    sig_id = hashlib.sha256(
                        (url + text).encode()
                    ).hexdigest()

                    if l1_check(sig_id) or l2_check(sig_id, text):
                        continue

                    # More negative tone = higher urgency
                    urgency = min(0.5 + abs(min(tone, 0)) * 0.05, 1.0)

                    signal = RawSignal(
                        id=sig_id,
                        source="gdelt_gkg",
                        tier=2,
                        timestamp=datetime.utcnow(),
                        text=text,
                        url=url,
                        urgency_score=urgency,
                    )
                    await queue.put(signal)
                    count += 1
                except Exception:
                    continue

            if count > 0:
                print(f"[GDELT GKG] Ingested {count} conflict signals")

        except Exception as e:
            print(f"[GDELT GKG] Poller error: {e}")

        await asyncio.sleep(settings.GDELT_POLL_INTERVAL)
