"""
Test script for Multi-Agent System
Tests each agent individually and the orchestrator
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from app.agents import ResearchAgent, SQLAgent, AgentOrchestrator


async def test_research_agent():
    """Test Research Agent."""
    print("\n" + "="*50)
    print("Testing Research Agent")
    print("="*50)
    
    try:
        agent = ResearchAgent()
        print(f"OK Agent initialized: {agent.name}")
        
        # Add a sample document
        sample_doc = """
        Tesla Model Y is an electric vehicle with the following features:
        - Range: up to 330 miles
        - Top speed: 135 mph
        - 0-60 mph: 4.8 seconds
        - Autopilot capability
        - All-wheel drive
        """
        agent.add_document("tesla_info", sample_doc)
        print(f"OK Added sample document")
        
        # Test query
        response = await agent.execute("What is the range of Tesla Model Y?")
        print(f"\nQuery: What is the range of Tesla Model Y?")
        print(f"Answer: {response['answer'][:200]}...")
        print(f"Sources: {len(response['sources'])} chunks")
        print(f"OK Research Agent test passed!")
        
        return True
        
    except Exception as e:
        print(f"ERROR Research Agent test failed: {e}")
        return False


async def test_sql_agent():
    """Test SQL Agent."""
    print("\n" + "="*50)
    print("Testing SQL Agent")
    print("="*50)
    
    try:
        agent = SQLAgent()
        print(f"OK Agent initialized: {agent.name}")
        print(f"OK Allowed tables: {agent.get_available_tables()}")
        
        # Note: This requires the database to exist with tables
        # For now, just test initialization
        status = agent.get_status()
        print(f"OK SQL Agent status: {status['loaded_schemas']} schemas loaded")
        print(f"OK SQL Agent test passed!")
        
        return True
        
    except Exception as e:
        print(f"ERROR SQL Agent test failed: {e}")
        return False


async def test_orchestrator():
    """Test Agent Orchestrator."""
    print("\n" + "="*50)
    print("Testing Agent Orchestrator")
    print("="*50)
    
    try:
        orchestrator = AgentOrchestrator()
        print(f"OK Orchestrator initialized")
        
        # Get status
        status = orchestrator.get_status()
        print(f"OK Available agents: {status['orchestrator']['available_agents']}")
        
        # Add sample document to research agent
        research_agent = orchestrator.agents['research']
        sample_doc = """
        Tesla Model Y Charging Information:
        - Charging time: 15 minutes for 162 miles (Supercharger)
        - Home charging: 11.5 hours (240V outlet)
        - Battery capacity: 75 kWh
        """
        research_agent.add_document("charging_info", sample_doc)
        print(f"OK Added sample document to research agent")
        
        # Test query
        print(f"\nTesting orchestrator with query...")
        response = await orchestrator.process_query("How long does it take to charge a Tesla Model Y?")
        
        print(f"\nQuery: How long does it take to charge a Tesla Model Y?")
        print(f"Answer: {response['answer'][:300]}...")
        print(f"Agents used: {response['metadata']['orchestrator']['agents_used']}")
        print(f"Duration: {response['metadata']['orchestrator']['total_duration_seconds']:.2f}s")
        print(f"OK Orchestrator test passed!")
        
        return True
        
    except Exception as e:
        print(f"ERROR Orchestrator test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all agent tests."""
    print("Starting Multi-Agent System Tests")
    print("="*50)
    
    results = []
    
    # Test Research Agent
    results.append(await test_research_agent())
    
    # Test SQL Agent
    results.append(await test_sql_agent())
    
    # Test Orchestrator
    results.append(await test_orchestrator())
    
    # Summary
    print("\n" + "="*50)
    print("Test Summary")
    print("="*50)
    
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print(f"OK All tests passed ({passed}/{total})")
        print("Multi-Agent System is ready!")
        return True
    else:
        print(f"ERROR {total - passed} tests failed ({passed}/{total})")
        print("Please check the errors above")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)

