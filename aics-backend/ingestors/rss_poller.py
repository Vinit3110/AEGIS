"""
AICS RSS Ingestor — Polls major world news RSS feeds for conflict signals.
"""

import asyncio
import hashlib
import feedparser
from datetime import datetime

from core.schemas import RawSignal
from services.dedup import l1_check, l2_check
from config import settings

RSS_FEEDS = [
    "https://feeds.bbci.co.uk/news/world/rss.xml",
    "https://www.aljazeera.com/xml/rss/all.xml",
    "https://feeds.reuters.com/reuters/worldNews",
    "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
    "https://www.theguardian.com/world/rss",
]


async def poll(queue: asyncio.Queue):
    """
    Continuously poll RSS feeds every RSS_POLL_INTERVAL seconds.
    Deduplicates and enqueues raw signals.
    """
    while True:
        for feed_url in RSS_FEEDS:
            try:
                # feedparser is synchronous — run in executor to avoid blocking
                loop = asyncio.get_event_loop()
                feed = await loop.run_in_executor(None, feedparser.parse, feed_url)

                for entry in feed.entries[:10]:
                    title = entry.get("title", "")
                    summary = entry.get("summary", "")
                    text = f"{title} {summary}".strip()
                    url = entry.get("link", "")

                    sig_id = hashlib.sha256(
                        (url + text).encode()
                    ).hexdigest()

                    if l1_check(sig_id) or l2_check(sig_id, text):
                        continue

                    signal = RawSignal(
                        id=sig_id,
                        source="rss",
                        tier=3,
                        timestamp=datetime.utcnow(),
                        text=text,
                        url=url,
                        urgency_score=0.7,
                    )
                    await queue.put(signal)
            except Exception as e:
                print(f"[RSS] Error polling {feed_url}: {e}")

        await asyncio.sleep(settings.RSS_POLL_INTERVAL)
