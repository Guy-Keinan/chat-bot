"""
Comprehensive tests for MCP Agent NHTSA Integration
Tests the Model Context Protocol implementation with NHTSA API
"""
import pytest
import json
from unittest.mock import Mock, patch, AsyncMock
from aiohttp import ClientSession

from app.agents.mcp_agent import MCPAgent


class TestMCPAgentNHTSA:
    """Test MCP Agent NHTSA functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        self.mcp_agent = MCPAgent()
        
    def test_mcp_agent_initialization(self):
        """Test MCP Agent initializes correctly"""
        assert self.mcp_agent.name == "MCP Agent"
        assert "vehicle safety data" in self.mcp_agent.description
        assert "nhtsa_api" in self.mcp_agent.tools
        assert self.mcp_agent.base_url == "https://api.nhtsa.gov"
        
    def test_mcp_agent_has_llm(self):
        """Test MCP Agent has LLM configured"""
        assert self.mcp_agent.llm is not None
        assert hasattr(self.mcp_agent, 'llm')
        
    def test_allowed_queries(self):
        """Test MCP Agent handles correct query types"""
        allowed_queries = [
            "recalls", "complaints", "safety ratings", "safety data",
            "NHTSA", "recall", "complaint", "safety", "crash"
        ]
        
        for query_type in allowed_queries:
            assert query_type.lower() in self.mcp_agent.description.lower()
            
    @pytest.mark.asyncio
    async def test_make_api_request_success(self):
        """Test successful API request to NHTSA"""
        with patch('aiohttp.ClientSession.get') as mock_get:
            # Mock successful response
            mock_response = AsyncMock()
            mock_response.json.return_value = {
                "Count": 5,
                "Results": [
                    {"Component": "Battery", "Summary": "Battery issue"},
                    {"Component": "Brakes", "Summary": "Brake issue"}
                ]
            }
            mock_response.raise_for_status.return_value = None
            mock_get.return_value.__aenter__.return_value = mock_response
            
            result = await self.mcp_agent._make_api_request("/test")
            
            assert result["Count"] == 5
            assert len(result["Results"]) == 2
            assert result["Results"][0]["Component"] == "Battery"
            
    @pytest.mark.asyncio
    async def test_make_api_request_error(self):
        """Test API request error handling"""
        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response = AsyncMock()
            mock_response.raise_for_status.side_effect = Exception("HTTP 500")
            mock_get.return_value.__aenter__.return_value = mock_response
            
            result = await self.mcp_agent._make_api_request("/test")
            
            assert result is None
            
    @pytest.mark.asyncio
    async def test_make_api_request_json_error(self):
        """Test API request JSON parsing error"""
        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response = AsyncMock()
            mock_response.json.side_effect = Exception("JSON decode error")
            mock_response.raise_for_status.return_value = None
            mock_get.return_value.__aenter__.return_value = mock_response
            
            result = await self.mcp_agent._make_api_request("/test")
            
            assert result is None


class TestNHTSARecallsAPI:
    """Test NHTSA Recalls API functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        self.mcp_agent = MCPAgent()
        
    @pytest.mark.asyncio
    async def test_get_tesla_recalls_success(self):
        """Test getting Tesla recalls successfully"""
        mock_recall_data = {
            "Count": 3,
            "Results": [
                {
                    "Component": "Battery",
                    "Summary": "Battery pack may catch fire",
                    "NHTSACampaignNumber": "23V001",
                    "Manufacturer": "Tesla, Inc.",
                    "Model": "Model Y",
                    "ModelYear": "2022"
                },
                {
                    "Component": "Brakes",
                    "Summary": "Brake booster may fail",
                    "NHTSACampaignNumber": "23V002",
                    "Manufacturer": "Tesla, Inc.",
                    "Model": "Model Y",
                    "ModelYear": "2022"
                }
            ]
        }
        
        with patch.object(self.mcp_agent, '_make_api_request') as mock_request:
            mock_request.return_value = mock_recall_data
            
            result = await self.mcp_agent.get_tesla_recalls("Model Y", "2022")
            
            assert result["Count"] == 3
            assert len(result["Results"]) == 2
            assert result["Results"][0]["Component"] == "Battery"
            assert result["Results"][0]["Manufacturer"] == "Tesla, Inc."
            assert result["Results"][0]["Model"] == "Model Y"
            
    @pytest.mark.asyncio
    async def test_get_tesla_recalls_no_recalls(self):
        """Test getting Tesla recalls when none exist"""
        mock_recall_data = {
            "Count": 0,
            "Results": []
        }
        
        with patch.object(self.mcp_agent, '_make_api_request') as mock_request:
            mock_request.return_value = mock_recall_data
            
            result = await self.mcp_agent.get_tesla_recalls("Model Y", "2022")
            
            assert result["Count"] == 0
            assert len(result["Results"]) == 0
            
    @pytest.mark.asyncio
    async def test_get_tesla_recalls_api_error(self):
        """Test getting Tesla recalls with API error"""
        with patch.object(self.mcp_agent, '_make_api_request') as mock_request:
            mock_request.return_value = None
            
            result = await self.mcp_agent.get_tesla_recalls("Model Y", "2022")
            
            assert result is None
            
    @pytest.mark.asyncio
    async def test_format_nhtsa_recalls(self):
        """Test formatting NHTSA recalls data"""
        recall_data = {
            "Count": 2,
            "Results": [
                {
                    "Component": "Battery",
                    "Summary": "Battery pack may catch fire",
                    "NHTSACampaignNumber": "23V001",
                    "Manufacturer": "Tesla, Inc.",
                    "Model": "Model Y",
                    "ModelYear": "2022"
                }
            ]
        }
        
        formatted = self.mcp_agent._format_nhtsa_recalls(recall_data)
        
        assert "Battery" in formatted
        assert "23V001" in formatted
        assert "Tesla, Inc." in formatted
        assert "Model Y" in formatted


class TestNHTSAComplaintsAPI:
    """Test NHTSA Complaints API functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        self.mcp_agent = MCPAgent()
        
    @pytest.mark.asyncio
    async def test_get_tesla_complaints_success(self):
        """Test getting Tesla complaints successfully"""
        mock_complaints_data = {
            "Count": 15,
            "Results": [
                {
                    "ODINumber": "12345678",
                    "Component": "Battery",
                    "Summary": "Battery draining quickly",
                    "Manufacturer": "Tesla, Inc.",
                    "Model": "Model Y",
                    "ModelYear": "2022"
                },
                {
                    "ODINumber": "12345679",
                    "Component": "Brakes",
                    "Summary": "Brake noise",
                    "Manufacturer": "Tesla, Inc.",
                    "Model": "Model Y",
                    "ModelYear": "2022"
                }
            ]
        }
        
        with patch.object(self.mcp_agent, '_make_api_request') as mock_request:
            mock_request.return_value = mock_complaints_data
            
            result = await self.mcp_agent.get_tesla_complaints("Model Y", "2022")
            
            assert result["Count"] == 15
            assert len(result["Results"]) == 2
            assert result["Results"][0]["Component"] == "Battery"
            assert result["Results"][0]["Manufacturer"] == "Tesla, Inc."
            
    @pytest.mark.asyncio
    async def test_get_tesla_complaints_no_complaints(self):
        """Test getting Tesla complaints when none exist"""
        mock_complaints_data = {
            "Count": 0,
            "Results": []
        }
        
        with patch.object(self.mcp_agent, '_make_api_request') as mock_request:
            mock_request.return_value = mock_complaints_data
            
            result = await self.mcp_agent.get_tesla_complaints("Model Y", "2022")
            
            assert result["Count"] == 0
            assert len(result["Results"]) == 0
            
    @pytest.mark.asyncio
    async def test_get_tesla_complaints_api_error(self):
        """Test getting Tesla complaints with API error"""
        with patch.object(self.mcp_agent, '_make_api_request') as mock_request:
            mock_request.return_value = None
            
            result = await self.mcp_agent.get_tesla_complaints("Model Y", "2022")
            
            assert result is None


class TestNHTSASafetyRatingsAPI:
    """Test NHTSA Safety Ratings API functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        self.mcp_agent = MCPAgent()
        
    @pytest.mark.asyncio
    async def test_get_tesla_safety_ratings_success(self):
        """Test getting Tesla safety ratings successfully"""
        mock_safety_data = {
            "Count": 1,
            "Results": [
                {
                    "VehicleId": "12345",
                    "VehicleDescription": "2022 TESLA MODEL Y",
                    "OverallRating": "5",
                    "OverallFrontCrashRating": "5",
                    "OverallSideCrashRating": "5",
                    "RolloverRating": "5"
                }
            ]
        }
        
        with patch.object(self.mcp_agent, '_make_api_request') as mock_request:
            mock_request.return_value = mock_safety_data
            
            result = await self.mcp_agent.get_tesla_safety_ratings("Model Y", "2022")
            
            assert result["Count"] == 1
            assert len(result["Results"]) == 1
            assert result["Results"][0]["OverallRating"] == "5"
            assert "TESLA MODEL Y" in result["Results"][0]["VehicleDescription"]
            
    @pytest.mark.asyncio
    async def test_get_tesla_safety_ratings_no_data(self):
        """Test getting Tesla safety ratings when no data exists"""
        mock_safety_data = {
            "Count": 0,
            "Results": []
        }
        
        with patch.object(self.mcp_agent, '_make_api_request') as mock_request:
            mock_request.return_value = mock_safety_data
            
            result = await self.mcp_agent.get_tesla_safety_ratings("Model Y", "2022")
            
            assert result["Count"] == 0
            assert len(result["Results"]) == 0
            
    @pytest.mark.asyncio
    async def test_get_tesla_safety_ratings_api_error(self):
        """Test getting Tesla safety ratings with API error"""
        with patch.object(self.mcp_agent, '_make_api_request') as mock_request:
            mock_request.return_value = None
            
            result = await self.mcp_agent.get_tesla_safety_ratings("Model Y", "2022")
            
            assert result is None


class TestMCPAgentQueryProcessing:
    """Test MCP Agent query processing functionality"""
    
    def setup_method(self):
        """Setup for each test"""
        self.mcp_agent = MCPAgent()
        
    @pytest.mark.asyncio
    async def test_process_query_recalls(self):
        """Test processing recall queries"""
        query = "Are there any recalls for Tesla Model Y 2022?"
        
        # Mock recalls data
        with patch.object(self.mcp_agent, 'get_tesla_recalls') as mock_recalls:
            mock_recalls.return_value = {
                "Count": 2,
                "Results": [
                    {
                        "Component": "Battery",
                        "Summary": "Battery recall",
                        "NHTSACampaignNumber": "23V001"
                    }
                ]
            }
            
            # Mock LLM response
            with patch.object(self.mcp_agent.llm, 'ainvoke') as mock_llm:
                mock_response = Mock()
                mock_response.content = "Yes, there are 2 recalls for Tesla Model Y 2022, including a battery recall."
                mock_llm.return_value = mock_response
                
                result = await self.mcp_agent.process_query(query)
                
                assert "recall" in result['answer'].lower()
                assert result['sources'][0]['type'] == 'external_api'
                assert result['sources'][0]['source'] == 'NHTSA'
                assert result['sources'][0]['data_type'] == 'recall'
                assert result['metadata']['agent'] == 'MCP Agent'
                
    @pytest.mark.asyncio
    async def test_process_query_complaints(self):
        """Test processing complaint queries"""
        query = "Any complaints about Tesla Model Y 2022?"
        
        # Mock complaints data
        with patch.object(self.mcp_agent, 'get_tesla_complaints') as mock_complaints:
            mock_complaints.return_value = {
                "Count": 5,
                "Results": [
                    {
                        "Component": "Battery",
                        "Summary": "Battery complaint",
                        "ODINumber": "12345678"
                    }
                ]
            }
            
            # Mock LLM response
            with patch.object(self.mcp_agent.llm, 'ainvoke') as mock_llm:
                mock_response = Mock()
                mock_response.content = "Yes, there are 5 complaints about Tesla Model Y 2022."
                mock_llm.return_value = mock_response
                
                result = await self.mcp_agent.process_query(query)
                
                assert "complaint" in result['answer'].lower()
                assert result['sources'][0]['data_type'] == 'complaint'
                
    @pytest.mark.asyncio
    async def test_process_query_safety_ratings(self):
        """Test processing safety rating queries"""
        query = "What is the safety rating for Tesla Model Y 2022?"
        
        # Mock safety ratings data
        with patch.object(self.mcp_agent, 'get_tesla_safety_ratings') as mock_safety:
            mock_safety.return_value = {
                "Count": 1,
                "Results": [
                    {
                        "OverallRating": "5",
                        "VehicleDescription": "2022 TESLA MODEL Y"
                    }
                ]
            }
            
            # Mock LLM response
            with patch.object(self.mcp_agent.llm, 'ainvoke') as mock_llm:
                mock_response = Mock()
                mock_response.content = "Tesla Model Y 2022 has a 5-star overall safety rating."
                mock_llm.return_value = mock_response
                
                result = await self.mcp_agent.process_query(query)
                
                assert "safety" in result['answer'].lower()
                assert result['sources'][0]['data_type'] == 'safety_rating'
                
    @pytest.mark.asyncio
    async def test_process_query_no_data(self):
        """Test processing queries when no data is available"""
        query = "Are there any recalls for Tesla Model Y 2022?"
        
        # Mock no data response
        with patch.object(self.mcp_agent, 'get_tesla_recalls') as mock_recalls:
            mock_recalls.return_value = {
                "Count": 0,
                "Results": []
            }
            
            # Mock LLM response
            with patch.object(self.mcp_agent.llm, 'ainvoke') as mock_llm:
                mock_response = Mock()
                mock_response.content = "No recalls found for Tesla Model Y 2022."
                mock_llm.return_value = mock_response
                
                result = await self.mcp_agent.process_query(query)
                
                assert "no" in result['answer'].lower() or "0" in result['answer']
                assert result['sources'][0]['count'] == 0
                
    @pytest.mark.asyncio
    async def test_process_query_api_error(self):
        """Test processing queries when API fails"""
        query = "Are there any recalls for Tesla Model Y 2022?"
        
        # Mock API error
        with patch.object(self.mcp_agent, 'get_tesla_recalls') as mock_recalls:
            mock_recalls.return_value = None
            
            # Mock LLM response
            with patch.object(self.mcp_agent.llm, 'ainvoke') as mock_llm:
                mock_response = Mock()
                mock_response.content = "Sorry, I couldn't retrieve recall information at this time."
                mock_llm.return_value = mock_response
                
                result = await self.mcp_agent.process_query(query)
                
                assert "sorry" in result['answer'].lower() or "couldn't" in result['answer'].lower()
                
    @pytest.mark.asyncio
    async def test_process_query_llm_error(self):
        """Test processing queries when LLM fails"""
        query = "Are there any recalls for Tesla Model Y 2022?"
        
        # Mock recalls data
        with patch.object(self.mcp_agent, 'get_tesla_recalls') as mock_recalls:
            mock_recalls.return_value = {
                "Count": 1,
                "Results": [{"Component": "Battery", "Summary": "Battery recall"}]
            }
            
            # Mock LLM error
            with patch.object(self.mcp_agent.llm, 'ainvoke') as mock_llm:
                mock_llm.side_effect = Exception("LLM Error")
                
                result = await self.mcp_agent.process_query(query)
                
                assert "error" in result['answer'].lower()
                assert result['metadata']['error'] == "LLM Error"


class TestMCPAgentIntegration:
    """Integration tests for MCP Agent"""
    
    @pytest.mark.asyncio
    async def test_full_recalls_workflow(self):
        """Test complete recalls workflow"""
        mcp_agent = MCPAgent()
        
        query = "Are there any recalls for Tesla Model Y 2022?"
        
        # Mock the entire workflow
        with patch.object(mcp_agent, '_make_api_request') as mock_request:
            mock_request.return_value = {
                "Count": 1,
                "Results": [
                    {
                        "Component": "Battery",
                        "Summary": "Battery pack may catch fire",
                        "NHTSACampaignNumber": "23V001",
                        "Manufacturer": "Tesla, Inc.",
                        "Model": "Model Y",
                        "ModelYear": "2022"
                    }
                ]
            }
            
            with patch.object(mcp_agent.llm, 'ainvoke') as mock_llm:
                mock_response = Mock()
                mock_response.content = "Yes, there is 1 recall for Tesla Model Y 2022: Battery pack may catch fire (Campaign #23V001)."
                mock_llm.return_value = mock_response
                
                result = await mcp_agent.process_query(query)
                
                assert result['answer'] is not None
                assert "recall" in result['answer'].lower()
                assert "23V001" in result['answer']
                assert result['sources'][0]['count'] == 1
                assert result['sources'][0]['source'] == 'NHTSA'
                
    @pytest.mark.asyncio
    async def test_full_complaints_workflow(self):
        """Test complete complaints workflow"""
        mcp_agent = MCPAgent()
        
        query = "Any complaints about Tesla Model Y 2022?"
        
        # Mock the entire workflow
        with patch.object(mcp_agent, '_make_api_request') as mock_request:
            mock_request.return_value = {
                "Count": 3,
                "Results": [
                    {
                        "Component": "Battery",
                        "Summary": "Battery draining quickly",
                        "ODINumber": "12345678"
                    },
                    {
                        "Component": "Brakes",
                        "Summary": "Brake noise",
                        "ODINumber": "12345679"
                    }
                ]
            }
            
            with patch.object(mcp_agent.llm, 'ainvoke') as mock_llm:
                mock_response = Mock()
                mock_response.content = "Yes, there are 3 complaints about Tesla Model Y 2022, including battery and brake issues."
                mock_llm.return_value = mock_response
                
                result = await mcp_agent.process_query(query)
                
                assert result['answer'] is not None
                assert "complaint" in result['answer'].lower()
                assert result['sources'][0]['count'] == 3
                assert result['sources'][0]['data_type'] == 'complaint'


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
