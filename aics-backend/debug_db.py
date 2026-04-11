import sqlite3, json

conn = sqlite3.connect('storage/aics.db')
conn.row_factory = sqlite3.Row

# Check global session versions
rows = conn.execute(
    "SELECT session_id, version, status, created_at FROM brief_versions WHERE session_id = 'global' ORDER BY created_at DESC LIMIT 5"
).fetchall()
print("=== Global session brief versions ===")
for r in rows:
    print(dict(r))

# Check latest global payload
r = conn.execute(
    "SELECT payload FROM brief_versions WHERE session_id = 'global' ORDER BY version DESC LIMIT 1"
).fetchone()
if r:
    d = json.loads(r[0])
    print("\n=== Latest global brief ===")
    print("status:", d.get("status"))
    blocks = d.get("blocks", {})
    print("data_mode:", blocks.get("data_mode", "MISSING"))
    print("signal_count:", blocks.get("signal_count", "MISSING"))
    summary = blocks.get("summary", {}).get("content", "")[:100]
    print("summary:", summary)

# Check if old sessions exist that might match the screenshot
print("\n=== All unique session IDs ===")
sids = conn.execute("SELECT DISTINCT session_id FROM brief_versions").fetchall()
for s in sids:
    print(s[0])

# Check the session from screenshot
target_sid = '867b70ed-3a6d-4945-8b9d-5ad00604e729'
r2 = conn.execute(
    "SELECT payload FROM brief_versions WHERE session_id = ? ORDER BY version DESC LIMIT 1",
    (target_sid,)
).fetchone()
if r2:
    d2 = json.loads(r2[0])
    blocks2 = d2.get("blocks", {})
    print(f"\n=== Session {target_sid} ===")
    print("status:", d2.get("status"))
    print("data_mode:", blocks2.get("data_mode", "MISSING"))
    print("summary:", blocks2.get("summary", {}).get("content", "")[:200])

conn.close()
