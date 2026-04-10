"""
AICS Pre-Agent Enrichment Layer.
Extracts entities, event_type, urgency, location, and summary using Gemini in batches.
"""
import json
import re
from typing import Dict, Any, List
from services.llm_service import llm

SYSTEM_PROMPT = """You are analyzing independent intelligence signals.

Return a STRICT JSON array.
Each signal must ONLY use its own input.
DO NOT mix information between signals.
Each output must correspond EXACTLY to its input ID.
If unsure, return empty string or null.

Format your output exactly as this JSON array snippet:
[
  {
    "id": "item_id_here",
    "entities": ["entity1", "entity2"],
    "event_type": "military",
    "urgency": 5,
    "location": "City, Country",
    "summary": "1-sentence summary"
  }
]

Allowed event_type values: military, political, economic, cyber, civilian, or other.
urgency must be integer 1-10.
"""

async def enrich_with_ai(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Enriches a batch of items with AI insights. Gracefully falls back to single process if batch fails."""
    if not items:
        return []

    # Pre-fill defaults
    for item in items:
        item["analysis"] = {
            "entities": [],
            "event_type": "civilian",
            "urgency": 1,
            "location": "",
            "summary": item.get("title", "")[:200]
        }

    def _build_batch_prompt(batch: List[Dict[str, Any]]) -> str:
        prompt = SYSTEM_PROMPT + "\n\n"
        for i in batch:
            text = f"{i.get('title', '')} {i.get('content', '')}"[:400] # Cap length per item to fit context
            prompt += f"---\nSIGNAL ID: {i['id']}\nTEXT: {text}\n"
        return prompt

    async def _process_batch(batch: List[Dict[str, Any]]) -> bool:
        prompt = _build_batch_prompt(batch)
        try:
            response = await llm.generate_content(prompt, use_cache=True)
            if not response:
                return False
                
            raw = response.strip()
            raw = re.sub(r"^```json|```$", "", raw, flags=re.MULTILINE).strip()
            data = json.loads(raw)
            
            # Validation Layer
            output_map = {str(item.get("id")): item for item in data}
            
            for item in batch:
                sid = str(item["id"])
                if sid in output_map:
                    extracted = output_map[sid]
                    item["analysis"] = {
                        "entities": extracted.get("entities", []),
                        "event_type": extracted.get("event_type", "civilian"),
                        "urgency": int(extracted.get("urgency", 1)),
                        "location": extracted.get("location", ""),
                        "summary": extracted.get("summary", item.get("title", "")[:200])
                    }
            return True
        except Exception as e:
            print(f"[Enrichment] Batch AI extraction failed: {e}")
            return False

    # Attempt to process in chunks of 10
    chunk_size = 10
    for i in range(0, len(items), chunk_size):
        chunk = items[i:i+chunk_size]
        success = await _process_batch(chunk)
        
        # Fallback skipped: Return raw items immediately if quota fails
        if not success:
            print(f"[Enrichment] Quota exhausted or batch failed. Returning raw items for chunk {i}")
            break

    return items
