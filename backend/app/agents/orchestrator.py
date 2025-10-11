"""
Multi-Agent Orchestrator
Manages and coordinates multiple agents, runs them in parallel, and aggregates responses
"""
from typing import Dict, Any, List, Optional
import asyncio
import logging
from datetime import datetime

from langchain.schema import HumanMessage, AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

from .base_agent import BaseAgent
from .research_agent import ResearchAgent
from .sql_agent import SQLAgent
from .mcp_agent import MCPAgent
from app.core.config import settings


logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """Orchestrates multiple agents to answer user queries."""
    
    def __init__(self):
        """Initialize the orchestrator with all available agents."""
        self.agents: Dict[str, BaseAgent] = {}
        
        # Initialize agents
        self._initialize_agents()
        
        # Create LLM for orchestration decisions
        llm_config = settings.get_llm_config()
        if llm_config['provider'] == 'google':
            self.llm = ChatGoogleGenerativeAI(
                model=llm_config['model'],
                google_api_key=llm_config['api_key'],
                temperature=0.1
            )
        elif llm_config['provider'] == 'openai':
            self.llm = ChatOpenAI(
                model=llm_config['model'],
                openai_api_key=llm_config['api_key'],
                temperature=0.1
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {llm_config['provider']}")
    
    def _initialize_agents(self):
        """Initialize all available agents."""
        try:
            # Research Agent
            research_agent = ResearchAgent()
            self.agents['research'] = research_agent
            logger.info(f"Initialized {research_agent.name}")
            
            # SQL Agent
            sql_agent = SQLAgent()
            self.agents['sql'] = sql_agent
            logger.info(f"Initialized {sql_agent.name}")
            
            # MCP Agent
            mcp_agent = MCPAgent()
            self.agents['mcp'] = mcp_agent
            logger.info(f"Initialized {mcp_agent.name}")
            
            logger.info(f"Orchestrator initialized with {len(self.agents)} agents")
            
        except Exception as e:
            logger.error(f"Error initializing agents: {e}")
            raise
    
    async def _determine_relevant_agents(self, query: str) -> List[str]:
        """
        Determine which agents are relevant for the query using LLM.
        
        Returns:
            List of agent names to use
        """
        agent_descriptions = []
        for name, agent in self.agents.items():
            agent_descriptions.append(f"- {name}: {agent.description}")
        
        prompt = f"""Analyze this user query and determine which agents should handle it.

Available Agents:
{chr(10).join(agent_descriptions)}

User Query: {query}

Instructions:
- Return ONLY the agent names that are relevant (comma-separated)
- You can select multiple agents if needed
- Valid options: {', '.join(self.agents.keys())}
- Example response: "research,sql" or "research" or "sql"

Response (agent names only):"""
        
        messages = [HumanMessage(content=prompt)]
        response = await self.llm.ainvoke(messages)
        
        # Parse response
        selected_agents = []
        response_text = response.content.strip().lower()
        
        for agent_name in self.agents.keys():
            if agent_name in response_text:
                selected_agents.append(agent_name)
        
        # If no agents selected, use research as default
        if not selected_agents:
            selected_agents = ['research']
        
        logger.info(f"Selected agents: {selected_agents}")
        return selected_agents
    
    async def _run_agents_parallel(self, agent_names: List[str], query: str, context: Dict[str, Any] = None) -> Dict[str, Dict[str, Any]]:
        """
        Run multiple agents in parallel.
        
        Returns:
            Dictionary mapping agent names to their responses
        """
        tasks = []
        agent_name_map = []
        
        for agent_name in agent_names:
            if agent_name in self.agents:
                agent = self.agents[agent_name]
                task = agent.execute(query, context)
                tasks.append(task)
                agent_name_map.append(agent_name)
        
        # Run all agents in parallel
        logger.info(f"Running {len(tasks)} agents in parallel...")
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Map results to agent names
        agent_responses = {}
        for i, agent_name in enumerate(agent_name_map):
            result = results[i]
            
            if isinstance(result, Exception):
                logger.error(f"Agent {agent_name} failed: {result}")
                agent_responses[agent_name] = {
                    'answer': f"Agent {agent_name} encountered an error",
                    'sources': [],
                    'metadata': {
                        'agent': agent_name,
                        'error': True,
                        'error_message': str(result)
                    }
                }
            else:
                agent_responses[agent_name] = result
        
        return agent_responses
    
    async def _aggregate_responses(self, query: str, agent_responses: Dict[str, Dict[str, Any]]) -> str:
        """
        Aggregate responses from multiple agents into a single coherent answer.
        """
        if len(agent_responses) == 1:
            # Single agent, return its answer directly
            return list(agent_responses.values())[0]['answer']
        
        # Multiple agents - aggregate their responses
        responses_text = []
        for agent_name, response in agent_responses.items():
            agent = self.agents.get(agent_name)
            agent_display_name = agent.name if agent else agent_name
            responses_text.append(f"**{agent_display_name}:**\n{response['answer']}")
        
        aggregation_prompt = f"""You are an AI assistant that combines information from multiple specialized agents.

User Question: {query}

Responses from different agents:
{chr(10).join(responses_text)}

Instructions:
- Synthesize these responses into ONE comprehensive, coherent answer
- Include all relevant information from all agents
- Remove redundancy
- Maintain a natural, conversational tone
- If agents provide conflicting information, note that
- Cite which agent provided which information when relevant

Final Answer:"""
        
        messages = [HumanMessage(content=aggregation_prompt)]
        response = await self.llm.ainvoke(messages)
        
        return response.content
    
    def _collect_sources(self, agent_responses: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Collect and organize sources from all agent responses."""
        all_sources = []
        
        for agent_name, response in agent_responses.items():
            sources = response.get('sources', [])
            for source in sources:
                source['agent'] = agent_name
                all_sources.append(source)
        
        return all_sources
    
    def _collect_metadata(self, agent_responses: Dict[str, Dict[str, Any]], start_time: datetime, selected_agents: List[str]) -> Dict[str, Any]:
        """Collect and organize metadata from the orchestration process."""
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        agent_metadata = {}
        for agent_name, response in agent_responses.items():
            agent_metadata[agent_name] = response.get('metadata', {})
        
        return {
            'orchestrator': {
                'total_duration_seconds': duration,
                'agents_used': selected_agents,
                'agents_count': len(selected_agents),
                'parallel_execution': len(selected_agents) > 1
            },
            'agents': agent_metadata
        }
    
    async def process_query(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Process a user query using the multi-agent system.
        
        Args:
            query: User query
            context: Additional context
            
        Returns:
            Aggregated response from all relevant agents
        """
        start_time = datetime.now()
        
        try:
            logger.info(f"Orchestrator processing query: {query[:100]}...")
            
            # Step 1: Determine which agents to use
            selected_agents = await self._determine_relevant_agents(query)
            logger.info(f"Selected {len(selected_agents)} agent(s): {selected_agents}")
            
            # Step 2: Run agents in parallel
            agent_responses = await self._run_agents_parallel(selected_agents, query, context)
            logger.info(f"Received responses from {len(agent_responses)} agent(s)")
            
            # Step 3: Aggregate responses
            final_answer = await self._aggregate_responses(query, agent_responses)
            logger.info("Aggregated final answer")
            
            # Step 4: Collect sources and metadata
            sources = self._collect_sources(agent_responses)
            metadata = self._collect_metadata(agent_responses, start_time, selected_agents)
            
            logger.info(f"Orchestrator completed in {metadata['orchestrator']['total_duration_seconds']:.2f}s")
            
            return {
                'answer': final_answer,
                'sources': sources,
                'metadata': metadata
            }
            
        except Exception as e:
            logger.error(f"Orchestrator error: {e}")
            return {
                'answer': f"Sorry, I encountered an error while processing your request: {str(e)}",
                'sources': [],
                'metadata': {
                    'orchestrator': {
                        'error': True,
                        'error_message': str(e)
                    }
                }
            }
    
    def get_status(self) -> Dict[str, Any]:
        """Get status of orchestrator and all agents."""
        agent_statuses = {}
        for name, agent in self.agents.items():
            agent_statuses[name] = agent.get_status()
        
        return {
            'orchestrator': {
                'agent_count': len(self.agents),
                'available_agents': list(self.agents.keys()),
                'llm_provider': settings.llm_provider,
                'llm_model': settings.llm_model
            },
            'agents': agent_statuses
        }
    
    def add_agent(self, name: str, agent: BaseAgent):
        """Add a new agent to the orchestrator."""
        self.agents[name] = agent
        logger.info(f"Added agent: {name}")
    
    def remove_agent(self, name: str):
        """Remove an agent from the orchestrator."""
        if name in self.agents:
            del self.agents[name]
            logger.info(f"Removed agent: {name}")
    
    def reset_all_agents(self):
        """Reset conversation history for all agents."""
        for agent in self.agents.values():
            agent.reset_history()
        logger.info("Reset all agents")

