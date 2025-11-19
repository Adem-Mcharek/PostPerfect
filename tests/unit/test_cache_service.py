"""
Unit tests for cache service functionality.
Tests caching, TTL, LRU eviction, and vector search caching.
"""

import pytest
import time
from unittest.mock import Mock, patch
from datetime import datetime, timedelta

from services.cache_service import CacheService, VectorSearchCache, vector_search_cache, general_cache


class TestCacheService:
    """Test cases for CacheService class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.cache = CacheService(default_ttl=60, max_size=10)
    
    def test_cache_initialization(self):
        """Test cache service initialization."""
        assert self.cache.default_ttl == 60
        assert self.cache.max_size == 10
        assert len(self.cache.cache) == 0
        assert len(self.cache.access_times) == 0
    
    def test_generate_key(self):
        """Test cache key generation."""
        key1 = self.cache._generate_key("test query")
        key2 = self.cache._generate_key("test query")
        key3 = self.cache._generate_key("different query")
        
        assert key1 == key2  # Same query should generate same key
        assert key1 != key3  # Different queries should generate different keys
    
    def test_generate_key_with_params(self):
        """Test cache key generation with parameters."""
        key1 = self.cache._generate_key("test", {"k": 5})
        key2 = self.cache._generate_key("test", {"k": 5})
        key3 = self.cache._generate_key("test", {"k": 10})
        
        assert key1 == key2
        assert key1 != key3
    
    def test_set_and_get(self):
        """Test basic cache set and get operations."""
        test_data = {"result": "test data"}
        
        # Set data
        self.cache.set("test query", test_data)
        
        # Get data
        retrieved = self.cache.get("test query")
        assert retrieved == test_data
    
    def test_get_nonexistent(self):
        """Test getting non-existent cache entry."""
        result = self.cache.get("nonexistent")
        assert result is None
    
    def test_ttl_expiration(self):
        """Test TTL expiration."""
        test_data = {"result": "test data"}
        
        # Set with short TTL
        self.cache.set("test query", test_data, ttl=1)
        
        # Should be available immediately
        assert self.cache.get("test query") == test_data
        
        # Wait for expiration
        time.sleep(1.1)
        
        # Should be expired
        assert self.cache.get("test query") is None
    
    def test_custom_ttl(self):
        """Test custom TTL setting."""
        test_data = {"result": "test data"}
        
        # Set with custom TTL
        self.cache.set("test query", test_data, ttl=120)
        
        # Check cache entry
        key = self.cache._generate_key("test query")
        entry = self.cache.cache[key]
        
        # TTL should be approximately 120 seconds from now
        expected_expiry = time.time() + 120
        assert abs(entry['expires_at'] - expected_expiry) < 1
    
    def test_lru_eviction(self):
        """Test LRU eviction when cache is full."""
        # Fill cache to capacity
        for i in range(self.cache.max_size):
            self.cache.set(f"query_{i}", f"data_{i}")
        
        assert len(self.cache.cache) == self.cache.max_size
        
        # Access first item to make it recently used
        self.cache.get("query_0")
        
        # Add one more item to trigger eviction
        self.cache.set("new_query", "new_data")
        
        # First item should still be there (recently accessed)
        assert self.cache.get("query_0") is not None
        
        # Some other item should have been evicted
        assert len(self.cache.cache) <= self.cache.max_size
    
    def test_invalidate(self):
        """Test cache invalidation."""
        test_data = {"result": "test data"}
        
        # Set data
        self.cache.set("test query", test_data)
        assert self.cache.get("test query") == test_data
        
        # Invalidate
        self.cache.invalidate("test query")
        assert self.cache.get("test query") is None
    
    def test_clear(self):
        """Test cache clearing."""
        # Add some data
        self.cache.set("query1", "data1")
        self.cache.set("query2", "data2")
        
        assert len(self.cache.cache) == 2
        
        # Clear cache
        self.cache.clear()
        
        assert len(self.cache.cache) == 0
        assert len(self.cache.access_times) == 0
    
    def test_get_stats(self):
        """Test cache statistics."""
        # Add some data
        self.cache.set("query1", "data1", ttl=60)
        self.cache.set("query2", "data2", ttl=1)  # Will expire soon
        
        # Wait for one to expire
        time.sleep(1.1)
        
        stats = self.cache.get_stats()
        
        assert stats['total_entries'] == 2
        assert stats['expired_entries'] == 1
        assert stats['active_entries'] == 1
        assert stats['max_size'] == self.cache.max_size
    
    def test_evict_expired(self):
        """Test expired entry eviction."""
        # Add data with short TTL
        self.cache.set("query1", "data1", ttl=1)
        self.cache.set("query2", "data2", ttl=60)
        
        # Wait for expiration
        time.sleep(1.1)
        
        # Trigger cleanup
        self.cache._evict_expired()
        
        # Only non-expired entry should remain
        assert len(self.cache.cache) == 1
        assert self.cache.get("query2") == "data2"
        assert self.cache.get("query1") is None


class TestVectorSearchCache:
    """Test cases for VectorSearchCache class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.cache = VectorSearchCache(default_ttl=60, max_size=10)
    
    def test_vector_cache_initialization(self):
        """Test vector search cache initialization."""
        assert self.cache.default_ttl == 60
        assert self.cache.max_size == 10
        assert self.cache._hit_count == 0
        assert self.cache._total_requests == 0
    
    def test_cache_search_results(self):
        """Test caching search results."""
        results = [
            {"id": "1", "content": "test content 1", "distance": 0.1},
            {"id": "2", "content": "test content 2", "distance": 0.2}
        ]
        
        # Cache results
        self.cache.cache_search_results("test query", results, k=5, threshold=0.0)
        
        # Retrieve results
        cached_results = self.cache.get_search_results("test query", k=5, threshold=0.0)
        
        assert cached_results == results
        assert self.cache._hit_count == 1
        assert self.cache._total_requests == 1
    
    def test_cache_miss(self):
        """Test cache miss scenario."""
        result = self.cache.get_search_results("nonexistent query")
        
        assert result is None
        assert self.cache._hit_count == 0
        assert self.cache._total_requests == 1
    
    def test_different_parameters(self):
        """Test caching with different parameters."""
        results1 = [{"id": "1", "content": "content 1"}]
        results2 = [{"id": "1", "content": "content 1"}, {"id": "2", "content": "content 2"}]
        
        # Cache with different k values
        self.cache.cache_search_results("test query", results1, k=1)
        self.cache.cache_search_results("test query", results2, k=2)
        
        # Should get different results based on parameters
        cached1 = self.cache.get_search_results("test query", k=1)
        cached2 = self.cache.get_search_results("test query", k=2)
        
        assert cached1 == results1
        assert cached2 == results2
    
    def test_invalidate_by_content_update(self):
        """Test cache invalidation when content is updated."""
        results = [{"id": "1", "content": "test content"}]
        
        # Cache results
        self.cache.cache_search_results("test query", results)
        assert self.cache.get_search_results("test query") == results
        
        # Invalidate due to content update
        self.cache.invalidate_by_content_update()
        
        # Cache should be empty
        assert self.cache.get_search_results("test query") is None
        assert len(self.cache.cache) == 0
    
    def test_hit_rate_calculation(self):
        """Test hit rate calculation."""
        results = [{"id": "1", "content": "test content"}]
        
        # Cache some results
        self.cache.cache_search_results("query1", results)
        self.cache.cache_search_results("query2", results)
        
        # Make some requests
        self.cache.get_search_results("query1")  # Hit
        self.cache.get_search_results("query1")  # Hit
        self.cache.get_search_results("query3")  # Miss
        
        stats = self.cache.get_stats()
        expected_hit_rate = 2 / 3  # 2 hits out of 3 requests
        
        assert abs(stats['hit_rate'] - expected_hit_rate) < 0.01


class TestGlobalCacheInstances:
    """Test global cache instances."""
    
    def test_global_instances_exist(self):
        """Test that global cache instances are available."""
        assert vector_search_cache is not None
        assert general_cache is not None
        assert isinstance(vector_search_cache, VectorSearchCache)
        assert isinstance(general_cache, CacheService)
    
    def test_global_instances_independent(self):
        """Test that global instances are independent."""
        # Clear both caches
        vector_search_cache.clear()
        general_cache.clear()
        
        # Add data to each
        vector_search_cache.cache_search_results("test", [{"id": "1"}])
        general_cache.set("test", "data")
        
        # Should be independent
        assert len(vector_search_cache.cache) == 1
        assert len(general_cache.cache) == 1
        
        # Clear one
        vector_search_cache.clear()
        
        # Other should be unaffected
        assert len(vector_search_cache.cache) == 0
        assert len(general_cache.cache) == 1


class TestCacheIntegration:
    """Integration tests for cache functionality."""
    
    def test_cache_with_real_data(self):
        """Test cache with realistic data."""
        cache = VectorSearchCache()
        
        # Simulate vector search results
        search_results = [
            {
                "id": "doc_1",
                "content": "This is a sample LinkedIn post about AI and technology trends.",
                "metadata": {"source": "uploaded_file", "type": "recommendation"},
                "distance": 0.15
            },
            {
                "id": "doc_2", 
                "content": "Another post about professional development and career growth.",
                "metadata": {"source": "scraped_post", "type": "itu_post"},
                "distance": 0.23
            }
        ]
        
        query = "AI technology trends in professional development"
        
        # Cache the results
        cache.cache_search_results(query, search_results, k=5, threshold=0.0)
        
        # Retrieve and verify
        cached_results = cache.get_search_results(query, k=5, threshold=0.0)
        
        assert cached_results == search_results
        assert len(cached_results) == 2
        assert cached_results[0]["content"] == search_results[0]["content"]
    
    def test_cache_performance_benefit(self):
        """Test that cache provides performance benefit."""
        cache = CacheService(default_ttl=60)
        
        # Simulate expensive operation
        def expensive_operation(query):
            time.sleep(0.1)  # Simulate 100ms operation
            return f"Result for {query}"
        
        query = "test query"
        
        # First call - no cache
        start_time = time.time()
        result1 = expensive_operation(query)
        cache.set(query, result1)
        first_call_time = time.time() - start_time
        
        # Second call - from cache
        start_time = time.time()
        result2 = cache.get(query)
        second_call_time = time.time() - start_time
        
        assert result1 == result2
        assert second_call_time < first_call_time  # Cache should be faster
        assert second_call_time < 0.01  # Cache should be very fast
    
    def teardown_method(self):
        """Clean up after each test."""
        vector_search_cache.clear()
        general_cache.clear()


if __name__ == '__main__':
    pytest.main([__file__])