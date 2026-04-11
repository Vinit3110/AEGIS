"""
AICS Telegram Ingestor — Monitors public Telegram channels for conflict signals.

Uses Telethon to read recent messages from curated geopolitics/OSINT channels.
Requires TELEGRAM_API_ID and TELEGRAM_API_HASH in .env (from https://my.telegram.org).
"""

import asyncio
from typing import List, Dict, Any
from datetime import datetime, timedelta, timezone

from config import settings

# Public channels known for OSINT, conflict reporting, and geopolitical intelligence.
# These are read-only — no bot account or channel membership required for public channels.
CHANNELS = [
    "intelslava",          # Intel Slava Z — conflict OSINT
    "raborjournal",        # Rybar (English mirror) — battlefield mapping
    "TheIntelligencer",    # The Intelligencer — geopolitical analysis
    "wartranslated",       # War Translated — conflict translation
    "osaborninlight",      # OSINT Aggregator
    "worldnewsbrk",       # Breaking world news
]

# Only fetch messages from the last N hours to avoid stale data
LOOKBACK_HOURS = 4
MAX_MESSAGES_PER_CHANNEL = 15


async def fetch_telegram() -> List[Dict[str, Any]]:
    """
    Fetch recent messages from public Telegram channels.
    Returns normalized dicts compatible with the ingestion pipeline.
    """
    if not settings.TELEGRAM_API_ID or not settings.TELEGRAM_API_HASH:
        print("[Fetchers] Telegram credentials missing, skipping Telegram.")
        return []

    messages = []

    try:
        from telethon import TelegramClient
        from telethon.errors import (
            FloodWaitError,
            ChannelPrivateError,
            UsernameNotOccupiedError,
        )

        # Telethon needs a session file — store in the working directory
        client = TelegramClient(
            "aics_telegram_session",
            int(settings.TELEGRAM_API_ID),
            settings.TELEGRAM_API_HASH,
        )

        await client.start()

        cutoff = datetime.now(timezone.utc) - timedelta(hours=LOOKBACK_HOURS)

        for channel_name in CHANNELS:
            try:
                entity = await client.get_entity(channel_name)

                async for msg in client.iter_messages(
                    entity,
                    limit=MAX_MESSAGES_PER_CHANNEL,
                    offset_date=None,
                ):
                    # Skip messages older than cutoff
                    if msg.date and msg.date < cutoff:
                        break

                    # Skip non-text messages (photos without caption, stickers, etc.)
                    text = msg.message or ""
                    if len(text.strip()) < 20:
                        continue

                    messages.append({
                        "source": "telegram",
                        "title": text[:120],  # First ~120 chars as title
                        "content": text,
                        "url": f"https://t.me/{channel_name}/{msg.id}",
                        "published": msg.date.isoformat() if msg.date else datetime.now(timezone.utc).isoformat(),
                        "channel": channel_name,
                    })

            except (ChannelPrivateError, UsernameNotOccupiedError) as e:
                print(f"[Telegram] Cannot access channel '{channel_name}': {e}")
            except FloodWaitError as e:
                print(f"[Telegram] Rate limited — waiting {e.seconds}s (skipping remaining channels)")
                break
            except Exception as e:
                print(f"[Telegram] Error on '{channel_name}': {e}")

        await client.disconnect()

    except ImportError:
        print("[Telegram] telethon not installed, skipping Telegram ingestor.")
    except Exception as e:
        print(f"[Telegram] Init error: {e}")

    print(f"[Telegram] Fetched {len(messages)} messages from {len(CHANNELS)} channels.")
    return messages
