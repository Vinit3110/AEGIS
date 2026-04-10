"""
AICS Ingestors: Normalization & Deduplication.
"""
import hashlib
from typing import List, Dict, Any

def normalize(item: Dict[str, Any]) -> Dict[str, Any]:
    """Convert disparate API structures into a single unified schema."""
    title = item.get("title") or ""
    source = item.get("source") or "unknown"
    
    # Create stable hash
    item_id = hashlib.sha256((title.lower() + source).encode('utf-8')).hexdigest()
    
    return {
        "id": hashlib.sha256((item.get("url", "") + title).encode("utf-8")).hexdigest() if item.get("url") else item_id,
        "source": source,
        "title": title,
        "content": f"{title} {item.get('summary') or item.get('content') or item.get('text', '')}".strip(),
        "url": item.get("link") or item.get("url") or "",
        "timestamp": item.get("published") or item.get("publishedAt") or item.get("created") or item.get("seendate") or "",
    }


def deduplicate(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Strictly filter out duplicates based on title and source."""
    seen = {}
    unique = []

    for item in items:
        # Normalization lowercase keying
        key = (item["title"].lower().strip(), item["source"])
        if not key[0]:
            continue # skip empty titles
            
        if key not in seen:
            item["_frequency"] = 1
            seen[key] = item
            unique.append(item)
        else:
            seen[key]["_frequency"] += 1

    return unique
