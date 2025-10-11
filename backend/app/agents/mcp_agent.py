"""
MCP Agent - Model Context Protocol Agent
Connects to external data sources using NHTSA Vehicle Safety API
"""
import json
import logging
from typing import Dict, Any, List, Optional
import aiohttp
import asyncio
from datetime import datetime

from app.agents.base_agent import BaseAgent

logger = logging.getLogger(__name__)


class MCPAgent(BaseAgent):
    """Agent that connects to external data sources via MCP."""
    
    def __init__(self):
        super().__init__(
            name="MCP Agent",
            description="Specialized in accessing external vehicle safety data, recalls, and maintenance information. Use for questions about Tesla recalls, safety issues, NHTSA investigations, and vehicle complaints.",
            tools=["nhtsa_api", "external_data", "safety_check"]
        )
        
        # NHTSA API base URL
        self.nhtsa_base_url = "https://api.nhtsa.gov"
        
        # Cache for API responses (simple in-memory cache)
        self._cache: Dict[str, Any] = {}
        self._cache_timeout = 3600  # 1 hour
        
    async def _make_api_request(self, url: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Make an async HTTP request to external API.
        
        Args:
            url: API endpoint URL
            params: Query parameters
            
        Returns:
            API response as dictionary
        """
        try:
            # Check cache first
            cache_key = f"{url}:{json.dumps(params or {}, sort_keys=True)}"
            if cache_key in self._cache:
                cached_data, timestamp = self._cache[cache_key]
                if datetime.now().timestamp() - timestamp < self._cache_timeout:
                    logger.info(f"Using cached data for {url}")
                    return cached_data
            
            # Make API request
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        # Cache the response
                        self._cache[cache_key] = (data, datetime.now().timestamp())
                        
                        logger.info(f"API request successful: {url}")
                        return data
                    else:
                        logger.error(f"API request failed: {response.status} - {url}")
                        return {"error": f"API request failed with status {response.status}"}
                        
        except Exception as e:
            logger.error(f"Error making API request to {url}: {e}")
            return {"error": str(e)}
    
    async def get_tesla_recalls(self, model: str = "Model Y", year: str = "2022") -> Dict[str, Any]:
        """
        Get Tesla recalls from NHTSA API.
        
        Args:
            model: Tesla model (e.g., "Model Y")
            year: Vehicle year
            
        Returns:
            Recall information
        """
        try:
            # NHTSA API endpoint for recalls
            url = f"{self.nhtsa_base_url}/recalls/recallsByVehicle"
            params = {
                "make": "TESLA",
                "model": model.upper(),
                "modelYear": year
            }
            
            logger.info(f"Fetching Tesla recalls for {year} {model}")
            data = await self._make_api_request(url, params)
            
            if "error" not in data:
                recalls = data.get("results", [])
                logger.info(f"Found {len(recalls)} recalls for Tesla {year} {model}")
                return {
                    "recalls": recalls,
                    "count": len(recalls),
                    "model": model,
                    "year": year
                }
            else:
                return data
                
        except Exception as e:
            logger.error(f"Error fetching Tesla recalls: {e}")
            return {"error": str(e)}
    
    async def get_tesla_complaints(self, model: str = "Model Y", year: str = "2022") -> Dict[str, Any]:
        """
        Get Tesla complaints from NHTSA API.
        
        Args:
            model: Tesla model
            year: Vehicle year
            
        Returns:
            Complaint information
        """
        try:
            # NHTSA API endpoint for complaints
            url = f"{self.nhtsa_base_url}/complaints/complaintsByVehicle"
            params = {
                "make": "TESLA",
                "model": model.upper(),
                "modelYear": year
            }
            
            logger.info(f"Fetching Tesla complaints for {year} {model}")
            data = await self._make_api_request(url, params)
            
            if "error" not in data:
                complaints = data.get("results", [])
                logger.info(f"Found {len(complaints)} complaints for Tesla {year} {model}")
                return {
                    "complaints": complaints,
                    "count": len(complaints),
                    "model": model,
                    "year": year
                }
            else:
                return data
                
        except Exception as e:
            logger.error(f"Error fetching Tesla complaints: {e}")
            return {"error": str(e)}
    
    async def get_tesla_safety_ratings(self, model: str = "Model Y", year: str = "2022") -> Dict[str, Any]:
        """
        Get Tesla safety ratings from NHTSA API.
        
        Args:
            model: Tesla model
            year: Vehicle year
            
        Returns:
            Safety rating information
        """
        try:
            # NHTSA API endpoint for safety ratings
            url = f"{self.nhtsa_base_url}/SafetyRatings/modelyear/{year}/make/TESLA/model/{model.upper()}"
            
            logger.info(f"Fetching Tesla safety ratings for {year} {model}")
            data = await self._make_api_request(url)
            
            if "error" not in data:
                results = data.get("Results", [])
                logger.info(f"Found {len(results)} safety rating results for Tesla {year} {model}")
                return {
                    "safety_ratings": results,
                    "count": len(results),
                    "model": model,
                    "year": year
                }
            else:
                return data
                
        except Exception as e:
            logger.error(f"Error fetching Tesla safety ratings: {e}")
            return {"error": str(e)}
    
    async def process_query(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Process a query using external data sources.
        
        Args:
            query: User query
            context: Additional context
            
        Returns:
            Response with answer, sources, and metadata
        """
        try:
            logger.info(f"MCP Agent processing: {query[:100]}...")
            
            # Extract model and year from query (simple extraction)
            model = "Model Y"  # Default
            year = "2022"      # Default
            
            query_lower = query.lower()
            
            # Determine what data to fetch based on query
            if any(word in query_lower for word in ["recall", "recalls", "recalled"]):
                logger.info("Query about recalls detected")
                data = await self.get_tesla_recalls(model, year)
                source_type = "recall"
                
            elif any(word in query_lower for word in ["complaint", "complaints", "problem", "problems", "issue", "issues"]):
                logger.info("Query about complaints detected")
                data = await self.get_tesla_complaints(model, year)
                source_type = "complaint"
                
            elif any(word in query_lower for word in ["safety", "rating", "ratings", "crash", "crash test"]):
                logger.info("Query about safety ratings detected")
                data = await self.get_tesla_safety_ratings(model, year)
                source_type = "safety_rating"
                
            else:
                # Default: try to get recalls (most common query)
                logger.info("Default: fetching recalls")
                data = await self.get_tesla_recalls(model, year)
                source_type = "recall"
            
            # Generate response based on data
            if "error" in data:
                answer = f"Sorry, I couldn't fetch external data: {data['error']}"
                sources = []
            else:
                answer = await self._generate_response_from_data(query, data, source_type)
                sources = [{
                    'type': 'external_api',
                    'source': 'NHTSA',
                    'data_type': source_type,
                    'count': data.get('count', 0),
                    'model': model,
                    'year': year
                }]
            
            logger.info(f"MCP Agent completed processing")
            
            return {
                'answer': answer,
                'sources': sources,
                'metadata': {
                    'agent': self.name,
                    'external_apis_used': ['NHTSA'],
                    'data_type': source_type,
                    'model': model,
                    'year': year
                }
            }
            
        except Exception as e:
            logger.error(f"MCP Agent error: {e}")
            return {
                'answer': f"Sorry, I encountered an error accessing external data: {str(e)}",
                'sources': [],
                'metadata': {
                    'agent': self.name,
                    'error': True,
                    'error_message': str(e)
                }
            }
    
    async def _generate_response_from_data(self, query: str, data: Dict[str, Any], source_type: str) -> str:
        """
        Generate natural language response from API data.
        
        Args:
            query: Original user query
            data: API response data
            source_type: Type of data (recall, complaint, safety_rating)
            
        Returns:
            Natural language response
        """
        try:
            # Use LLM to generate response from structured data
            if source_type == "recall":
                recalls = data.get("recalls", [])
                if recalls:
                    response = f"Based on NHTSA data, I found {len(recalls)} recall(s) for Tesla {data['model']} {data['year']}:\n\n"
                    for i, recall in enumerate(recalls[:3], 1):  # Show first 3
                        response += f"{i}. **{recall.get('Component', 'Unknown Component')}**\n"
                        response += f"   - Recall Date: {recall.get('RecallDate', 'N/A')}\n"
                        response += f"   - Summary: {recall.get('Summary', 'No summary available')[:200]}...\n\n"
                    
                    if len(recalls) > 3:
                        response += f"... and {len(recalls) - 3} more recalls.\n\n"
                    
                    response += "For complete details, visit the NHTSA website or contact Tesla service."
                else:
                    response = f"Great news! No recalls found for Tesla {data['model']} {data['year']} according to NHTSA data."
            
            elif source_type == "complaint":
                complaints = data.get("complaints", [])
                if complaints:
                    response = f"Based on NHTSA data, I found {len(complaints)} complaint(s) for Tesla {data['model']} {data['year']}:\n\n"
                    for i, complaint in enumerate(complaints[:3], 1):  # Show first 3
                        response += f"{i}. **{complaint.get('Component', 'Unknown Component')}**\n"
                        response += f"   - Date: {complaint.get('DateOfIncident', 'N/A')}\n"
                        response += f"   - Summary: {complaint.get('Summary', 'No summary available')[:200]}...\n\n"
                    
                    if len(complaints) > 3:
                        response += f"... and {len(complaints) - 3} more complaints.\n\n"
                    
                    response += "Note: Complaints don't necessarily indicate defects. Visit NHTSA for more details."
                else:
                    response = f"No complaints found for Tesla {data['model']} {data['year']} in NHTSA database."
            
            elif source_type == "safety_rating":
                ratings = data.get("safety_ratings", [])
                if ratings:
                    response = f"Based on NHTSA data, here are the safety ratings for Tesla {data['model']} {data['year']}:\n\n"
                    for rating in ratings:
                        response += f"**Overall Rating: {rating.get('OverallRating', 'N/A')}**\n"
                        response += f"- Frontal Crash: {rating.get('OverallFrontCrashRating', 'N/A')}\n"
                        response += f"- Side Crash: {rating.get('OverallSideCrashRating', 'N/A')}\n"
                        response += f"- Rollover: {rating.get('RolloverRating', 'N/A')}\n\n"
                    
                    response += "These ratings are from NHTSA crash tests."
                else:
                    response = f"No safety ratings found for Tesla {data['model']} {data['year']} in NHTSA database."
            
            else:
                response = f"External data retrieved: {data.get('count', 0)} records found."
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating response from data: {e}")
            return f"Data retrieved but couldn't format response: {str(e)}"
