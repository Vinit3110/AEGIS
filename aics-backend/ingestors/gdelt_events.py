"""
AICS GDELT Events Ingestor — Polls GDELT v2 Events TSV for conflict signals.

Filters by CAMEO root codes (14, 18, 19, 20 = conflict-related) and
pushes deduplicated RawSignal objects into the signal queue.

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

# CAMEO root codes that indicate conflict / coercion / force
CAMEO_FILTER = {"14", "18", "19", "20"}


async def poll(queue: asyncio.Queue):
    """
    Continuously poll GDELT v2 Events file every GDELT_POLL_INTERVAL seconds.
    Each cycle fetches the latest events export, decompresses if zipped,
    filters for conflict codes, deduplicates, and enqueues raw signals.
    """
    while True:
        try:
            async with aiohttp.ClientSession() as session:
                # Step 1: Get the latest update manifest
                async with session.get(
                    "http://data.gdeltproject.org/gdeltv2/lastupdate.txt"
                ) as r:
                    lines = (await r.text()).strip().split("\n")
                    # First line contains the events CSV/ZIP URL
                    csv_url = lines[0].split()[-1]

                # Step 2: Download the events file (usually .zip)
                async with session.get(csv_url) as r:
                    raw_bytes = await r.read()

            # Step 3: Decompress if it's a ZIP file
            if csv_url.endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                    # The ZIP contains a single CSV/TSV file
                    csv_name = zf.namelist()[0]
                    content = zf.read(csv_name).decode("utf-8", errors="replace")
            else:
                content = raw_bytes.decode("utf-8", errors="replace")

            df = pd.read_csv(
                StringIO(content), sep="\t", header=None, low_memory=False
            )

            # Column indices (GDELT v2 Events):
            #  5  = Actor1Name
            #  15 = Actor2Name
            #  28 = EventRootCode
            #  53 = ActionGeo_FullName
            #  57 = SourceURL
            count = 0
            for _, row in df.iterrows():
                try:
                    code = str(row[28])[:2]
                    if code not in CAMEO_FILTER:
                        continue

                    actor1 = str(row[5]) if pd.notna(row[5]) else ""
                    actor2 = str(row[15]) if pd.notna(row[15]) else ""
                    location = str(row[53]) if pd.notna(row[53]) else ""
                    text = f"{actor1} {actor2} {location}".strip()
                    url = str(row[57]) if pd.notna(row[57]) else ""

                    sig_id = hashlib.sha256(
                        (url + text).encode()
                    ).hexdigest()

                    if l1_check(sig_id) or l2_check(sig_id, text):
                        continue

                    signal = RawSignal(
                        id=sig_id,
                        source="gdelt_events",
                        tier=2,
                        timestamp=datetime.utcnow(),
                        text=text,
                        url=url,
                        urgency_score=0.6,
                    )
                    await queue.put(signal)
                    count += 1
                except Exception:
                    continue  # skip malformed rows

            if count > 0:
                print(f"[GDELT Events] Ingested {count} conflict signals")

        except Exception as e:
            print(f"[GDELT Events] Poller error: {e}")

        await asyncio.sleep(settings.GDELT_POLL_INTERVAL)
