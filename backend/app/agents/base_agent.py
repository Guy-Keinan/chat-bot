"""
Base Agent for V2 Multi-Agent System
Provides common functionality for all agents
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import asyncio
import logging

from langchain.schema import BaseMessage, HumanMessage, AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

from app.core.config import settings


logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Base class for all agents in the multi-agent system."""
    
    def __init__(self, name: str, description: str, tools: List[str] = None):
        """
        Initialize the base agent.
        
        Args:
            name: Agent name
            description: Agent description
            tools: List of available tools
        """
        self.name = name
        self.description = description
        self.tools = tools or []
        self.llm = self._create_llm()
        self.conversation_history: List[BaseMessage] = []
        
    def _create_llm(self):
        """Create LLM instance based on configuration."""
        llm_config = settings.get_llm_config()
        
        if llm_config['provider'] == 'google':
            return ChatGoogleGenerativeAI(
                model=llm_config['model'],
                google_api_key=llm_config['api_key'],
                temperature=0.1
            )
        elif llm_config['provider'] == 'openai':
            return ChatOpenAI(
                model=llm_config['model'],
                openai_api_key=llm_config['api_key'],
                temperature=0.1
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {llm_config['provider']}")
    
    @abstractmethod
    async def process_query(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Process a query and return a response.
        
        Args:
            query: User query
            context: Additional context
            
        Returns:
            Response dictionary with answer, sources, and metadata
        """
        pass
    
    async def _call_llm(self, messages: List[BaseMessage]) -> str:
        """Call the LLM with messages."""
        try:
            response = await self.llm.ainvoke(messages)
            return response.content
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            raise
    
    def add_to_history(self, message: BaseMessage):
        """Add message to conversation history."""
        self.conversation_history.append(message)
        
        # Keep only last 10 messages to prevent context overflow
        if len(self.conversation_history) > 10:
            self.conversation_history = self.conversation_history[-10:]
    
    def get_system_prompt(self) -> str:
        """Get system prompt for this agent."""
        return f"""You are {self.name}, a specialized AI agent.

Description: {self.description}

Available tools: {', '.join(self.tools) if self.tools else 'None'}

Instructions:
- Provide accurate, helpful responses
- Use available tools when appropriate
- Be concise but comprehensive
- Always cite sources when available
"""
    
    async def execute(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Execute the agent with error handling.
        
        Args:
            query: User query
            context: Additional context
            
        Returns:
            Response dictionary
        """
        try:
            logger.info(f"{self.name} processing query: {query[:100]}...")
            
            # Add user message to history
            self.add_to_history(HumanMessage(content=query))
            
            # Process the query
            result = await self.process_query(query, context)
            
            # Add AI response to history
            if 'answer' in result:
                self.add_to_history(AIMessage(content=result['answer']))
            
            logger.info(f"{self.name} completed processing")
            return result
            
        except Exception as e:
            logger.error(f"{self.name} error: {e}")
            return {
                'answer': f"Sorry, {self.name} encountered an error: {str(e)}",
                'sources': [],
                'metadata': {
                    'agent': self.name,
                    'error': True,
                    'error_message': str(e)
                }
            }
    
    def reset_history(self):
        """Reset conversation history."""
        self.conversation_history = []
    
    def get_status(self) -> Dict[str, Any]:
        """Get agent status information."""
        return {
            'name': self.name,
            'description': self.description,
            'tools': self.tools,
            'history_length': len(self.conversation_history),
            'llm_provider': settings.llm_provider,
            'llm_model': settings.llm_model
        }
