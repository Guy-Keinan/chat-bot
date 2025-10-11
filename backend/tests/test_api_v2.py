"""
Quick test for V2 API endpoints
Tests that the new multi-agent API is accessible
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient
from app.main import app


def test_v2_health():
    """Test that V2 status endpoint works."""
    print("\n" + "="*50)
    print("Testing V2 Status Endpoint")
    print("="*50)
    
    client = TestClient(app)
    response = client.get("/api/v2/chat/status")
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Version: {data.get('version')}")
        print(f"Status: {data.get('status')}")
        print(f"Agents: {data.get('system', {}).get('orchestrator', {}).get('orchestrator', {}).get('available_agents', [])}")
        print("OK V2 Status endpoint works!")
        return True
    else:
        print(f"ERROR Status endpoint failed: {response.text}")
        return False


def test_v2_chat_basic():
    """Test basic V2 chat endpoint."""
    print("\n" + "="*50)
    print("Testing V2 Chat Endpoint")
    print("="*50)
    
    client = TestClient(app)
    
    # Simple test query
    request_data = {
        "message": "Hello, how are you?",
        "top_k": 3
    }
    
    print(f"Sending request: {request_data['message']}")
    
    try:
        response = client.post("/api/v2/chat", json=request_data)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"\nAnswer: {data.get('answer', '')[:200]}...")
            print(f"Model: {data.get('model')}")
            print(f"Agents Used: {data.get('tools_used', [])}")
            print(f"Sources: {len(data.get('sources', []))}")
            print("OK V2 Chat endpoint works!")
            return True
        else:
            print(f"ERROR Chat endpoint failed: {response.text}")
            return False
            
    except Exception as e:
        print(f"ERROR Exception during test: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all API tests."""
    print("Starting V2 API Tests")
    print("="*50)
    
    results = []
    
    # Test status endpoint
    results.append(test_v2_health())
    
    # Test chat endpoint
    results.append(test_v2_chat_basic())
    
    # Summary
    print("\n" + "="*50)
    print("Test Summary")
    print("="*50)
    
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"OK All tests passed ({passed}/{total})")
        print("V2 API is ready!")
        return True
    else:
        print(f"ERROR {total - passed} tests failed ({passed}/{total})")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

