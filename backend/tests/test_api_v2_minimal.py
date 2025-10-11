"""
Minimal test for V2 API - imports only V2 components
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))


async def test_chat_service():
    """Test ChatServiceV2 directly without FastAPI."""
    print("\n" + "="*50)
    print("Testing ChatServiceV2 Directly")
    print("="*50)
    
    try:
        # Import only V2 components
        from app.services.chat_service_v2 import ChatServiceV2
        
        print("OK ChatServiceV2 imported successfully")
        
        # Create service
        service = ChatServiceV2()
        print("OK ChatServiceV2 initialized")
        
        # Get status
        status = service.get_status()
        print(f"OK Service status: {status['service']}")
        print(f"OK Orchestrator has {len(status['orchestrator']['orchestrator']['available_agents'])} agents")
        print(f"OK Agents: {status['orchestrator']['orchestrator']['available_agents']}")
        
        return True
        
    except Exception as e:
        print(f"ERROR Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_orchestrator_direct():
    """Test Orchestrator directly."""
    print("\n" + "="*50)
    print("Testing Orchestrator Directly")
    print("="*50)
    
    try:
        from app.agents import AgentOrchestrator
        
        print("OK AgentOrchestrator imported successfully")
        
        # Create orchestrator
        orchestrator = AgentOrchestrator()
        print("OK Orchestrator initialized")
        
        # Get status
        status = orchestrator.get_status()
        print(f"OK Agents available: {status['orchestrator']['available_agents']}")
        
        # Test simple query (without DB)
        print("\nTesting simple query...")
        result = await orchestrator.process_query("What is 2+2?")
        
        print(f"OK Query processed")
        print(f"Answer: {result['answer'][:200]}...")
        print(f"Agents used: {result['metadata']['orchestrator']['agents_used']}")
        
        return True
        
    except Exception as e:
        print(f"ERROR Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all tests."""
    print("Starting V2 Component Tests")
    print("="*50)
    
    results = []
    
    # Test ChatServiceV2
    results.append(await test_chat_service())
    
    # Test Orchestrator
    results.append(await test_orchestrator_direct())
    
    # Summary
    print("\n" + "="*50)
    print("Test Summary")
    print("="*50)
    
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"OK All tests passed ({passed}/{total})")
        print("V2 Components are ready!")
        return True
    else:
        print(f"ERROR {total - passed} tests failed ({passed}/{total})")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)

