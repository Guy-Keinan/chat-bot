"""
Simple in-memory cache service for SQL query results.
"""
import logging
import time
from typing import Dict, Any, Optional
import hashlib

logger = logging.getLogger(__name__)


class SQLCacheService:
    """
    Simple in-memory cache for SQL query results.
    
    Features:
    - Exact query matching
    - TTL (Time To Live) support
    - Cache statistics
    - Memory-efficient storage
    """
    
    def __init__(self, default_ttl: int = 3600):  # 1 hour default
        """
        Initialize cache service.
        
        Args:
            default_ttl: Default time-to-live in seconds
        """
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.default_ttl = default_ttl
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'evictions': 0
        }
        logger.info(f"SQL Cache Service initialized (TTL: {default_ttl}s)")
    
    def _generate_key(self, query: str) -> str:
        """
        Generate cache key from query.
        
        Args:
            query: SQL query string
            
        Returns:
            MD5 hash of normalized query
        """
        # Normalize query (lowercase, strip whitespace)
        normalized = query.lower().strip()
        return hashlib.md5(normalized.encode()).hexdigest()
    
    def get(self, query: str) -> Optional[Dict[str, Any]]:
        """
        Get cached result for query.
        
        Args:
            query: SQL query string
            
        Returns:
            Cached result or None if not found/expired
        """
        key = self._generate_key(query)
        
        if key not in self.cache:
            self.stats['misses'] += 1
            logger.debug(f"Cache MISS for query: {query[:50]}...")
            return None
        
        entry = self.cache[key]
        
        # Check if expired
        if time.time() > entry['expires_at']:
            del self.cache[key]
            self.stats['evictions'] += 1
            self.stats['misses'] += 1
            logger.debug(f"Cache EXPIRED for query: {query[:50]}...")
            return None
        
        # Cache hit!
        self.stats['hits'] += 1
        logger.info(f"Cache HIT for query: {query[:50]}... (saved {entry.get('query_time', 0):.2f}s)")
        return entry['data']
    
    def set(self, query: str, data: Dict[str, Any], ttl: Optional[int] = None) -> None:
        """
        Cache query result.
        
        Args:
            query: SQL query string
            data: Result data to cache
            ttl: Time-to-live in seconds (uses default if None)
        """
        key = self._generate_key(query)
        ttl = ttl or self.default_ttl
        
        self.cache[key] = {
            'data': data,
            'expires_at': time.time() + ttl,
            'created_at': time.time(),
            'query': query[:100],  # Store first 100 chars for debugging
            'query_time': data.get('query_time', 0)  # Store original query time
        }
        
        self.stats['sets'] += 1
        logger.debug(f"Cache SET for query: {query[:50]}... (TTL: {ttl}s)")
    
    def clear(self) -> None:
        """Clear all cached entries."""
        count = len(self.cache)
        self.cache.clear()
        logger.info(f"Cache cleared ({count} entries removed)")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = (self.stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'entries': len(self.cache),
            'hits': self.stats['hits'],
            'misses': self.stats['misses'],
            'sets': self.stats['sets'],
            'evictions': self.stats['evictions'],
            'hit_rate': f"{hit_rate:.1f}%",
            'total_requests': total_requests
        }
    
    def cleanup_expired(self) -> int:
        """
        Remove expired entries from cache.
        
        Returns:
            Number of entries removed
        """
        current_time = time.time()
        expired_keys = [
            key for key, entry in self.cache.items()
            if current_time > entry['expires_at']
        ]
        
        for key in expired_keys:
            del self.cache[key]
            self.stats['evictions'] += 1
        
        if expired_keys:
            logger.info(f"Cleaned up {len(expired_keys)} expired cache entries")
        
        return len(expired_keys)


# Global cache instance
_sql_cache = None

def get_sql_cache() -> SQLCacheService:
    """Get global SQL cache instance."""
    global _sql_cache
    if _sql_cache is None:
        _sql_cache = SQLCacheService()
    return _sql_cache
