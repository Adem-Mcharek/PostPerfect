"""
Unit tests for monitoring service functionality.
Tests performance monitoring, Azure API monitoring, and metrics collection.
"""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from services.monitoring_service import (
    PerformanceMonitor, AzureAPIMonitor, PerformanceMetric, OperationStats,
    monitor_performance, performance_monitor, azure_api_monitor
)


class TestPerformanceMetric:
    """Test cases for PerformanceMetric data class."""
    
    def test_performance_metric_creation(self):
        """Test creating a performance metric."""
        metric = PerformanceMetric(
            operation="test_operation",
            duration=1.5,
            timestamp=datetime.now(),
            success=True,
            error_message=None,
            metadata={"key": "value"}
        )
        
        assert metric.operation == "test_operation"
        assert metric.duration == 1.5
        assert metric.success is True
        assert metric.error_message is None
        assert metric.metadata == {"key": "value"}


class TestOperationStats:
    """Test cases for OperationStats data class."""
    
    def test_operation_stats_defaults(self):
        """Test default values for operation stats."""
        stats = OperationStats()
        
        assert stats.total_calls == 0
        assert stats.successful_calls == 0
        assert stats.failed_calls == 0
        assert stats.total_duration == 0.0
        assert stats.min_duration == float('inf')
        assert stats.max_duration == 0.0
        assert stats.avg_duration == 0.0
        assert stats.last_call is None
        assert stats.error_rate == 0.0


class TestPerformanceMonitor:
    """Test cases for PerformanceMonitor class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.monitor = PerformanceMonitor(max_metrics=100, retention_hours=1)
    
    def test_monitor_initialization(self):
        """Test performance monitor initialization."""
        assert self.monitor.max_metrics == 100
        assert self.monitor.retention_hours == 1
        assert len(self.monitor.metrics) == 0
        assert len(self.monitor.operation_stats) == 0
        assert 'azure_api_call' in self.monitor.thresholds
    
    def test_record_metric_success(self):
        """Test recording a successful metric."""
        self.monitor.record_metric(
            operation="test_operation",
            duration=1.5,
            success=True,
            metadata={"test": "data"}
        )
        
        assert len(self.monitor.metrics) == 1
        assert "test_operation" in self.monitor.operation_stats
        
        stats = self.monitor.operation_stats["test_operation"]
        assert stats.total_calls == 1
        assert stats.successful_calls == 1
        assert stats.failed_calls == 0
        assert stats.total_duration == 1.5
        assert stats.avg_duration == 1.5
        assert stats.min_duration == 1.5
        assert stats.max_duration == 1.5
        assert stats.error_rate == 0.0
    
    def test_record_metric_failure(self):
        """Test recording a failed metric."""
        self.monitor.record_metric(
            operation="test_operation",
            duration=2.0,
            success=False,
            error_message="Test error"
        )
        
        stats = self.monitor.operation_stats["test_operation"]
        assert stats.total_calls == 1
        assert stats.successful_calls == 0
        assert stats.failed_calls == 1
        assert stats.total_duration == 0.0  # Failed calls don't count toward duration
        assert stats.error_rate == 1.0
    
    def test_record_multiple_metrics(self):
        """Test recording multiple metrics for same operation."""
        # Record successful operations
        self.monitor.record_metric("test_op", 1.0, True)
        self.monitor.record_metric("test_op", 2.0, True)
        self.monitor.record_metric("test_op", 3.0, False, "Error")
        
        stats = self.monitor.operation_stats["test_op"]
        assert stats.total_calls == 3
        assert stats.successful_calls == 2
        assert stats.failed_calls == 1
        assert stats.total_duration == 3.0  # 1.0 + 2.0
        assert stats.avg_duration == 1.5  # 3.0 / 2
        assert stats.min_duration == 1.0
        assert stats.max_duration == 2.0
        assert abs(stats.error_rate - (1/3)) < 0.01
    
    def test_threshold_warning(self):
        """Test threshold warning logging."""
        # Set a low threshold
        self.monitor.set_threshold("test_operation", 0.5)
        
        with patch('services.monitoring_service.logger') as mock_logger:
            # Record metric that exceeds threshold
            self.monitor.record_metric("test_operation", 1.0, True)
            
            # Should log warning
            mock_logger.warning.assert_called_once()
            warning_call = mock_logger.warning.call_args[0][0]
            assert "exceeded threshold" in warning_call
    
    def test_get_operation_stats_specific(self):
        """Test getting stats for specific operation."""
        self.monitor.record_metric("op1", 1.0, True)
        self.monitor.record_metric("op2", 2.0, True)
        
        stats = self.monitor.get_operation_stats("op1")
        assert "op1" in stats
        assert "op2" not in stats
        assert stats["op1"].avg_duration == 1.0
    
    def test_get_operation_stats_all(self):
        """Test getting stats for all operations."""
        self.monitor.record_metric("op1", 1.0, True)
        self.monitor.record_metric("op2", 2.0, True)
        
        stats = self.monitor.get_operation_stats()
        assert "op1" in stats
        assert "op2" in stats
        assert len(stats) == 2
    
    def test_get_recent_metrics(self):
        """Test getting recent metrics."""
        # Record some metrics
        self.monitor.record_metric("test_op", 1.0, True)
        time.sleep(0.1)
        self.monitor.record_metric("test_op", 2.0, True)
        
        recent = self.monitor.get_recent_metrics(hours=1)
        assert len(recent) == 2
        
        # Filter by operation
        recent_op = self.monitor.get_recent_metrics("test_op", hours=1)
        assert len(recent_op) == 2
        assert all(m.operation == "test_op" for m in recent_op)
    
    def test_get_performance_summary(self):
        """Test getting performance summary."""
        # Record various metrics
        self.monitor.record_metric("op1", 1.0, True)
        self.monitor.record_metric("op1", 2.0, False, "Error")
        self.monitor.record_metric("op2", 0.5, True)
        
        summary = self.monitor.get_performance_summary()
        
        assert summary['total_metrics'] == 3
        assert abs(summary['success_rate'] - (2/3)) < 0.01
        assert 'operations' in summary
        assert 'op1' in summary['operations']
        assert 'op2' in summary['operations']
        
        op1_stats = summary['operations']['op1']
        assert op1_stats['total_calls'] == 2
        assert op1_stats['success_rate'] == 0.5
    
    def test_cleanup_old_metrics(self):
        """Test cleaning up old metrics."""
        # Create monitor with short retention
        monitor = PerformanceMonitor(retention_hours=0.0001)  # Very short retention (0.36 seconds)
        
        # Add some metrics
        monitor.record_metric("test", 1.0, True)
        assert len(monitor.metrics) == 1
        
        # Wait for metrics to become old
        time.sleep(0.5)  # Wait longer than retention period
        
        # Cleanup should remove old metrics
        monitor.cleanup_old_metrics()
        assert len(monitor.metrics) == 0
    
    def test_set_threshold(self):
        """Test setting custom thresholds."""
        self.monitor.set_threshold("custom_op", 3.0)
        assert self.monitor.thresholds["custom_op"] == 3.0
    
    def test_reset_stats(self):
        """Test resetting all statistics."""
        # Add some data
        self.monitor.record_metric("test", 1.0, True)
        assert len(self.monitor.metrics) > 0
        assert len(self.monitor.operation_stats) > 0
        
        # Reset
        self.monitor.reset_stats()
        assert len(self.monitor.metrics) == 0
        assert len(self.monitor.operation_stats) == 0


class TestAzureAPIMonitor:
    """Test cases for AzureAPIMonitor class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.perf_monitor = PerformanceMonitor()
        self.azure_monitor = AzureAPIMonitor(self.perf_monitor)
    
    def test_azure_monitor_initialization(self):
        """Test Azure API monitor initialization."""
        assert self.azure_monitor.performance_monitor == self.perf_monitor
        assert self.azure_monitor.api_call_count == 0
        assert self.azure_monitor.rate_limit_hits == 0
        assert self.azure_monitor.last_rate_limit is None
    
    def test_record_successful_api_call(self):
        """Test recording successful API call."""
        self.azure_monitor.record_api_call(
            endpoint="https://test.openai.azure.com",
            duration=1.5,
            success=True,
            status_code=200
        )
        
        assert self.azure_monitor.api_call_count == 1
        assert self.azure_monitor.rate_limit_hits == 0
        
        # Check that metric was recorded in performance monitor
        stats = self.perf_monitor.get_operation_stats("azure_api_call")
        assert "azure_api_call" in stats
        assert stats["azure_api_call"].successful_calls == 1
    
    def test_record_rate_limited_api_call(self):
        """Test recording rate-limited API call."""
        self.azure_monitor.record_api_call(
            endpoint="https://test.openai.azure.com",
            duration=2.0,
            success=False,
            status_code=429,
            error_message="Rate limit exceeded"
        )
        
        assert self.azure_monitor.api_call_count == 1
        assert self.azure_monitor.rate_limit_hits == 1
        assert self.azure_monitor.last_rate_limit is not None
        
        # Check metadata includes rate limit flag
        recent_metrics = self.perf_monitor.get_recent_metrics("azure_api_call")
        assert len(recent_metrics) == 1
        assert recent_metrics[0].metadata.get('rate_limited') is True
    
    def test_get_api_stats(self):
        """Test getting API statistics."""
        # Record some API calls
        self.azure_monitor.record_api_call("endpoint", 1.0, True, 200)
        self.azure_monitor.record_api_call("endpoint", 2.0, False, 429)
        self.azure_monitor.record_api_call("endpoint", 1.5, True, 200)
        
        stats = self.azure_monitor.get_api_stats()
        
        assert stats['total_api_calls'] == 3
        assert stats['rate_limit_hits'] == 1
        assert abs(stats['rate_limit_percentage'] - (1/3 * 100)) < 0.01
        assert stats['last_rate_limit'] is not None


class TestMonitorPerformanceDecorator:
    """Test cases for monitor_performance decorator."""
    
    def setup_method(self):
        """Set up test fixtures."""
        # Clear global monitor
        performance_monitor.reset_stats()
    
    def test_decorator_success(self):
        """Test decorator with successful function."""
        @monitor_performance('test_function')
        def test_func():
            time.sleep(0.1)
            return "success"
        
        result = test_func()
        
        assert result == "success"
        
        # Check that metric was recorded
        stats = performance_monitor.get_operation_stats('test_function')
        assert 'test_function' in stats
        assert stats['test_function'].successful_calls == 1
        assert stats['test_function'].total_duration > 0.1
    
    def test_decorator_failure(self):
        """Test decorator with failing function."""
        @monitor_performance('test_function')
        def test_func():
            raise ValueError("Test error")
        
        with pytest.raises(ValueError):
            test_func()
        
        # Check that failure was recorded
        stats = performance_monitor.get_operation_stats('test_function')
        assert 'test_function' in stats
        assert stats['test_function'].failed_calls == 1
        assert stats['test_function'].successful_calls == 0
    
    def test_decorator_with_metadata(self):
        """Test decorator with metadata."""
        @monitor_performance('test_function', metadata={'version': '1.0'})
        def test_func():
            return "success"
        
        test_func()
        
        # Check that metadata was recorded
        recent_metrics = performance_monitor.get_recent_metrics('test_function')
        assert len(recent_metrics) == 1
        assert recent_metrics[0].metadata == {'version': '1.0'}


class TestGlobalMonitorInstances:
    """Test global monitor instances."""
    
    def test_global_instances_exist(self):
        """Test that global monitor instances exist."""
        assert performance_monitor is not None
        assert azure_api_monitor is not None
        assert isinstance(performance_monitor, PerformanceMonitor)
        assert isinstance(azure_api_monitor, AzureAPIMonitor)
    
    def test_azure_monitor_uses_performance_monitor(self):
        """Test that Azure monitor uses the global performance monitor."""
        assert azure_api_monitor.performance_monitor == performance_monitor


class TestMonitoringIntegration:
    """Integration tests for monitoring functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        performance_monitor.reset_stats()
        azure_api_monitor.api_call_count = 0
        azure_api_monitor.rate_limit_hits = 0
    
    def test_end_to_end_monitoring(self):
        """Test end-to-end monitoring workflow."""
        # Simulate various operations
        performance_monitor.record_metric("vector_search", 0.5, True)
        performance_monitor.record_metric("vector_search", 1.2, True)
        performance_monitor.record_metric("post_generation", 2.5, True)
        performance_monitor.record_metric("post_generation", 3.0, False, "AI model error")
        
        azure_api_monitor.record_api_call("https://api.openai.com", 1.8, True, 200)
        azure_api_monitor.record_api_call("https://api.openai.com", 2.2, False, 429)
        
        # Get comprehensive summary
        perf_summary = performance_monitor.get_performance_summary()
        api_stats = azure_api_monitor.get_api_stats()
        
        # Verify performance summary (account for any existing metrics)
        assert perf_summary['total_metrics'] >= 4
        assert 'vector_search' in perf_summary['operations']
        assert 'post_generation' in perf_summary['operations']
        
        vector_stats = perf_summary['operations']['vector_search']
        assert vector_stats['total_calls'] == 2
        assert vector_stats['success_rate'] == 1.0
        assert vector_stats['avg_duration'] == 0.85  # (0.5 + 1.2) / 2
        
        post_stats = perf_summary['operations']['post_generation']
        assert post_stats['total_calls'] == 2
        assert post_stats['success_rate'] == 0.5
        
        # Verify API stats
        assert api_stats['total_api_calls'] == 2
        assert api_stats['rate_limit_hits'] == 1
        assert api_stats['rate_limit_percentage'] == 50.0
    
    def test_performance_threshold_monitoring(self):
        """Test performance threshold monitoring."""
        # Set strict thresholds
        performance_monitor.set_threshold("slow_operation", 1.0)
        
        with patch('services.monitoring_service.logger') as mock_logger:
            # Record operation that exceeds threshold
            performance_monitor.record_metric("slow_operation", 2.5, True)
            
            # Should trigger warning
            mock_logger.warning.assert_called_once()
            warning_msg = mock_logger.warning.call_args[0][0]
            assert "slow_operation" in warning_msg
            assert "exceeded threshold" in warning_msg
            assert "2.50s > 1.0s" in warning_msg
    
    def teardown_method(self):
        """Clean up after tests."""
        performance_monitor.reset_stats()


if __name__ == '__main__':
    pytest.main([__file__])