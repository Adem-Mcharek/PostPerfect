"""
Cache service for optimizing frequently accessed data.
Provides caching for vector search results and other expensive operations.
"""

import json
import hashlib
import time
from typing import Any, Dict, List, Optional, Union
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class CacheService:
    """In-memory cache service with TTL support for vector search results."""
    
    def __init__(self, default_ttl: int = 3600, max_size: int = 1000):
        """
        Initialize cache service.
        
        Args:
            default_ttl: Default time-to-live in seconds (1 hour)
            max_size: Maximum number of cached items
        """
        self.cache: Dict[str, Dict] = {}
        self.default_ttl = default_ttl
        self.max_size = max_size
        self.access_times: Dict[str, float] = {}
        
    def _generate_key(self, query: str, params: Dict = None) -> str:
        """Generate cache key from query and parameters."""
        key_data = {"query": query}
        if params:
            key_data.update(params)
        
        key_string = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _is_expired(self, cache_entry: Dict) -> bool:
        """Check if cache entry has expired."""
        return time.time() > cache_entry['expires_at']
    
    def _evict_expired(self):
        """Remove expired entries from cache."""
        current_time = time.time()
        expired_keys = [
            key for key, entry in self.cache.items()
            if current_time > entry['expires_at']
        ]
        
        for key in expired_keys:
            del self.cache[key]
            if key in self.access_times:
                del self.access_times[key]
    
    def _evict_lru(self):
        """Evict least recently used items if cache is full."""
        if len(self.cache) >= self.max_size:
            # Sort by access time and remove oldest
            sorted_keys = sorted(
                self.access_times.items(),
                key=lambda x: x[1]
            )
            
            # Remove oldest 10% of entries
            num_to_remove = max(1, len(sorted_keys) // 10)
            for key, _ in sorted_keys[:num_to_remove]:
                if key in self.cache:
                    del self.cache[key]
                del self.access_times[key]
    
    def get(self, query: str, params: Dict = None) -> Optional[Any]:
        """
        Get cached result for query.
        
        Args:
            query: Search query
            params: Additional parameters used in search
            
        Returns:
            Cached result or None if not found/expired
        """
        key = self._generate_key(query, params)
        
        if key not in self.cache:
            return None
            
        entry = self.cache[key]
        
        if self._is_expired(entry):
            del self.cache[key]
            if key in self.access_times:
                del self.access_times[key]
            return None
        
        # Update access time
        self.access_times[key] = time.time()
        
        logger.debug(f"Cache hit for query: {query[:50]}...")
        return entry['data']
    
    def set(self, query: str, data: Any, ttl: int = None, params: Dict = None):
        """
        Cache result for query.
        
        Args:
            query: Search query
            data: Data to cache
            ttl: Time-to-live in seconds (uses default if None)
            params: Additional parameters used in search
        """
        key = self._generate_key(query, params)
        
        # Clean up expired entries
        self._evict_expired()
        
        # Evict LRU if needed
        self._evict_lru()
        
        ttl = ttl or self.default_ttl
        expires_at = time.time() + ttl
        
        self.cache[key] = {
            'data': data,
            'expires_at': expires_at,
            'created_at': time.time()
        }
        
        self.access_times[key] = time.time()
        
        logger.debug(f"Cached result for query: {query[:50]}... (TTL: {ttl}s)")
    
    def invalidate(self, query: str, params: Dict = None):
        """
        Invalidate cached result for specific query.
        
        Args:
            query: Search query to invalidate
            params: Additional parameters used in search
        """
        key = self._generate_key(query, params)
        
        if key in self.cache:
            del self.cache[key]
            if key in self.access_times:
                del self.access_times[key]
            logger.debug(f"Invalidated cache for query: {query[:50]}...")
    
    def clear(self):
        """Clear all cached data."""
        self.cache.clear()
        self.access_times.clear()
        logger.info("Cache cleared")
    
    def get_stats(self) -> Dict:
        """Get cache statistics."""
        current_time = time.time()
        expired_count = sum(
            1 for entry in self.cache.values()
            if current_time > entry['expires_at']
        )
        
        return {
            'total_entries': len(self.cache),
            'expired_entries': expired_count,
            'active_entries': len(self.cache) - expired_count,
            'max_size': self.max_size,
            'hit_rate': getattr(self, '_hit_count', 0) / max(getattr(self, '_total_requests', 1), 1)
        }


class VectorSearchCache(CacheService):
    """Specialized cache for vector search results."""
    
    def __init__(self, default_ttl: int = 1800, max_size: int = 500):  # 30 minutes TTL
        super().__init__(default_ttl, max_size)
        self._hit_count = 0
        self._total_requests = 0
    
    def get_search_results(self, query: str, k: int = 5, threshold: float = 0.0) -> Optional[List[Dict]]:
        """
        Get cached vector search results.
        
        Args:
            query: Search query
            k: Number of results
            threshold: Similarity threshold
            
        Returns:
            Cached search results or None
        """
        self._total_requests += 1
        
        params = {'k': k, 'threshold': threshold}
        result = self.get(query, params)
        
        if result is not None:
            self._hit_count += 1
            
        return result
    
    def cache_search_results(self, query: str, results: List[Dict], k: int = 5, 
                           threshold: float = 0.0, ttl: int = None):
        """
        Cache vector search results.
        
        Args:
            query: Search query
            results: Search results to cache
            k: Number of results
            threshold: Similarity threshold
            ttl: Time-to-live in seconds
        """
        params = {'k': k, 'threshold': threshold}
        self.set(query, results, ttl, params)
    
    def invalidate_by_content_update(self):
        """Invalidate cache when vector database content is updated."""
        # When new content is added, we should invalidate all cached searches
        # as they might now return different results
        self.clear()
        logger.info("Vector search cache invalidated due to content update")


# Global cache instances
vector_search_cache = VectorSearchCache()
general_cache = CacheService()