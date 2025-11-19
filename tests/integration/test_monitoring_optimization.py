"""
Integration tests for monitoring and optimization features.
Tests the complete monitoring and caching workflow.
"""

import pytest
import time
import tempfile
import os
from unittest.mock import Mock, patch

from services.cache_service import VectorSearchCache, CacheService
from services.monitoring_service import PerformanceMonitor, AzureAPIMonitor
from services.health_service import HealthService
from services.vector_db import VectorDBService
from integrations.azure_client import AzureAIClient
from config import Config


class TestCacheIntegration:
    """Integration tests for cache functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.vector_cache = VectorSearchCache(default_ttl=60, max_size=100)
        self.general_cache = CacheService(default_ttl=60, max_size=100)
    
    def test_vector_search_cache_integration(self):
        """Test vector search cache with realistic workflow."""
        # Simulate vector search results
        search_results_1 = [
            {
                "id": "doc_1",
                "content": "LinkedIn post about AI trends in 2024",
                "metadata": {"source": "uploaded_file", "type": "recommendation"},
                "distance": 0.12
            },
            {
                "id": "doc_2",
                "content": "Professional development strategies for tech leaders",
                "metadata": {"source": "scraped_post", "type": "itu_post"},
                "distance": 0.18
            }
        ]
        
        search_results_2 = [
            {
                "id": "doc_3",
                "content": "Innovation in enterprise software solutions",
                "metadata": {"source": "uploaded_file", "type": "speech"},
                "distance": 0.15
            }
        ]
        
        query_1 = "AI trends and technology innovation"
        query_2 = "enterprise software development"
        
        # First search - cache miss
        cached_1 = self.vector_cache.get_search_results(query_1, k=5)
        assert cached_1 is None
        
        # Cache the results
        self.vector_cache.cache_search_results(query_1, search_results_1, k=5)
        self.vector_cache.cache_search_results(query_2, search_results_2, k=3)
        
        # Second search - cache hit
        cached_1 = self.vector_cache.get_search_results(query_1, k=5)
        assert cached_1 == search_results_1
        
        cached_2 = self.vector_cache.get_search_results(query_2, k=3)
        assert cached_2 == search_results_2
        
        # Verify cache statistics
        stats = self.vector_cache.get_stats()
        assert stats['total_entries'] == 2
        assert stats['active_entries'] == 2
        
        # Test cache invalidation on content update
        self.vector_cache.invalidate_by_content_update()
        
        # Cache should be empty after invalidation
        assert self.vector_cache.get_search_results(query_1, k=5) is None
        assert len(self.vector_cache.cache) == 0
    
    def test_cache_performance_optimization(self):
        """Test that cache provides performance optimization."""
        def simulate_expensive_search(query, k=5):
            """Simulate expensive vector search operation."""
            time.sleep(0.05)  # 50ms simulated search time
            return [{"id": f"result_{i}", "content": f"Content for {query}"} for i in range(k)]
        
        query = "test performance query"
        
        # First call - no cache (expensive)
        start_time = time.time()
        results = simulate_expensive_search(query)
        self.vector_cache.cache_search_results(query, results)
        first_call_time = time.time() - start_time
        
        # Second call - from cache (fast)
        start_time = time.time()
        cached_results = self.vector_cache.get_search_results(query)
        second_call_time = time.time() - start_time
        
        assert cached_results == results
        assert second_call_time < first_call_time * 0.1  # Cache should be much faster
        assert second_call_time < 0.01  # Cache should be very fast
    
    def test_cache_with_different_parameters(self):
        """Test cache behavior with different search parameters."""
        base_results_1 = [{"id": "1", "content": "test result 1"}]
        base_results_2 = [{"id": "1", "content": "test result 1"}, {"id": "2", "content": "test result 2"}]
        query = "test query"
        
        # Cache results with different parameters
        self.vector_cache.cache_search_results(query, base_results_1, k=1, threshold=0.0)
        self.vector_cache.cache_search_results(query, base_results_2, k=5, threshold=0.1)
        
        # Should get different cached results based on parameters
        results_k1 = self.vector_cache.get_search_results(query, k=1, threshold=0.0)
        results_k5 = self.vector_cache.get_search_results(query, k=5, threshold=0.1)
        
        assert len(results_k1) == 1
        assert len(results_k5) == 2  # Different from results_k1
        assert results_k1 != results_k5  # Different cache entries
    
    def teardown_method(self):
        """Clean up after tests."""
        self.vector_cache.clear()
        self.general_cache.clear()


class TestMonitoringIntegration:
    """Integration tests for monitoring functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.performance_monitor = PerformanceMonitor(max_metrics=1000, retention_hours=1)
        self.azure_monitor = AzureAPIMonitor(self.performance_monitor)
    
    def test_end_to_end_performance_monitoring(self):
        """Test complete performance monitoring workflow."""
        # Simulate various application operations
        operations = [
            ("vector_search", 0.5, True, None),
            ("vector_search", 1.2, True, None),
            ("vector_search", 0.8, True, None),
            ("post_generation", 2.5, True, None),
            ("post_generation", 3.2, False, "AI model timeout"),
            ("file_processing", 1.8, True, None),
            ("embedding_generation", 2.1, True, None),
            ("embedding_generation", 4.5, True, None),  # Slow operation
        ]
        
        # Record all operations
        for operation, duration, success, error in operations:
            self.performance_monitor.record_metric(
                operation=operation,
                duration=duration,
                success=success,
                error_message=error
            )
        
        # Simulate Azure API calls
        api_calls = [
            ("https://api.openai.azure.com/chat", 1.5, True, 200, None),
            ("https://api.openai.azure.com/chat", 2.2, True, 200, None),
            ("https://api.openai.azure.com/chat", 3.1, False, 429, "Rate limit exceeded"),
            ("https://api.openai.azure.com/chat", 1.8, True, 200, None),
        ]
        
        for endpoint, duration, success, status_code, error in api_calls:
            self.azure_monitor.record_api_call(
                endpoint=endpoint,
                duration=duration,
                success=success,
                status_code=status_code,
                error_message=error
            )
        
        # Analyze performance summary
        summary = self.performance_monitor.get_performance_summary()
        
        # Account for any existing metrics from previous tests
        assert summary['total_metrics'] >= len(operations)
        assert len(summary['operations']) == 4  # 4 unique operations
        
        # Check vector search statistics
        vector_stats = summary['operations']['vector_search']
        assert vector_stats['total_calls'] == 3
        assert vector_stats['success_rate'] == 1.0
        assert abs(vector_stats['avg_duration'] - 0.83) < 0.1  # (0.5+1.2+0.8)/3
        
        # Check post generation statistics
        post_stats = summary['operations']['post_generation']
        assert post_stats['total_calls'] == 2
        assert post_stats['success_rate'] == 0.5  # 1 success, 1 failure
        
        # Check for slow operations
        slow_ops = summary['slow_operations']
        assert len(slow_ops) > 0  # Should detect the 4.5s embedding operation
        
        # Analyze Azure API statistics
        api_stats = self.azure_monitor.get_api_stats()
        assert api_stats['total_api_calls'] == 4
        assert api_stats['rate_limit_hits'] == 1
        assert api_stats['rate_limit_percentage'] == 25.0
    
    def test_performance_threshold_monitoring(self):
        """Test performance threshold detection and alerting."""
        # Set custom thresholds
        self.performance_monitor.set_threshold("critical_operation", 1.0)
        self.performance_monitor.set_threshold("normal_operation", 5.0)
        
        with patch('services.monitoring_service.logger') as mock_logger:
            # Record operations that exceed and don't exceed thresholds
            self.performance_monitor.record_metric("critical_operation", 2.5, True)  # Exceeds
            self.performance_monitor.record_metric("normal_operation", 3.0, True)   # Doesn't exceed
            self.performance_monitor.record_metric("critical_operation", 0.5, True)  # Doesn't exceed
            
            # Should have one warning for threshold exceeded
            assert mock_logger.warning.call_count == 1
            warning_call = mock_logger.warning.call_args[0][0]
            assert "critical_operation" in warning_call
            assert "exceeded threshold" in warning_call
    
    def test_monitoring_with_recent_metrics_analysis(self):
        """Test analysis of recent metrics for performance trends."""
        # Record metrics over time
        operations = ["search", "generate", "process"]
        
        for i in range(10):
            for op in operations:
                # Simulate increasing response times (performance degradation)
                duration = 1.0 + (i * 0.2)
                success = i < 8  # Last 2 operations fail
                error = None if success else f"Error in iteration {i}"
                
                self.performance_monitor.record_metric(op, duration, success, error)
                time.sleep(0.01)  # Small delay to ensure different timestamps
        
        # Analyze recent metrics (last hour)
        recent_metrics = self.performance_monitor.get_recent_metrics(hours=1)
        assert len(recent_metrics) == 30  # 10 iterations * 3 operations
        
        # Analyze specific operation
        search_metrics = self.performance_monitor.get_recent_metrics("search", hours=1)
        assert len(search_metrics) == 10
        
        # Check that we can detect performance degradation
        early_metrics = [m for m in search_metrics if m.duration < 2.0]
        late_metrics = [m for m in search_metrics if m.duration >= 2.0]
        
        assert len(early_metrics) > 0
        assert len(late_metrics) > 0
        
        # Check error rate analysis
        failed_metrics = [m for m in search_metrics if not m.success]
        assert len(failed_metrics) == 2  # Last 2 should have failed
    
    def teardown_method(self):
        """Clean up after tests."""
        self.performance_monitor.reset_stats()


class TestHealthCheckIntegration:
    """Integration tests for health check functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = Mock(spec=Config)
        self.config.UPLOAD_FOLDER = tempfile.mkdtemp()
        self.config.AZURE_ENDPOINT = "https://test.openai.azure.com"
        self.config.AZURE_API_KEY = "test_key"
        self.config.AZURE_MODEL_NAME = "gpt-4"
        
        self.health_service = HealthService(self.config)
    
    @patch('services.health_service.psutil')
    @patch('services.health_service.VectorDBService')
    @patch('services.health_service.AzureAIClient')
    @patch('services.health_service.azure_api_monitor')
    @patch('services.health_service.vector_search_cache')
    @patch('services.health_service.general_cache')
    @patch('services.health_service.performance_monitor')
    def test_comprehensive_health_check(self, mock_perf_monitor, mock_general_cache, 
                                      mock_vector_cache, mock_api_monitor, 
                                      mock_azure_client_class, mock_vector_db_class, 
                                      mock_psutil):
        """Test comprehensive health check of all components."""
        # Mock system health (healthy)
        mock_memory = Mock()
        mock_memory.percent = 60.0
        mock_memory.available = 4 * (1024**3)
        mock_psutil.virtual_memory.return_value = mock_memory
        
        mock_disk = Mock()
        mock_disk.used = 200 * (1024**3)
        mock_disk.total = 500 * (1024**3)
        mock_disk.free = 300 * (1024**3)
        mock_psutil.disk_usage.return_value = mock_disk
        mock_psutil.cpu_percent.return_value = 30.0
        
        # Mock vector database health (healthy)
        mock_vector_db = Mock()
        mock_vector_db.get_collection_stats.return_value = {
            'document_count': 150,
            'collection_name': 'linkedin_posts',
            'embedding_model': 384
        }
        mock_vector_db.similarity_search.return_value = [{'id': 'test_doc'}]
        mock_vector_db_class.return_value = mock_vector_db
        
        # Mock Azure client health (healthy)
        mock_azure_client = Mock()
        mock_azure_client.health_check.return_value = True
        mock_azure_client.get_client_status.return_value = {
            'authenticated': True,
            'endpoint': self.config.AZURE_ENDPOINT,
            'model': self.config.AZURE_MODEL_NAME
        }
        mock_azure_client_class.return_value = mock_azure_client
        
        mock_api_monitor.get_api_stats.return_value = {
            'total_api_calls': 50,
            'rate_limit_hits': 1,
            'rate_limit_percentage': 2.0
        }
        
        # Mock cache health (healthy)
        mock_vector_cache.get_stats.return_value = {
            'total_entries': 25,
            'active_entries': 23,
            'hit_rate': 0.65,
            'max_size': 100
        }
        
        mock_general_cache.get_stats.return_value = {
            'total_entries': 15,
            'active_entries': 14,
            'hit_rate': 0.70,
            'max_size': 50
        }
        
        # Mock monitoring health (healthy)
        mock_perf_monitor.get_performance_summary.return_value = {
            'total_metrics': 500,
            'success_rate': 0.92,
            'operations': {'search': {}, 'generate': {}, 'process': {}},
            'slow_operations': []
        }
        
        # Perform comprehensive health check
        health_result = self.health_service.check_overall_health()
        
        # Verify overall health
        assert health_result['status'] == 'healthy'
        assert 'timestamp' in health_result
        assert 'response_time' in health_result
        assert health_result['response_time'] > 0
        
        # Verify all components are checked
        components = health_result['components']
        expected_components = ['system', 'vector_database', 'azure_client', 'cache', 'monitoring', 'storage']
        
        for component in expected_components:
            assert component in components
            assert components[component]['status'] == 'healthy'
            assert 'response_time' in components[component]
            assert 'last_checked' in components[component]
        
        # Verify summary
        summary = health_result['summary']
        assert summary['total_components'] == 6
        assert summary['healthy_components'] == 6
        assert summary['degraded_components'] == 0
        assert summary['unhealthy_components'] == 0
        assert summary['health_percentage'] == 100.0
    
    @patch('services.health_service.psutil')
    def test_health_check_with_mixed_component_status(self, mock_psutil):
        """Test health check with mixed component statuses."""
        # Mock system as degraded (high memory usage)
        mock_memory = Mock()
        mock_memory.percent = 85.0  # Above warning threshold
        mock_memory.available = 2 * (1024**3)
        mock_psutil.virtual_memory.return_value = mock_memory
        
        mock_disk = Mock()
        mock_disk.used = 200 * (1024**3)
        mock_disk.total = 500 * (1024**3)
        mock_disk.free = 300 * (1024**3)
        mock_psutil.disk_usage.return_value = mock_disk
        mock_psutil.cpu_percent.return_value = 30.0
        
        # Mock other components as failing
        with patch.object(self.health_service, '_check_vector_db_health') as mock_vector_check, \
             patch.object(self.health_service, '_check_azure_client_health') as mock_azure_check, \
             patch.object(self.health_service, '_check_cache_health') as mock_cache_check, \
             patch.object(self.health_service, '_check_monitoring_health') as mock_monitor_check, \
             patch.object(self.health_service, '_check_storage_health') as mock_storage_check:
            
            # Set up mixed statuses
            mock_vector_check.return_value = Mock(status='unhealthy', message='DB error', details={}, response_time=0.1, last_checked=Mock())
            mock_azure_check.return_value = Mock(status='healthy', message='OK', details={}, response_time=0.2, last_checked=Mock())
            mock_cache_check.return_value = Mock(status='degraded', message='Low hit rate', details={}, response_time=0.1, last_checked=Mock())
            mock_monitor_check.return_value = Mock(status='healthy', message='OK', details={}, response_time=0.1, last_checked=Mock())
            mock_storage_check.return_value = Mock(status='healthy', message='OK', details={}, response_time=0.1, last_checked=Mock())
            
            health_result = self.health_service.check_overall_health()
        
        # Overall status should be unhealthy due to vector DB
        assert health_result['status'] == 'unhealthy'
        
        # Verify summary reflects mixed statuses
        summary = health_result['summary']
        assert summary['healthy_components'] == 3  # azure, monitoring, storage
        assert summary['degraded_components'] == 2  # system, cache
        assert summary['unhealthy_components'] == 1  # vector_database
        assert summary['health_percentage'] == 50.0  # 3/6 * 100
    
    def test_individual_component_health_checks(self):
        """Test individual component health checks."""
        # Test valid component
        with patch.object(self.health_service, '_check_system_health') as mock_check:
            mock_check.return_value = Mock(
                component='system',
                status='healthy',
                message='All good',
                details={'cpu': 25},
                response_time=0.1,
                last_checked=Mock()
            )
            
            result = self.health_service.check_component_health('system')
            
            assert result['component'] == 'system'
            assert result['status'] == 'healthy'
            assert result['message'] == 'All good'
            assert result['details'] == {'cpu': 25}
        
        # Test invalid component
        result = self.health_service.check_component_health('invalid_component')
        assert 'error' in result
        assert 'Unknown component' in result['error']
    
    def teardown_method(self):
        """Clean up test fixtures."""
        if os.path.exists(self.config.UPLOAD_FOLDER):
            os.rmdir(self.config.UPLOAD_FOLDER)


class TestMonitoringOptimizationWorkflow:
    """Integration tests for complete monitoring and optimization workflow."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.vector_cache = VectorSearchCache()
        self.performance_monitor = PerformanceMonitor()
        self.azure_monitor = AzureAPIMonitor(self.performance_monitor)
    
    def test_complete_optimization_workflow(self):
        """Test complete monitoring and optimization workflow."""
        # Step 1: Simulate application operations with monitoring
        operations = [
            ("vector_search", "AI trends", 0.8, True),
            ("vector_search", "AI trends", 0.1, True),  # Cache hit - much faster
            ("vector_search", "tech innovation", 0.9, True),
            ("vector_search", "tech innovation", 0.1, True),  # Cache hit
            ("post_generation", "Generate AI post", 2.5, True),
            ("azure_api_call", "API request", 1.8, True),
        ]
        
        # Simulate vector search with caching
        search_results = [{"id": "1", "content": "AI trends content"}]
        
        for operation, query, duration, success in operations:
            if operation == "vector_search":
                # Check cache first
                cached = self.vector_cache.get_search_results(query)
                if cached is None:
                    # Cache miss - record full duration
                    self.performance_monitor.record_metric(operation, duration, success)
                    # Cache the results
                    self.vector_cache.cache_search_results(query, search_results)
                else:
                    # Cache hit - record fast duration
                    self.performance_monitor.record_metric(operation, duration, success)
            else:
                self.performance_monitor.record_metric(operation, duration, success)
        
        # Step 2: Analyze performance improvements from caching
        vector_search_metrics = self.performance_monitor.get_recent_metrics("vector_search")
        
        # Should have 4 vector search operations
        assert len(vector_search_metrics) == 4
        
        # Check that cached operations are faster
        slow_operations = [m for m in vector_search_metrics if m.duration > 0.5]
        fast_operations = [m for m in vector_search_metrics if m.duration <= 0.5]
        
        assert len(slow_operations) == 2  # Initial searches
        assert len(fast_operations) == 2  # Cached searches
        
        # Step 3: Verify cache statistics show performance benefit
        cache_stats = self.vector_cache.get_stats()
        assert cache_stats['total_entries'] == 2  # Two unique queries cached
        
        # Step 4: Check overall performance summary
        summary = self.performance_monitor.get_performance_summary()
        
        assert summary['total_metrics'] == 6
        assert summary['success_rate'] == 1.0
        
        vector_stats = summary['operations']['vector_search']
        assert vector_stats['total_calls'] == 4
        assert vector_stats['avg_duration'] < 0.5  # Should be low due to caching
    
    def test_performance_degradation_detection(self):
        """Test detection of performance degradation over time."""
        # Simulate gradual performance degradation
        base_duration = 1.0
        degradation_factor = 0.1
        
        for i in range(20):
            # Gradually increasing response times
            duration = base_duration + (i * degradation_factor)
            success = i < 18  # Last 2 operations fail
            
            self.performance_monitor.record_metric(
                "degrading_operation", 
                duration, 
                success,
                error_message="Timeout" if not success else None
            )
        
        # Analyze the degradation
        recent_metrics = self.performance_monitor.get_recent_metrics("degrading_operation")
        
        # Check that we can detect the trend
        early_metrics = recent_metrics[:10]
        late_metrics = recent_metrics[10:]
        
        early_avg = sum(m.duration for m in early_metrics) / len(early_metrics)
        late_avg = sum(m.duration for m in late_metrics) / len(late_metrics)
        
        assert late_avg > early_avg  # Performance degraded over time
        
        # Check error rate increased
        early_errors = sum(1 for m in early_metrics if not m.success)
        late_errors = sum(1 for m in late_metrics if not m.success)
        
        assert late_errors > early_errors
        
        # Check overall statistics reflect the issues
        stats = self.performance_monitor.get_operation_stats("degrading_operation")
        operation_stats = stats["degrading_operation"]
        
        assert operation_stats.error_rate > 0.05  # Should detect error rate
        assert operation_stats.max_duration > 2.5  # Should detect slow operations
    
    def teardown_method(self):
        """Clean up after tests."""
        self.vector_cache.clear()
        self.performance_monitor.reset_stats()


if __name__ == '__main__':
    pytest.main([__file__])