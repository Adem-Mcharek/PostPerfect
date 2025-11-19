"""
Unit tests for health service functionality.
Tests health checks for all system components.
"""

import pytest
import os
import tempfile
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from services.health_service import HealthService, HealthStatus, health_service
from config import Config


class TestHealthStatus:
    """Test cases for HealthStatus data class."""
    
    def test_health_status_creation(self):
        """Test creating a health status."""
        status = HealthStatus(
            component="test_component",
            status="healthy",
            message="All systems operational",
            details={"metric": "value"},
            last_checked=datetime.now(),
            response_time=0.5
        )
        
        assert status.component == "test_component"
        assert status.status == "healthy"
        assert status.message == "All systems operational"
        assert status.details == {"metric": "value"}
        assert status.response_time == 0.5


class TestHealthService:
    """Test cases for HealthService class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.config = Mock(spec=Config)
        self.config.UPLOAD_FOLDER = tempfile.mkdtemp()
        self.health_service = HealthService(self.config)
    
    def test_health_service_initialization(self):
        """Test health service initialization."""
        assert self.health_service.config == self.config
        assert 'response_time_warning' in self.health_service.thresholds
        assert 'memory_usage_warning' in self.health_service.thresholds
        assert self.health_service.vector_db is None
        assert self.health_service.azure_client is None
    
    @patch('services.health_service.psutil')
    def test_check_system_health_healthy(self, mock_psutil):
        """Test system health check when system is healthy."""
        # Mock system metrics
        mock_memory = Mock()
        mock_memory.percent = 50.0
        mock_memory.available = 8 * (1024**3)  # 8GB
        mock_psutil.virtual_memory.return_value = mock_memory
        
        mock_disk = Mock()
        mock_disk.used = 100 * (1024**3)  # 100GB
        mock_disk.total = 500 * (1024**3)  # 500GB
        mock_disk.free = 400 * (1024**3)  # 400GB
        mock_psutil.disk_usage.return_value = mock_disk
        
        mock_psutil.cpu_percent.return_value = 25.0
        
        status = self.health_service._check_system_health()
        
        assert status.component == 'system'
        assert status.status == 'healthy'
        assert "healthy" in status.message.lower()
        assert status.details['memory_usage_percent'] == 50.0
        assert status.details['cpu_usage_percent'] == 25.0
    
    @patch('services.health_service.psutil')
    def test_check_system_health_degraded(self, mock_psutil):
        """Test system health check when system is degraded."""
        # Mock high memory usage
        mock_memory = Mock()
        mock_memory.percent = 85.0  # Above warning threshold
        mock_memory.available = 2 * (1024**3)  # 2GB
        mock_psutil.virtual_memory.return_value = mock_memory
        
        mock_disk = Mock()
        mock_disk.used = 100 * (1024**3)
        mock_disk.total = 500 * (1024**3)
        mock_disk.free = 400 * (1024**3)
        mock_psutil.disk_usage.return_value = mock_disk
        
        mock_psutil.cpu_percent.return_value = 25.0
        
        status = self.health_service._check_system_health()
        
        assert status.component == 'system'
        assert status.status == 'degraded'
        assert "High memory usage" in status.message
    
    @patch('services.health_service.psutil')
    def test_check_system_health_unhealthy(self, mock_psutil):
        """Test system health check when system is unhealthy."""
        # Mock critical resource usage
        mock_memory = Mock()
        mock_memory.percent = 95.0  # Above critical threshold
        mock_memory.available = 0.5 * (1024**3)  # 0.5GB
        mock_psutil.virtual_memory.return_value = mock_memory
        
        mock_disk = Mock()
        mock_disk.used = 450 * (1024**3)
        mock_disk.total = 500 * (1024**3)
        mock_disk.free = 50 * (1024**3)
        mock_psutil.disk_usage.return_value = mock_disk
        
        mock_psutil.cpu_percent.return_value = 25.0
        
        status = self.health_service._check_system_health()
        
        assert status.component == 'system'
        assert status.status == 'unhealthy'
        assert "Critical memory usage" in status.message
    
    @patch('services.health_service.psutil')
    def test_check_system_health_error(self, mock_psutil):
        """Test system health check when there's an error."""
        mock_psutil.virtual_memory.side_effect = Exception("System error")
        
        status = self.health_service._check_system_health()
        
        assert status.component == 'system'
        assert status.status == 'unhealthy'
        assert "System health check failed" in status.message
        assert 'error' in status.details
    
    @patch('services.health_service.VectorDBService')
    def test_check_vector_db_health_healthy(self, mock_vector_db_class):
        """Test vector database health check when healthy."""
        mock_vector_db = Mock()
        mock_vector_db.get_collection_stats.return_value = {
            'document_count': 100,
            'collection_name': 'test_collection',
            'embedding_model': 384
        }
        mock_vector_db.similarity_search.return_value = [{'id': 'test'}]
        mock_vector_db_class.return_value = mock_vector_db
        
        status = self.health_service._check_vector_db_health()
        
        assert status.component == 'vector_database'
        assert status.status == 'healthy'
        assert "operational" in status.message.lower()
        assert status.details['document_count'] == 100
    
    @patch('services.health_service.VectorDBService')
    def test_check_vector_db_health_degraded(self, mock_vector_db_class):
        """Test vector database health check when degraded (empty)."""
        mock_vector_db = Mock()
        mock_vector_db.get_collection_stats.return_value = {
            'document_count': 0,
            'collection_name': 'test_collection'
        }
        mock_vector_db.similarity_search.return_value = []
        mock_vector_db_class.return_value = mock_vector_db
        
        status = self.health_service._check_vector_db_health()
        
        assert status.component == 'vector_database'
        assert status.status == 'degraded'
        assert "empty" in status.message.lower()
    
    @patch('services.health_service.VectorDBService')
    def test_check_vector_db_health_error(self, mock_vector_db_class):
        """Test vector database health check with error."""
        mock_vector_db_class.side_effect = Exception("Database connection failed")
        
        status = self.health_service._check_vector_db_health()
        
        assert status.component == 'vector_database'
        assert status.status == 'unhealthy'
        assert "health check failed" in status.message
    
    @patch('services.health_service.AzureAIClient')
    @patch('services.health_service.azure_api_monitor')
    def test_check_azure_client_health_healthy(self, mock_api_monitor, mock_azure_client_class):
        """Test Azure client health check when healthy."""
        mock_azure_client = Mock()
        mock_azure_client.health_check.return_value = True
        mock_azure_client.get_client_status.return_value = {
            'authenticated': True,
            'endpoint': 'https://test.openai.azure.com',
            'model': 'gpt-4'
        }
        mock_azure_client_class.return_value = mock_azure_client
        
        mock_api_monitor.get_api_stats.return_value = {
            'total_api_calls': 100,
            'rate_limit_hits': 2,
            'rate_limit_percentage': 2.0
        }
        
        status = self.health_service._check_azure_client_health()
        
        assert status.component == 'azure_client'
        assert status.status == 'healthy'
        assert "operational" in status.message.lower()
        assert status.details['authenticated'] is True
    
    @patch('services.health_service.AzureAIClient')
    @patch('services.health_service.azure_api_monitor')
    def test_check_azure_client_health_degraded(self, mock_api_monitor, mock_azure_client_class):
        """Test Azure client health check when degraded (high error rate)."""
        mock_azure_client = Mock()
        mock_azure_client.health_check.return_value = True
        mock_azure_client.get_client_status.return_value = {'authenticated': True}
        mock_azure_client_class.return_value = mock_azure_client
        
        mock_api_monitor.get_api_stats.return_value = {
            'total_api_calls': 100,
            'rate_limit_hits': 8,
            'rate_limit_percentage': 8.0  # Above warning threshold
        }
        
        status = self.health_service._check_azure_client_health()
        
        assert status.component == 'azure_client'
        assert status.status == 'degraded'
        assert "Elevated Azure API error rate" in status.message
    
    @patch('services.health_service.vector_search_cache')
    @patch('services.health_service.general_cache')
    def test_check_cache_health_healthy(self, mock_general_cache, mock_vector_cache):
        """Test cache health check when healthy."""
        mock_vector_cache.get_stats.return_value = {
            'total_entries': 50,
            'active_entries': 45,
            'hit_rate': 0.75,
            'max_size': 100
        }
        
        mock_general_cache.get_stats.return_value = {
            'total_entries': 30,
            'active_entries': 28,
            'hit_rate': 0.80,
            'max_size': 50
        }
        
        status = self.health_service._check_cache_health()
        
        assert status.component == 'cache'
        assert status.status == 'healthy'
        assert "operational" in status.message.lower()
        assert status.details['vector_cache']['hit_rate_percent'] == 75.0
    
    @patch('services.health_service.vector_search_cache')
    @patch('services.health_service.general_cache')
    def test_check_cache_health_degraded(self, mock_general_cache, mock_vector_cache):
        """Test cache health check when degraded (low hit rate)."""
        mock_vector_cache.get_stats.return_value = {
            'total_entries': 50,
            'active_entries': 45,
            'hit_rate': 0.15,  # Low hit rate
            'max_size': 100
        }
        
        mock_general_cache.get_stats.return_value = {
            'total_entries': 30,
            'active_entries': 28,
            'hit_rate': 0.80,
            'max_size': 50
        }
        
        status = self.health_service._check_cache_health()
        
        assert status.component == 'cache'
        assert status.status == 'degraded'
        assert "Low vector cache hit rate" in status.message
    
    @patch('services.health_service.performance_monitor')
    def test_check_monitoring_health_healthy(self, mock_perf_monitor):
        """Test monitoring health check when healthy."""
        mock_perf_monitor.get_performance_summary.return_value = {
            'total_metrics': 1000,
            'success_rate': 0.95,
            'operations': {'op1': {}, 'op2': {}},
            'slow_operations': []
        }
        
        status = self.health_service._check_monitoring_health()
        
        assert status.component == 'monitoring'
        assert status.status == 'healthy'
        assert "operational" in status.message.lower()
        assert status.details['total_metrics'] == 1000
        assert status.details['success_rate_percent'] == 95.0
    
    @patch('services.health_service.performance_monitor')
    def test_check_monitoring_health_degraded(self, mock_perf_monitor):
        """Test monitoring health check when degraded."""
        mock_perf_monitor.get_performance_summary.return_value = {
            'total_metrics': 0,  # No metrics collected
            'success_rate': 1.0,
            'operations': {},
            'slow_operations': []
        }
        
        status = self.health_service._check_monitoring_health()
        
        assert status.component == 'monitoring'
        assert status.status == 'degraded'
        assert "No performance metrics collected" in status.message
    
    def test_check_storage_health_healthy(self):
        """Test storage health check when healthy."""
        # Upload directory should exist from setup
        assert os.path.exists(self.config.UPLOAD_FOLDER)
        
        status = self.health_service._check_storage_health()
        
        assert status.component == 'storage'
        assert status.status == 'healthy'
        assert "accessible" in status.message.lower()
        assert status.details['exists'] is True
        assert status.details['writable'] is True
    
    def test_check_storage_health_unhealthy_missing_dir(self):
        """Test storage health check when directory doesn't exist."""
        self.config.UPLOAD_FOLDER = "/nonexistent/directory"
        
        status = self.health_service._check_storage_health()
        
        assert status.component == 'storage'
        assert status.status == 'unhealthy'
        assert "does not exist" in status.message
        assert status.details['exists'] is False
    
    def test_determine_overall_status(self):
        """Test determining overall status from components."""
        # All healthy
        components = {
            'comp1': HealthStatus('comp1', 'healthy', '', {}, datetime.now()),
            'comp2': HealthStatus('comp2', 'healthy', '', {}, datetime.now())
        }
        assert self.health_service._determine_overall_status(components) == 'healthy'
        
        # One degraded
        components['comp2'].status = 'degraded'
        assert self.health_service._determine_overall_status(components) == 'degraded'
        
        # One unhealthy
        components['comp1'].status = 'unhealthy'
        assert self.health_service._determine_overall_status(components) == 'unhealthy'
    
    def test_generate_health_summary(self):
        """Test generating health summary."""
        components = {
            'comp1': HealthStatus('comp1', 'healthy', '', {}, datetime.now()),
            'comp2': HealthStatus('comp2', 'degraded', '', {}, datetime.now()),
            'comp3': HealthStatus('comp3', 'unhealthy', '', {}, datetime.now())
        }
        
        summary = self.health_service._generate_health_summary(components)
        
        assert summary['total_components'] == 3
        assert summary['healthy_components'] == 1
        assert summary['degraded_components'] == 1
        assert summary['unhealthy_components'] == 1
        assert abs(summary['health_percentage'] - (1/3 * 100)) < 0.01
    
    @patch.object(HealthService, '_check_system_health')
    @patch.object(HealthService, '_check_vector_db_health')
    def test_check_overall_health(self, mock_vector_check, mock_system_check):
        """Test overall health check."""
        mock_system_check.return_value = HealthStatus(
            'system', 'healthy', 'OK', {}, datetime.now(), 0.1
        )
        mock_vector_check.return_value = HealthStatus(
            'vector_database', 'healthy', 'OK', {}, datetime.now(), 0.2
        )
        
        with patch.object(self.health_service, '_check_azure_client_health'), \
             patch.object(self.health_service, '_check_cache_health'), \
             patch.object(self.health_service, '_check_monitoring_health'), \
             patch.object(self.health_service, '_check_storage_health'):
            
            result = self.health_service.check_overall_health()
        
        assert result['status'] == 'healthy'
        assert 'timestamp' in result
        assert 'response_time' in result
        assert 'components' in result
        assert 'summary' in result
        assert len(result['components']) == 6  # All components
    
    def test_check_component_health_valid(self):
        """Test checking health of specific valid component."""
        with patch.object(self.health_service, '_check_system_health') as mock_check:
            mock_check.return_value = HealthStatus(
                'system', 'healthy', 'OK', {'cpu': 25}, datetime.now(), 0.1
            )
            
            result = self.health_service.check_component_health('system')
        
        assert result['component'] == 'system'
        assert result['status'] == 'healthy'
        assert result['message'] == 'OK'
        assert result['details'] == {'cpu': 25}
    
    def test_check_component_health_invalid(self):
        """Test checking health of invalid component."""
        result = self.health_service.check_component_health('invalid_component')
        
        assert 'error' in result
        assert 'Unknown component' in result['error']
        assert 'available_components' in result
    
    def teardown_method(self):
        """Clean up test fixtures."""
        if os.path.exists(self.config.UPLOAD_FOLDER):
            os.rmdir(self.config.UPLOAD_FOLDER)


class TestGlobalHealthService:
    """Test global health service instance."""
    
    def test_global_health_service_exists(self):
        """Test that global health service instance exists."""
        assert health_service is not None
        assert isinstance(health_service, HealthService)


if __name__ == '__main__':
    pytest.main([__file__])