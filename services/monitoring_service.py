"""
Performance monitoring service for tracking application metrics.
Monitors Azure API calls, database operations, and system performance.
"""

import time
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict, deque
import threading
from functools import wraps

logger = logging.getLogger(__name__)

@dataclass
class PerformanceMetric:
    """Data model for performance metrics."""
    operation: str
    duration: float
    timestamp: datetime
    success: bool
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class OperationStats:
    """Statistics for a specific operation type."""
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    total_duration: float = 0.0
    min_duration: float = float('inf')
    max_duration: float = 0.0
    avg_duration: float = 0.0
    last_call: Optional[datetime] = None
    error_rate: float = 0.0

class PerformanceMonitor:
    """
    Performance monitoring service for tracking operation metrics.
    Thread-safe implementation with configurable retention periods.
    """
    
    def __init__(self, max_metrics: int = 10000, retention_hours: int = 24):
        """
        Initialize performance monitor.
        
        Args:
            max_metrics: Maximum number of metrics to retain
            retention_hours: Hours to retain metrics data
        """
        self.max_metrics = max_metrics
        self.retention_hours = retention_hours
        self.metrics: deque = deque(maxlen=max_metrics)
        self.operation_stats: Dict[str, OperationStats] = defaultdict(OperationStats)
        self._lock = threading.Lock()
        
        # Performance thresholds (in seconds)
        self.thresholds = {
            'azure_api_call': 5.0,
            'vector_search': 2.0,
            'database_operation': 1.0,
            'file_processing': 10.0,
            'embedding_generation': 3.0
        }
    
    def record_metric(self, operation: str, duration: float, success: bool = True, 
                     error_message: str = None, metadata: Dict[str, Any] = None):
        """
        Record a performance metric.
        
        Args:
            operation: Name of the operation
            duration: Duration in seconds
            success: Whether the operation was successful
            error_message: Error message if operation failed
            metadata: Additional metadata
        """
        with self._lock:
            metric = PerformanceMetric(
                operation=operation,
                duration=duration,
                timestamp=datetime.now(),
                success=success,
                error_message=error_message,
                metadata=metadata or {}
            )
            
            self.metrics.append(metric)
            self._update_operation_stats(metric)
            
            # Check if operation exceeded threshold
            threshold = self.thresholds.get(operation)
            if threshold and duration > threshold:
                logger.warning(
                    f"Operation '{operation}' exceeded threshold: "
                    f"{duration:.2f}s > {threshold}s"
                )
    
    def _update_operation_stats(self, metric: PerformanceMetric):
        """Update statistics for an operation."""
        stats = self.operation_stats[metric.operation]
        
        stats.total_calls += 1
        stats.last_call = metric.timestamp
        
        if metric.success:
            stats.successful_calls += 1
            stats.total_duration += metric.duration
            stats.min_duration = min(stats.min_duration, metric.duration)
            stats.max_duration = max(stats.max_duration, metric.duration)
            stats.avg_duration = stats.total_duration / stats.successful_calls
        else:
            stats.failed_calls += 1
        
        stats.error_rate = stats.failed_calls / stats.total_calls
    
    def get_operation_stats(self, operation: str = None) -> Dict[str, OperationStats]:
        """
        Get statistics for operations.
        
        Args:
            operation: Specific operation name, or None for all operations
            
        Returns:
            Dictionary of operation statistics
        """
        with self._lock:
            if operation:
                return {operation: self.operation_stats.get(operation, OperationStats())}
            return dict(self.operation_stats)
    
    def get_recent_metrics(self, operation: str = None, 
                          hours: int = 1) -> List[PerformanceMetric]:
        """
        Get recent metrics for analysis.
        
        Args:
            operation: Filter by operation name
            hours: Number of hours to look back
            
        Returns:
            List of recent metrics
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        with self._lock:
            recent_metrics = [
                metric for metric in self.metrics
                if metric.timestamp >= cutoff_time
            ]
            
            if operation:
                recent_metrics = [
                    metric for metric in recent_metrics
                    if metric.operation == operation
                ]
            
            return recent_metrics
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """
        Get overall performance summary.
        
        Returns:
            Dictionary containing performance summary
        """
        with self._lock:
            total_metrics = len(self.metrics)
            if total_metrics == 0:
                return {'total_metrics': 0, 'operations': {}}
            
            # Calculate overall stats
            successful_operations = sum(
                1 for metric in self.metrics if metric.success
            )
            
            # Get slow operations (above threshold)
            slow_operations = []
            for metric in self.metrics:
                threshold = self.thresholds.get(metric.operation)
                if threshold and metric.duration > threshold:
                    slow_operations.append({
                        'operation': metric.operation,
                        'duration': metric.duration,
                        'threshold': threshold,
                        'timestamp': metric.timestamp.isoformat()
                    })
            
            return {
                'total_metrics': total_metrics,
                'success_rate': successful_operations / total_metrics,
                'operations': {
                    name: {
                        'total_calls': stats.total_calls,
                        'success_rate': 1 - stats.error_rate,
                        'avg_duration': stats.avg_duration,
                        'min_duration': stats.min_duration if stats.min_duration != float('inf') else 0,
                        'max_duration': stats.max_duration,
                        'last_call': stats.last_call.isoformat() if stats.last_call else None
                    }
                    for name, stats in self.operation_stats.items()
                },
                'slow_operations': slow_operations[-10:],  # Last 10 slow operations
                'retention_hours': self.retention_hours
            }
    
    def cleanup_old_metrics(self):
        """Remove metrics older than retention period."""
        cutoff_time = datetime.now() - timedelta(hours=self.retention_hours)
        
        with self._lock:
            # Convert to list to avoid modifying deque during iteration
            metrics_list = list(self.metrics)
            self.metrics.clear()
            
            # Keep only recent metrics
            for metric in metrics_list:
                if metric.timestamp >= cutoff_time:
                    self.metrics.append(metric)
            
            logger.info(f"Cleaned up old metrics, retained {len(self.metrics)} metrics")
    
    def set_threshold(self, operation: str, threshold: float):
        """
        Set performance threshold for an operation.
        
        Args:
            operation: Operation name
            threshold: Threshold in seconds
        """
        self.thresholds[operation] = threshold
        logger.info(f"Set threshold for '{operation}': {threshold}s")
    
    def reset_stats(self):
        """Reset all statistics and metrics."""
        with self._lock:
            self.metrics.clear()
            self.operation_stats.clear()
            logger.info("Reset all performance statistics")


def monitor_performance(operation: str, metadata: Dict[str, Any] = None):
    """
    Decorator for monitoring function performance.
    
    Args:
        operation: Name of the operation being monitored
        metadata: Additional metadata to record
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            success = True
            error_message = None
            
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                success = False
                error_message = str(e)
                raise
            finally:
                duration = time.time() - start_time
                performance_monitor.record_metric(
                    operation=operation,
                    duration=duration,
                    success=success,
                    error_message=error_message,
                    metadata=metadata
                )
        
        return wrapper
    return decorator


class AzureAPIMonitor:
    """Specialized monitor for Azure API calls."""
    
    def __init__(self, performance_monitor: PerformanceMonitor):
        self.performance_monitor = performance_monitor
        self.api_call_count = 0
        self.rate_limit_hits = 0
        self.last_rate_limit = None
    
    def record_api_call(self, endpoint: str, duration: float, success: bool = True,
                       status_code: int = None, error_message: str = None):
        """Record Azure API call metrics."""
        self.api_call_count += 1
        
        metadata = {
            'endpoint': endpoint,
            'status_code': status_code,
            'call_number': self.api_call_count
        }
        
        # Check for rate limiting
        if status_code == 429:
            self.rate_limit_hits += 1
            self.last_rate_limit = datetime.now()
            metadata['rate_limited'] = True
        
        self.performance_monitor.record_metric(
            operation='azure_api_call',
            duration=duration,
            success=success,
            error_message=error_message,
            metadata=metadata
        )
    
    def get_api_stats(self) -> Dict[str, Any]:
        """Get Azure API specific statistics."""
        return {
            'total_api_calls': self.api_call_count,
            'rate_limit_hits': self.rate_limit_hits,
            'last_rate_limit': self.last_rate_limit.isoformat() if self.last_rate_limit else None,
            'rate_limit_percentage': (self.rate_limit_hits / max(self.api_call_count, 1)) * 100
        }


# Global performance monitor instance
performance_monitor = PerformanceMonitor()
azure_api_monitor = AzureAPIMonitor(performance_monitor)