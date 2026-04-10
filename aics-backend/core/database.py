"""
AICS Database — SQLite setup, table creation, and query helpers.
Refactored to use a single persistent aiosqlite connection to prevent FD exhaustion.
"""

import aiosqlite
import json
from pathlib import Path

DB_PATH = Path("storage/aics.db")

_db_conn: aiosqlite.Connection | None = None

async def init_db():
    """Initialize generic connection and create all tables if they don't exist."""
    global _db_conn
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    if _db_conn is None:
        _db_conn = await aiosqlite.connect(str(DB_PATH))
        _db_conn.row_factory = aiosqlite.Row
        
    await _db_conn.executescript("""
        CREATE TABLE IF NOT EXISTS raw_signals (
            id TEXT PRIMARY KEY,
            source TEXT,
            tier INTEGER,
            timestamp TEXT,
            text TEXT,
            url TEXT,
            urgency_score REAL,
            is_early_signal INTEGER,
            processed INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS analyzed_signals (
            id TEXT PRIMARY KEY,
            source TEXT,
            tier INTEGER,
            timestamp TEXT,
            text TEXT,
            url TEXT,
            urgency_score REAL,
            is_early_signal INTEGER,
            signal_type TEXT,
            actors TEXT,
            location_string TEXT,
            lat REAL,
            lon REAL,
            confidence REAL,
            summary TEXT,
            event_id TEXT
        );

        CREATE TABLE IF NOT EXISTS events (
            event_id TEXT PRIMARY KEY,
            signal_ids TEXT,
            summary TEXT,
            location_string TEXT,
            lat REAL,
            lon REAL,
            actors TEXT,
            signal_count INTEGER,
            avg_confidence REAL,
            threat_score REAL,
            is_weak_signal INTEGER,
            created_at TEXT,
            updated_at TEXT
        );

        CREATE TABLE IF NOT EXISTS briefs (
            brief_id TEXT PRIMARY KEY,
            generated_at TEXT,
            payload TEXT,
            phase INTEGER
        );

        CREATE INDEX IF NOT EXISTS idx_raw_signals_processed ON raw_signals(processed);
        CREATE INDEX IF NOT EXISTS idx_events_threat ON events(threat_score);
        CREATE INDEX IF NOT EXISTS idx_briefs_phase ON briefs(phase);

        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            created_at TEXT,
            last_active TEXT,
            context_data TEXT
        );

        CREATE TABLE IF NOT EXISTS brief_versions (
            version_id TEXT PRIMARY KEY,
            session_id TEXT,
            brief_id TEXT,
            version INTEGER,
            status TEXT,
            payload TEXT,
            improvements TEXT,
            created_at TEXT
        );

        CREATE TABLE IF NOT EXISTS suggestions (
            id TEXT PRIMARY KEY,
            session_id TEXT,
            brief_id TEXT,
            type TEXT,
            prompt TEXT,
            reason TEXT,
            used INTEGER DEFAULT 0
        );

        CREATE INDEX IF NOT EXISTS idx_brief_versions_session ON brief_versions(session_id);
        CREATE INDEX IF NOT EXISTS idx_suggestions_session ON suggestions(session_id);
    """)
    await _db_conn.commit()

async def close_db():
    global _db_conn
    if _db_conn:
        await _db_conn.close()
        _db_conn = None

async def store_raw_signal(signal) -> None:
    await _db_conn.execute(
        "INSERT OR IGNORE INTO raw_signals VALUES (?,?,?,?,?,?,?,?,0)",
        (
            signal.id, signal.source, signal.tier,
            signal.timestamp.isoformat(), signal.text,
            signal.url, signal.urgency_score,
            int(signal.is_early_signal),
        ),
    )
    await _db_conn.commit()


async def store_analyzed_signal(signal) -> None:
    await _db_conn.execute(
        """INSERT OR REPLACE INTO analyzed_signals
           (id, source, tier, timestamp, text, url, urgency_score, is_early_signal, signal_type, actors, location_string, lat, lon, confidence, summary, event_id)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            signal.id, signal.source, signal.tier,
            signal.timestamp.isoformat(), signal.text,
            signal.url, signal.urgency_score,
            int(signal.is_early_signal),
            signal.signal_type, json.dumps(signal.actors),
            signal.location_string, signal.lat, signal.lon, signal.confidence,
            signal.summary, None,
        ),
    )
    await _db_conn.commit()


async def store_event(event) -> None:
    from datetime import datetime
    now = datetime.utcnow().isoformat()
    await _db_conn.execute(
        """INSERT OR REPLACE INTO events
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            event.event_id, json.dumps(event.signal_ids),
            event.summary, event.location_string,
            event.lat, event.lon, json.dumps(event.actors),
            event.signal_count, event.avg_confidence,
            event.threat_score, int(event.is_weak_signal),
            now, now,
        ),
    )
    await _db_conn.commit()


async def store_brief(brief) -> None:
    await _db_conn.execute(
        "INSERT OR REPLACE INTO briefs VALUES (?,?,?,?)",
        (
            brief.brief_id,
            brief.generated_at.isoformat(),
            json.dumps(brief.model_dump(), default=str),
            brief.phase,
        ),
    )
    await _db_conn.commit()


async def get_latest_brief() -> dict | None:
    async with _db_conn.execute("SELECT payload FROM briefs ORDER BY generated_at DESC LIMIT 1") as cursor:
        row = await cursor.fetchone()
        if row:
            return json.loads(row["payload"])
    return None


async def get_all_signals(limit: int = 50) -> list[dict]:
    async with _db_conn.execute("SELECT * FROM analyzed_signals ORDER BY timestamp DESC LIMIT ?", (limit,)) as cursor:
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def search_signals(query: str, limit: int = 20) -> list[dict]:
    """Search analyzed signals by keyword match across summary, text, location, actors."""
    keywords = [k.strip() for k in query.lower().split() if len(k.strip()) >= 2]
    if not keywords:
        return []
    
    # Build WHERE clause: each keyword must match at least one column
    conditions = []
    params = []
    for kw in keywords:
        like = f"%{kw}%"
        conditions.append(
            "(LOWER(summary) LIKE ? OR LOWER(text) LIKE ? OR LOWER(location_string) LIKE ? OR LOWER(actors) LIKE ?)"
        )
        params.extend([like, like, like, like])
    
    where = " AND ".join(conditions)
    sql = f"SELECT * FROM analyzed_signals WHERE {where} ORDER BY confidence DESC, timestamp DESC LIMIT ?"
    params.append(limit)
    
    async with _db_conn.execute(sql, params) as cursor:
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_all_events(limit: int = 50) -> list[dict]:
    async with _db_conn.execute("SELECT * FROM events ORDER BY created_at DESC LIMIT ?", (limit,)) as cursor:
        rows = await cursor.fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["signal_ids"] = json.loads(d["signal_ids"])
            d["actors"] = json.loads(d["actors"])
            result.append(d)
        return result


async def store_session(session) -> None:
    await _db_conn.execute(
        """INSERT OR REPLACE INTO sessions VALUES (?,?,?,?)""",
        (
            session.session_id,
            session.created_at.isoformat(),
            session.last_active.isoformat(),
            json.dumps(session.context_data, default=str),
        ),
    )
    await _db_conn.commit()


async def get_session(session_id: str) -> dict | None:
    async with _db_conn.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,)) as cursor:
        row = await cursor.fetchone()
        if row:
            d = dict(row)
            d["context_data"] = json.loads(d["context_data"])
            return d
    return None


async def get_all_sessions() -> list[dict]:
    async with _db_conn.execute("SELECT * FROM sessions ORDER BY last_active DESC") as cursor:
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def store_versioned_brief(versioned_brief) -> None:
    await _db_conn.execute(
        """INSERT OR REPLACE INTO brief_versions VALUES (?,?,?,?,?,?,?,?)""",
        (
            versioned_brief.version_id,
            versioned_brief.session_id,
            versioned_brief.brief.brief_id,
            versioned_brief.version,
            versioned_brief.status,
            json.dumps(versioned_brief.model_dump(), default=str),
            json.dumps(versioned_brief.improvements, default=str),
            versioned_brief.created_at.isoformat(),
        ),
    )
    await _db_conn.commit()


async def get_versioned_briefs(session_id: str) -> list[dict]:
    async with _db_conn.execute(
        "SELECT payload FROM brief_versions WHERE session_id = ? ORDER BY version ASC",
        (session_id,)
    ) as cursor:
        rows = await cursor.fetchall()
        return [json.loads(r["payload"]) for r in rows]


async def get_latest_versioned_brief(session_id: str) -> dict | None:
    async with _db_conn.execute(
        "SELECT payload FROM brief_versions WHERE session_id = ? ORDER BY version DESC LIMIT 1",
        (session_id,)
    ) as cursor:
        row = await cursor.fetchone()
        if row:
            return json.loads(row["payload"])
    return None


async def store_suggestion(suggestion) -> None:
    await _db_conn.execute(
        """INSERT OR REPLACE INTO suggestions VALUES (?,?,?,?,?,?,?)""",
        (
            suggestion.id,
            suggestion.session_id,
            suggestion.brief_id,
            suggestion.type,
            suggestion.prompt,
            suggestion.reason,
            1 if suggestion.used else 0,
        ),
    )
    await _db_conn.commit()


async def get_session_suggestions(session_id: str) -> list[dict]:
    async with _db_conn.execute(
        "SELECT * FROM suggestions WHERE session_id = ? AND used = 0",
        (session_id,)
    ) as cursor:
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def delete_session(session_id: str) -> None:
    await _db_conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
    await _db_conn.execute("DELETE FROM brief_versions WHERE session_id = ?", (session_id,))
    await _db_conn.execute("DELETE FROM suggestions WHERE session_id = ?", (session_id,))
    await _db_conn.commit()
