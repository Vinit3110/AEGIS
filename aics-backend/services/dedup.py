"""
AICS Dedup Service — 3-layer deduplication logic.

L1: Exact hash check (SHA256-based signal ID).
L2: MinHash LSH for near-duplicate text (Jaccard similarity).
L3: Cosine similarity handled inside the correlator agent post-embedding.
"""

from datasketch import MinHash, MinHashLSH
from collections import deque
from datetime import datetime, timedelta

# --- L1: Exact hash dedup ---
_seen_hashes: set[str] = set()

# --- L2: MinHash LSH dedup ---
_lsh = MinHashLSH(threshold=0.7, num_perm=64)
_window: deque = deque()  # (timestamp, minhash, id)


def l1_check(signal_id: str) -> bool:
    """Return True if this exact signal ID has been seen before."""
    if signal_id in _seen_hashes:
        return True
    _seen_hashes.add(signal_id)
    return False


def l2_check(signal_id: str, text: str) -> bool:
    """
    Return True if a near-duplicate text exists in the sliding window.
    Purges entries older than 30 minutes to keep memory bounded.
    """
    # Purge signals older than 30 min
    cutoff = datetime.utcnow() - timedelta(minutes=30)
    while _window and _window[0][0] < cutoff:
        old = _window.popleft()
        try:
            _lsh.remove(old[2])
        except Exception:
            pass

    m = MinHash(num_perm=64)
    for word in text.lower().split():
        m.update(word.encode())

    result = _lsh.query(m)
    if result:
        return True

    _lsh.insert(signal_id, m)
    _window.append((datetime.utcnow(), m, signal_id))
    return False


def reset():
    """Reset all dedup state — useful for testing."""
    global _seen_hashes, _lsh, _window
    _seen_hashes = set()
    _lsh = MinHashLSH(threshold=0.7, num_perm=64)
    _window = deque()
