"""
AICS Reddit Ingestor — Streams conflict-related posts from Reddit using PRAW.

Monitors subreddits focused on geopolitics, conflict, and world news.
"""

import asyncio
import hashlib
from datetime import datetime

from core.schemas import RawSignal
from services.dedup import l1_check, l2_check
from config import settings

# Subreddits to monitor for conflict signals
SUBREDDITS = [
    "worldnews",
    "geopolitics",
    "UkraineRussiaReport",
    "CombatFootage",
    "IntelligenceNews",
]


async def poll(queue: asyncio.Queue):
    """
    Stream new posts from conflict-related subreddits.
    Uses PRAW in synchronous mode via run_in_executor.
    Requires REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in .env.
    """
    if not settings.REDDIT_CLIENT_ID or not settings.REDDIT_CLIENT_SECRET:
        print("[Reddit] No Reddit credentials configured, skipping.")
        return

    try:
        import praw

        reddit = praw.Reddit(
            client_id=settings.REDDIT_CLIENT_ID,
            client_secret=settings.REDDIT_CLIENT_SECRET,
            user_agent="AICS-Backend/1.0 (conflict-prediction-system)",
        )

        subreddit = reddit.subreddit("+".join(SUBREDDITS))

        loop = asyncio.get_event_loop()

        def _stream():
            """Blocking generator — runs in executor."""
            for submission in subreddit.stream.submissions(skip_existing=True):
                yield submission

        while True:
            try:
                # Process submissions in batches via executor
                def _get_batch():
                    batch = []
                    for submission in subreddit.new(limit=25):
                        batch.append({
                            "title": submission.title,
                            "selftext": submission.selftext[:500] if submission.selftext else "",
                            "url": f"https://reddit.com{submission.permalink}",
                            "created": submission.created_utc,
                        })
                    return batch

                posts = await loop.run_in_executor(None, _get_batch)

                for post in posts:
                    text = f"{post['title']} {post['selftext']}".strip()
                    url = post["url"]
                    sig_id = hashlib.sha256(
                        (url + text).encode()
                    ).hexdigest()

                    if l1_check(sig_id) or l2_check(sig_id, text):
                        continue

                    signal = RawSignal(
                        id=sig_id,
                        source="reddit",
                        tier=1,
                        timestamp=datetime.utcfromtimestamp(post["created"]),
                        text=text,
                        url=url,
                        urgency_score=0.5,
                    )
                    await queue.put(signal)

            except Exception as e:
                print(f"[Reddit] Stream error: {e}")

            await asyncio.sleep(120)  # Poll every 2 minutes

    except ImportError:
        print("[Reddit] praw not installed, skipping Reddit ingestor.")
    except Exception as e:
        print(f"[Reddit] Init error: {e}")
