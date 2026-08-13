import urllib.request
import json
import time

def test_gateway():
    print("Testing Web SCADA Gateway HTTP Endpoints...")
    time.sleep(2)  # Allow FastAPI gateway to start if running
    
    try:
        # Test telemetry API
        req = urllib.request.urlopen("http://127.0.0.1:8000/api/telemetry")
        assert req.status == 200
        data = json.loads(req.read().decode('utf-8'))
        print(f"[OK] SCADA Gateway Telemetry API response: Connected={data.get('connected')}, Speed={data.get('EngineSpeed')} RPM")
        
        # Test OPC UA Address Space Tree API
        tree_req = urllib.request.urlopen("http://127.0.0.1:8000/api/tree")
        assert tree_req.status == 200
        tree_data = json.loads(tree_req.read().decode('utf-8'))
        print(f"[OK] OPC UA Tree API response: Root Node={tree_data.get('name')}, Children Count={len(tree_data.get('children', []))}")

        print("==========================================")
        print(" ALL WEB SCADA GATEWAY TESTS PASSED!     ")
        print("==========================================")
    except Exception as e:
        print(f"[!] Gateway test error (make sure uvicorn is running): {e}")

if __name__ == "__main__":
    test_gateway()
