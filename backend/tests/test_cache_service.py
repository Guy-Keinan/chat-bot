"""
Unit tests for SQL Cache Service.
"""
import pytest
import time
from unittest.mock import patch

from app.services.cache_service import SQLCacheService


class TestSQLCacheService:
    """Test cases for SQL Cache Service."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.cache = SQLCacheService(default_ttl=1)  # 1 second TTL for testing
    
    def teardown_method(self):
        """Clean up after tests."""
        self.cache.clear()
    
    def test_cache_set_and_get(self):
        """Test basic cache set and get operations."""
        query = "What is the tire pressure?"
        data = {"success": True, "results": [{"pressure": "42 PSI"}]}
        
        # Set cache
        self.cache.set(query, data)
        
        # Get from cache
        result = self.cache.get(query)
        
        assert result is not None
        assert result["success"] is True
        assert result["results"][0]["pressure"] == "42 PSI"
    
    def test_cache_miss(self):
        """Test cache miss for non-existent query."""
        query = "What is the tire pressure?"
        
        result = self.cache.get(query)
        
        assert result is None
    
    def test_cache_expiration(self):
        """Test cache expiration with TTL."""
        query = "What is the tire pressure?"
        data = {"success": True, "results": []}
        
        # Set with 1 second TTL
        self.cache.set(query, data, ttl=1)
        
        # Should be available immediately
        result = self.cache.get(query)
        assert result is not None
        
        # Wait for expiration
        time.sleep(1.1)
        
        # Should be expired
        result = self.cache.get(query)
        assert result is None
    
    def test_cache_key_generation(self):
        """Test that cache keys are generated consistently."""
        query1 = "What is the tire pressure?"
        query2 = "what is the tire pressure?"  # Different case
        query3 = "  What is the tire pressure?  "  # Different whitespace
        
        data = {"success": True}
        
        # All should generate the same key
        self.cache.set(query1, data)
        
        # All variations should hit the same cache entry
        assert self.cache.get(query2) is not None
        assert self.cache.get(query3) is not None
    
    def test_cache_stats(self):
        """Test cache statistics tracking."""
        query = "What is the tire pressure?"
        data = {"success": True}
        
        # Initial stats
        stats = self.cache.get_stats()
        assert stats["hits"] == 0
        assert stats["misses"] == 0
        assert stats["sets"] == 0
        
        # Cache miss
        self.cache.get(query)
        stats = self.cache.get_stats()
        assert stats["misses"] == 1
        
        # Cache set
        self.cache.set(query, data)
        stats = self.cache.get_stats()
        assert stats["sets"] == 1
        
        # Cache hit
        self.cache.get(query)
        stats = self.cache.get_stats()
        assert stats["hits"] == 1
        assert stats["hit_rate"] == "50.0%"
    
    def test_cache_clear(self):
        """Test cache clear functionality."""
        query = "What is the tire pressure?"
        data = {"success": True}
        
        # Set cache
        self.cache.set(query, data)
        assert self.cache.get(query) is not None
        
        # Clear cache
        self.cache.clear()
        assert self.cache.get(query) is None
        
        # Stats should reset
        stats = self.cache.get_stats()
        assert stats["entries"] == 0
    
    def test_cleanup_expired(self):
        """Test cleanup of expired entries."""
        query1 = "Query 1"
        query2 = "Query 2"
        data = {"success": True}
        
        # Set with different TTLs
        self.cache.set(query1, data, ttl=0.1)  # Expires quickly
        self.cache.set(query2, data, ttl=10)   # Expires later
        
        # Both should be available
        assert self.cache.get(query1) is not None
        assert self.cache.get(query2) is not None
        
        # Wait for first to expire
        time.sleep(0.2)
        
        # Cleanup should remove expired entries
        removed = self.cache.cleanup_expired()
        assert removed == 1
        
        # First should be gone, second should remain
        assert self.cache.get(query1) is None
        assert self.cache.get(query2) is not None
