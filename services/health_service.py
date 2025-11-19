"""
Health check service for monitoring application components.
Provides comprehensive health checks for all system components.
"""

import logging
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
import os
import psutil

from services.vector_db import VectorDBService
from integrations.azure_client import AzureAIClient
from services.monitoring_service import performance_monitor, azure_api_monitor
from services.cache_service import vector_search_cache, general_cache
from config import Config

logger = logging.getLogger(__name__)

@dataclass
class HealthStatus:
    """Health status data model."""
    component: str
    status: str  # 'healthy', 'degraded', 'unhealthy'
    message: str
    details: Dict[str, Any]
    last_checked: datetime
    response_time: Optional[float] = None

class HealthService:
    """
    Comprehensive health check service for all application components.
    """
    
    def __init__(self, config: Config = None):
        """Initialize health service."""
        self.config = config or Config()
        self.logger = logging.getLogger(__name__)
        self.vector_db = None
        self.azure_client = None
        
        # Health check thresholds
        self.thresholds = {
            'response_time_warning': 2.0,  # seconds
            'response_time_critical': 5.0,  # seconds
            'memory_usage_warning': 80.0,  # percentage
            'memory_usage_critical': 90.0,  # percentage
            'disk_usage_warning': 80.0,  # percentage
            'disk_usage_critical': 90.0,  # percentage
            'error_rate_warning': 5.0,  # percentage
            'error_rate_critical': 10.0,  # percentage
        }
    
    def check_overall_health(self) -> Dict[str, Any]:
        """
        Perform comprehensive health check of all components.
        
        Returns:
            Dictionary containing overall health status and component details
        """
        start_time = time.time()
        
        # Check all components
        components = {
            'system': self._check_system_health(),
            'vector_database': self._check_vector_db_health(),
            'azure_client': self._check_azure_client_health(),
            'cache': self._check_cache_health(),
            'monitoring': self._check_monitoring_health(),
            'storage': self._check_storage_health()
        }
        
        # Determine overall status
        overall_status = self._determine_overall_status(components)
        
        response_time = time.time() - start_time
        
        return {
            'status': overall_status,
            'timestamp': datetime.now().isoformat(),
            'response_time': response_time,
            'components': {name: {
                'status': comp.status,
                'message': comp.message,
                'details': comp.details,
                'response_time': comp.response_time,
                'last_checked': comp.last_checked.isoformat()
            } for name, comp in components.items()},
            'summary': self._generate_health_summary(components)
        }
    
    def _check_system_health(self) -> HealthStatus:
        """Check system resource health."""
        start_time = time.time()
        
        try:
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Determine status
            status = 'healthy'
            messages = []
            
            if memory_percent > self.thresholds['memory_usage_critical']:
                status = 'unhealthy'
                messages.append(f"Critical memory usage: {memory_percent:.1f}%")
            elif memory_percent > self.thresholds['memory_usage_warning']:
                status = 'degraded'
                messages.append(f"High memory usage: {memory_percent:.1f}%")
            
            if disk_percent > self.thresholds['disk_usage_critical']:
                status = 'unhealthy'
                messages.append(f"Critical disk usage: {disk_percent:.1f}%")
            elif disk_percent > self.thresholds['disk_usage_warning']:
                if status == 'healthy':
                    status = 'degraded'
                messages.append(f"High disk usage: {disk_percent:.1f}%")
            
            message = '; '.join(messages) if messages else "System resources are healthy"
            
            return HealthStatus(
                component='system',
                status=status,
                message=message,
                details={
                    'memory_usage_percent': memory_percent,
                    'memory_available_gb': memory.available / (1024**3),
                    'disk_usage_percent': disk_percent,
                    'disk_free_gb': disk.free / (1024**3),
                    'cpu_usage_percent': cpu_percent
                },
                last_checked=datetime.now(),
                response_time=time.time() - start_time
            )
            
        except Exception as e:
            return HealthStatus(
                component='system',
                status='unhealthy',
                message=f"System health check failed: {str(e)}",
                details={'error': str(e)},
                last_checked=datetime.now(),
                response_time=time.time() - start_time
            )
    
    def _check_vector_db_health(self) -> HealthStatus:
        """Check vector database health."""
        start_time = time.time()
        
        try:
            if not self.vector_db:
                self.vector_db = VectorDBService()
            
            # Test basic operations
            stats = self.vector_db.get_collection_stats()
            
            # Check if database is accessible
            if 'error' in stats:
                return HealthStatus(
                    component='vector_database',
                    status='unhealthy',
                    message=f"Vector database error: {stats['error']}",
                    details=stats,
                    last_checked=datetime.now(),
                    response_time=time.time() - start_time
                )
            
            # Test search functionality
            test_results = self.vector_db.similarity_search("test query", k=1)
            
            status = 'healthy'
            message = "Vector database is operational"
            
            # Check document count
            doc_count = stats.get('document_count', 0)
            if doc_count == 0:
                status = 'degraded'
                message = "Vector database is empty - no documents indexed"
            
            return HealthStatus(
                component='vector_database',
                status=status,
                message=message,
                details={
                    'document_count': doc_count,
                    'collection_name': stats.get('collection_name'),
                    'embedding_dimension': stats.get('embedding_model'),
                    'test_search_results': len(test_results)
                },
                last_checked=datetime.now(),
                response_time=time.time() - start_time
            )
            
        except Exception as e:
            return HealthStatus(
                component='vector_database',
                status='unhealthy',
                message=f"Vector database health check failed: {str(e)}",
                details={'error': str(e)},
                last_checked=datetime.now(),
                response_time=time.time() - start_time
            )
    
    def _check_azure_client_health(self) -> HealthStatus:
        """Check Azure AI client health."""
        start_time = time.time()
        
        try:
            if not self.azure_client:
                self.azure_client = AzureAIClient(self.config)
            
            # Check authentication and configuration
            is_healthy = self.azure_client.health_check()
            client_status = self.azure_client.get_client_status()
            
            # Get API statistics
            api_stats = azure_api_monitor.get_api_stats()
            
            status = 'healthy' if is_healthy else 'unhealthy'
            message = "Azure client is operational" if is_healthy else "Azure client is not operational"
            
            # Check error rate
            error_rate = api_stats.get('rate_limit_percentage', 0)
            if error_rate > self.thresholds['error_rate_critical']:
                status = 'unhealthy'
                message = f"High Azure API error rate: {error_rate:.1f}%"
            elif error_rate > self.thresholds['error_rate_warning']:
                status = 'degraded'
                message = f"Elevated Azure API error rate: {error_rate:.1f}%"
            
            return HealthStatus(
                component='azure_client',
                status=status,
                message=message,
                details={
                    'authenticated': client_status.get('authenticated', False),
                    'endpoint': client_status.get('endpoint'),
                    'model': client_status.get('model'),
                    'total_api_calls': api_stats.get('total_api_calls', 0),
                    'rate_limit_hits': api_stats.get('rate_limit_hits', 0),
                    'error_rate_percent': error_rate
                },
                last_checked=datetime.now(),
                response_time=time.time() - start_time
            )
            
        except Exception as e:
            return HealthStatus(
                component='azure_client',
                status='unhealthy',
                message=f"Azure client health check failed: {str(e)}",
                details={'error': str(e)},
                last_checked=datetime.now(),
                response_time=time.time() - start_time
            )
    
    def _check_cache_health(self) -> HealthStatus:
        """Check cache system health."""
        start_time = time.time()
        
        try:
            # Get cache statistics
            vector_cache_stats = vector_search_cache.get_stats()
            general_cache_stats = general_cache.get_stats()
            
            status = 'healthy'
            message = "Cache system is operational"
            
            # Check hit rates
            vector_hit_rate = vector_cache_stats.get('hit_rate', 0) * 100
            general_hit_rate = general_cache_stats.get('hit_rate', 0) * 100
            
            if vector_hit_rate < 20:  # Low hit rate might indicate issues
                status = 'degraded'
                message = f"Low vector cache hit rate: {vector_hit_rate:.1f}%"
            
            return HealthStatus(
                component='cache',
                status=status,
                message=message,
                details={
                    'vector_cache': {
                        'total_entries': vector_cache_stats.get('total_entries', 0),
                        'active_entries': vector_cache_stats.get('active_entries', 0),
                        'hit_rate_percent': vector_hit_rate,
                        'max_size': vector_cache_stats.get('max_size', 0)
                    },
                    'general_cache': {
                        'total_entries': general_cache_stats.get('total_entries', 0),
                        'active_entries': general_cache_stats.get('active_entries', 0),
                        'hit_rate_percent': general_hit_rate,
                        'max_size': general_cache_stats.get('max_size', 0)
                    }
                },
                last_checked=datetime.now(),
                response_time=time.time() - start_time
            )
            
        except Exception as e:
            return HealthStatus(
                component='cache',
                status='unhealthy',
                message=f"Cache health check failed: {str(e)}",
                details={'error': str(e)},
                last_checked=datetime.now(),
                response_time=time.time() - start_time
            )
    
    def _check_monitoring_health(self) -> HealthStatus:
        """Check monitoring system health."""
        start_time = time.time()
        
        try:
            # Get performance monitoring statistics
            perf_summary = performance_monitor.get_performance_summary()
            
            status = 'healthy'
            message = "Monitoring system is operational"
            
            total_metrics = perf_summary.get('total_metrics', 0)
            success_rate = perf_summary.get('success_rate', 1.0) * 100
            
            if success_rate < 90:
                status = 'degraded'
                message = f"Low operation success rate: {success_rate:.1f}%"
            
            if total_metrics == 0:
                status = 'degraded'
                message = "No performance metrics collected yet"
            
            return HealthStatus(
                component='monitoring',
                status=status,
                message=message,
                details={
                    'total_metrics': total_metrics,
                    'success_rate_percent': success_rate,
                    'operations_monitored': len(perf_summary.get('operations', {})),
                    'slow_operations_count': len(perf_summary.get('slow_operations', []))
                },
                last_checked=datetime.now(),
                response_time=time.time() - start_time
            )
            
        except Exception as e:
            return HealthStatus(
                component='monitoring',
                status='unhealthy',
                message=f"Monitoring health check failed: {str(e)}",
                details={'error': str(e)},
                last_checked=datetime.now(),
                response_time=time.time() - start_time
            )
    
    def _check_storage_health(self) -> HealthStatus:
        """Check file storage health."""
        start_time = time.time()
        
        try:
            # Check upload directory
            upload_dir = getattr(self.config, 'UPLOAD_FOLDER', 'uploads')
            
            if not os.path.exists(upload_dir):
                return HealthStatus(
                    component='storage',
                    status='unhealthy',
                    message=f"Upload directory does not exist: {upload_dir}",
                    details={'upload_dir': upload_dir, 'exists': False},
                    last_checked=datetime.now(),
                    response_time=time.time() - start_time
                )
            
            # Check write permissions
            test_file = os.path.join(upload_dir, '.health_check')
            try:
                with open(test_file, 'w') as f:
                    f.write('health check')
                os.remove(test_file)
                writable = True
            except:
                writable = False
            
            # Count files in upload directory
            file_count = len([f for f in os.listdir(upload_dir) 
                            if os.path.isfile(os.path.join(upload_dir, f))])
            
            status = 'healthy' if writable else 'unhealthy'
            message = "Storage is accessible" if writable else "Storage is not writable"
            
            return HealthStatus(
                component='storage',
                status=status,
                message=message,
                details={
                    'upload_dir': upload_dir,
                    'exists': True,
                    'writable': writable,
                    'file_count': file_count
                },
                last_checked=datetime.now(),
                response_time=time.time() - start_time
            )
            
        except Exception as e:
            return HealthStatus(
                component='storage',
                status='unhealthy',
                message=f"Storage health check failed: {str(e)}",
                details={'error': str(e)},
                last_checked=datetime.now(),
                response_time=time.time() - start_time
            )
    
    def _determine_overall_status(self, components: Dict[str, HealthStatus]) -> str:
        """Determine overall system status from component statuses."""
        statuses = [comp.status for comp in components.values()]
        
        if 'unhealthy' in statuses:
            return 'unhealthy'
        elif 'degraded' in statuses:
            return 'degraded'
        else:
            return 'healthy'
    
    def _generate_health_summary(self, components: Dict[str, HealthStatus]) -> Dict[str, Any]:
        """Generate health summary statistics."""
        total_components = len(components)
        healthy_count = sum(1 for comp in components.values() if comp.status == 'healthy')
        degraded_count = sum(1 for comp in components.values() if comp.status == 'degraded')
        unhealthy_count = sum(1 for comp in components.values() if comp.status == 'unhealthy')
        
        return {
            'total_components': total_components,
            'healthy_components': healthy_count,
            'degraded_components': degraded_count,
            'unhealthy_components': unhealthy_count,
            'health_percentage': (healthy_count / total_components) * 100
        }
    
    def check_component_health(self, component: str) -> Dict[str, Any]:
        """
        Check health of a specific component.
        
        Args:
            component: Component name to check
            
        Returns:
            Health status for the specific component
        """
        component_checks = {
            'system': self._check_system_health,
            'vector_database': self._check_vector_db_health,
            'azure_client': self._check_azure_client_health,
            'cache': self._check_cache_health,
            'monitoring': self._check_monitoring_health,
            'storage': self._check_storage_health
        }
        
        if component not in component_checks:
            return {
                'error': f"Unknown component: {component}",
                'available_components': list(component_checks.keys())
            }
        
        health_status = component_checks[component]()
        
        return {
            'component': component,
            'status': health_status.status,
            'message': health_status.message,
            'details': health_status.details,
            'response_time': health_status.response_time,
            'last_checked': health_status.last_checked.isoformat()
        }


# Global health service instance
health_service = HealthService()