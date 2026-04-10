import urllib.request
import json
import time

def request(method, url, data=None):
    req = urllib.request.Request(url, method=method)
    if data:
        req.add_header("Content-Type", "application/json")
        data = json.dumps(data).encode("utf-8")
    try:
        r = urllib.request.urlopen(req, data=data)
        return json.loads(r.read())
    except Exception as e:
        print(f"Error {e}")
        return None

def test():
    # 1. Create session
    print("Creating session...")
    res = request("POST", "http://localhost:8000/sessions/")
    session_id = res['session']['session_id']
    print(f"Session: {session_id}")
    
    # 2. Simulate
    print("\nTriggering simulation...")
    sim_data = {"summary": "Possible troop movements near border", "location": "Testland", "session_id": session_id}
    res = request("POST", "http://localhost:8000/simulate/", sim_data)
    print("Simulation triggered.")
    
    # 3. Check versions
    print("\nFetching versions...")
    res = request("GET", f"http://localhost:8000/sessions/{session_id}/versions")
    versions = res.get('versions', [])
    for v in versions:
        print(f"Version {v['version']} - Status: {v['status']}")
        blocks = v.get('blocks', {})
        for block_name, block in blocks.items():
            print(f"  {block_name}: conf={block['confidence']}, phase={block['phase']}")
    
    # 4. Check Suggestions
    print("\nFetching suggestions...")
    res = request("GET", f"http://localhost:8000/sessions/{session_id}/suggestions")
    print(json.dumps(res.get('suggestions', []), indent=2))

if __name__ == "__main__":
    test()
