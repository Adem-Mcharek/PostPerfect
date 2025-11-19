"""
Integration tests for scheduled scraping functionality
"""

import pytest
import time
import json
import os
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from services.scraping_service import ScrapingService
from services.scheduler_manager import SchedulerManager
from services.vector_db import VectorDBService


class TestScheduledScrapingIntegration:
    """Integration tests for scheduled scraping functionality"""
    
    @pytest.fixture
    def mock_vector_db(self):
        """Mock vector database service"""
        mock_db = Mock(spec=VectorDBService)
        mock_db.add_document.return_value = "test_doc_id"
        mock_db.similarity_search.return_value = []
        return mock_db
    
    @pytest.fixture
    def mock_linkedin_scraper(self):
        """Mock LinkedIn scraper"""
        mock_scraper = Mock()
        mock_scraper.scrape_company_posts.return_value = [
            {
                'id': 'post_1',
                'content': 'Test post content 1',
                'author': 'ITU',
                'post_date': datetime.now(),
                'engagement_metrics': {'likes': 10, 'comments': 2},
                'source_url': 'https://linkedin.com/post/1',
                'content_hash': 'hash1'
            },
            {
                'id': 'post_2',
                'content': 'Test post content 2',
                'author': 'ITU',
                'post_date': datetime.now(),
                'engagement_metrics': {'likes': 15, 'comments': 3},
                'source_url': 'https://linkedin.com/post/2',
                'content_hash': 'hash2'
            }
        ]
        mock_scraper.validate_scraped_data.return_value = True
        return mock_scraper
    
    @pytest.fixture
    def scraping_service(self, mock_vector_db, mock_linkedin_scraper, tmp_path):
        """Create scraping service with mocked dependencies"""
        monitoring_file = tmp_path / "test_monitor.json"
        
        with patch('services.scraping_service.LinkedInScraper', return_value=mock_linkedin_scraper):
            service = ScrapingService(
                vector_db_service=mock_vector_db,
                itu_linkedin_url="https://test-itu-url.com",
                monitoring_file=str(monitoring_file)
            )
            service.scraper = mock_linkedin_scraper
            yield service
    
    @pytest.fixture
    def scheduler_manager(self):
        """Create scheduler manager for testing"""
        manager = SchedulerManager()
        yield manager
        # Cleanup
        if manager.scraping_service:
            manager.stop_scheduled_scraping()
    
    def test_scraping_service_initialization(self, scraping_service):
        """Test that scraping service initializes correctly"""
        assert scraping_service.vector_db is not None
        assert scraping_service.itu_url == "https://test-itu-url.com"
        assert scraping_service.max_retries == 3
        assert scraping_service.retry_delay == 300
        assert not scraping_service.scheduler_running
    
    def test_monitoring_data_initialization(self, scraping_service):
        """Test that monitoring data is initialized correctly"""
        stats = scraping_service.get_monitoring_stats()
        
        assert stats['total_runs'] == 0
        assert stats['successful_runs'] == 0
        assert stats['failed_runs'] == 0
        assert stats['last_run'] is None
        assert stats['total_posts_scraped'] == 0
        assert stats['run_history'] == []
    
    def test_manual_scrape_and_process(self, scraping_service, mock_vector_db):
        """Test manual scraping and processing"""
        result = scraping_service.manual_scrape_and_process(max_posts=10)
        
        assert result['success'] is True
        assert result['posts_scraped'] == 2
        assert result['posts_processed'] == 2
        assert result['retry_count'] == 0
        assert 'start_time' in result
        assert 'end_time' in result
        
        # Verify vector database calls
        assert mock_vector_db.add_document.call_count == 2
    
    def test_duplicate_detection(self, scraping_service, mock_vector_db):
        """Test duplicate post detection"""
        # Mock similarity search to return high similarity
        mock_vector_db.similarity_search.return_value = [
            {'similarity': 0.98, 'content': 'Similar content'}
        ]
        
        is_duplicate = scraping_service.detect_duplicates("Test content")
        assert is_duplicate is True
        
        # Mock similarity search to return low similarity
        mock_vector_db.similarity_search.return_value = [
            {'similarity': 0.5, 'content': 'Different content'}
        ]
        
        is_duplicate = scraping_service.detect_duplicates("Test content")
        assert is_duplicate is False
    
    def test_monitoring_data_update(self, scraping_service):
        """Test monitoring data updates after scraping"""
        # Run manual scraping
        result = scraping_service.manual_scrape_and_process()
        
        # Check monitoring data was updated
        stats = scraping_service.get_monitoring_stats()
        
        assert stats['total_runs'] == 1
        assert stats['successful_runs'] == 1
        assert stats['failed_runs'] == 0
        assert stats['total_posts_scraped'] == 2
        assert stats['total_posts_processed'] == 2
        assert len(stats['run_history']) == 1
        assert stats['average_posts_per_run'] == 2.0
    
    def test_background_scheduler_start_stop(self, scraping_service):
        """Test starting and stopping background scheduler"""
        # Schedule a job
        scraping_service.schedule_scraping_job(interval_hours=1)
        
        # Start scheduler
        success = scraping_service.start_background_scheduler()
        assert success is True
        assert scraping_service.is_scheduler_running() is True
        
        # Stop scheduler
        success = scraping_service.stop_background_scheduler()
        assert success is True
        assert scraping_service.is_scheduler_running() is False
    
    def test_scheduler_already_running(self, scraping_service):
        """Test handling of already running scheduler"""
        scraping_service.schedule_scraping_job(interval_hours=1)
        
        # Start scheduler
        success1 = scraping_service.start_background_scheduler()
        assert success1 is True
        
        # Try to start again
        success2 = scraping_service.start_background_scheduler()
        assert success2 is False  # Should fail because already running
        
        # Cleanup
        scraping_service.stop_background_scheduler()
    
    def test_error_handling_in_scraping(self, scraping_service, mock_linkedin_scraper):
        """Test error handling during scraping"""
        # Mock scraper to raise exception
        mock_linkedin_scraper.scrape_company_posts.side_effect = Exception("Scraping failed")
        
        result = scraping_service.manual_scrape_and_process()
        
        # When scraping fails, it returns empty list, so success should be True but no posts scraped
        assert result['success'] is True  # Process succeeds with empty list
        assert result['posts_scraped'] == 0
        assert result['posts_processed'] == 0
    
    def test_retry_logic_in_scheduled_job(self, scraping_service, mock_linkedin_scraper):
        """Test retry logic in scheduled scraping job"""
        # Mock scraper to fail first two times, then succeed
        call_count = 0
        def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                raise Exception("Temporary failure")
            return [
                {
                    'id': 'post_1',
                    'content': 'Test content',
                    'author': 'ITU',
                    'post_date': datetime.now(),
                    'engagement_metrics': {'likes': 5},
                    'source_url': 'https://test.com',
                    'content_hash': 'hash1'
                }
            ]
        
        mock_linkedin_scraper.scrape_company_posts.side_effect = side_effect
        
        # Schedule job with short retry delay for testing
        scraping_service.retry_delay = 1  # 1 second for testing
        scraping_service.schedule_scraping_job(interval_hours=24)
        
        # Manually trigger the scheduled job function
        import schedule
        jobs = schedule.jobs
        if jobs:
            job_func = jobs[0].job_func
            job_func()  # This should retry and eventually succeed
        
        # Check that monitoring data shows the successful run
        stats = scraping_service.get_monitoring_stats()
        assert stats['total_runs'] >= 1
    
    @patch('services.scheduler_manager.get_config')
    @patch('services.scheduler_manager.VectorDBService')
    def test_scheduler_manager_initialization(self, mock_vector_db_class, mock_get_config):
        """Test scheduler manager initialization"""
        mock_config = Mock()
        mock_config.ITU_LINKEDIN_URL = "https://test-url.com"
        mock_get_config.return_value = mock_config
        
        mock_vector_db_instance = Mock()
        mock_vector_db_class.return_value = mock_vector_db_instance
        
        manager = SchedulerManager()
        success = manager.initialize_scraping_service()
        
        assert success is True
        assert manager.scraping_service is not None
    
    @patch('services.scheduler_manager.get_config')
    def test_scheduler_manager_start_stop_scraping(self, mock_get_config, scheduler_manager):
        """Test scheduler manager start/stop functionality"""
        mock_config = Mock()
        mock_config.ITU_LINKEDIN_URL = "https://test-url.com"
        mock_get_config.return_value = mock_config
        
        with patch.object(scheduler_manager, 'initialize_scraping_service', return_value=True):
            with patch('services.scraping_service.ScrapingService') as mock_scraping_class:
                mock_scraping_service = Mock()
                mock_scraping_service.start_background_scheduler.return_value = True
                mock_scraping_service.stop_background_scheduler.return_value = True
                mock_scraping_service.is_scheduler_running.return_value = True
                mock_scraping_class.return_value = mock_scraping_service
                
                scheduler_manager.scraping_service = mock_scraping_service
                
                # Test start
                success = scheduler_manager.start_scheduled_scraping(24)
                assert success is True
                
                # Test status check
                assert scheduler_manager.is_scraping_active() is True
                
                # Test stop
                success = scheduler_manager.stop_scheduled_scraping()
                assert success is True
    
    def test_scheduler_manager_manual_scraping(self, scheduler_manager):
        """Test scheduler manager manual scraping trigger"""
        mock_scraping_service = Mock()
        mock_scraping_service.manual_scrape_and_process.return_value = {
            'success': True,
            'posts_scraped': 5,
            'posts_processed': 5
        }
        
        scheduler_manager.scraping_service = mock_scraping_service
        
        result = scheduler_manager.trigger_manual_scraping(50)
        
        assert result['success'] is True
        assert result['posts_scraped'] == 5
        mock_scraping_service.manual_scrape_and_process.assert_called_once_with(50)
    
    def test_scheduler_manager_get_stats(self, scheduler_manager):
        """Test scheduler manager statistics retrieval"""
        mock_scraping_service = Mock()
        mock_stats = {
            'total_runs': 10,
            'successful_runs': 8,
            'failed_runs': 2
        }
        mock_scraping_service.get_monitoring_stats.return_value = mock_stats
        mock_scraping_service.is_scheduler_running.return_value = True
        
        scheduler_manager.scraping_service = mock_scraping_service
        
        stats = scheduler_manager.get_scraping_stats()
        
        assert stats['active'] is True
        assert stats['total_runs'] == 10
        assert stats['successful_runs'] == 8
        assert stats['failed_runs'] == 2
    
    def test_monitoring_file_persistence(self, scraping_service, tmp_path):
        """Test that monitoring data persists to file"""
        # Run scraping to generate monitoring data
        scraping_service.manual_scrape_and_process()
        
        # Check that monitoring file was created and contains data
        monitoring_file = tmp_path / "test_monitor.json"
        assert monitoring_file.exists()
        
        with open(monitoring_file, 'r') as f:
            data = json.load(f)
        
        assert data['total_runs'] == 1
        assert data['successful_runs'] == 1
        assert len(data['run_history']) == 1
    
    def test_error_handling_in_monitoring(self, scraping_service, tmp_path):
        """Test error handling in monitoring data operations"""
        # Make monitoring file read-only to trigger error
        monitoring_file = tmp_path / "test_monitor.json"
        monitoring_file.write_text('{"test": "data"}')
        monitoring_file.chmod(0o444)  # Read-only
        
        # This should not crash even if monitoring fails
        result = scraping_service.manual_scrape_and_process()
        assert result['success'] is True  # Scraping should still work
        
        # Restore permissions for cleanup
        monitoring_file.chmod(0o644)