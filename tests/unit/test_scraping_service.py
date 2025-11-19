"""
Unit tests for Scraping Service
Tests scraping service functionality with mocked dependencies
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from services.scraping_service import ScrapingService


class TestScrapingService:
    """Test cases for ScrapingService class"""
    
    @pytest.fixture
    def mock_vector_db(self):
        """Mock vector database service"""
        mock_db = Mock()
        mock_db.add_document.return_value = "doc_123"
        mock_db.similarity_search.return_value = []
        return mock_db
    
    @pytest.fixture
    def scraping_service(self, mock_vector_db):
        """Create scraping service instance for testing"""
        itu_url = "https://linkedin.com/company/itu"
        return ScrapingService(mock_vector_db, itu_url)
    
    @pytest.fixture
    def sample_posts(self):
        """Sample scraped posts data"""
        return [
            {
                'id': 'post_123',
                'content': 'This is a test post about telecommunications technology',
                'author': 'ITU Official',
                'post_date': datetime(2024, 1, 15, 10, 30, 0),
                'engagement_metrics': {'likes': 42, 'comments': 5, 'shares': 3},
                'source_url': 'https://linkedin.com/company/itu',
                'content_hash': 'a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6'
            },
            {
                'id': 'post_456',
                'content': 'Another post about digital transformation and innovation',
                'author': 'ITU Tech Team',
                'post_date': datetime(2024, 1, 15, 8, 15, 0),
                'engagement_metrics': {'likes': 28, 'comments': 2, 'shares': 1},
                'source_url': 'https://linkedin.com/company/itu',
                'content_hash': 'b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7'
            }
        ]
    
    @patch('services.scraping_service.LinkedInScraper')
    def test_scrape_itu_posts_success(self, mock_scraper_class, scraping_service, sample_posts):
        """Test successful ITU posts scraping"""
        # Setup mock scraper
        mock_scraper = Mock()
        mock_scraper.scrape_company_posts.return_value = sample_posts
        scraping_service.scraper = mock_scraper
        
        result = scraping_service.scrape_itu_posts(max_posts=50)
        
        assert result == sample_posts
        mock_scraper.scrape_company_posts.assert_called_once_with(
            "https://linkedin.com/company/itu", 50
        )
    
    @patch('services.scraping_service.LinkedInScraper')
    def test_scrape_itu_posts_error(self, mock_scraper_class, scraping_service):
        """Test scraping with error"""
        # Setup mock scraper to raise exception
        mock_scraper = Mock()
        mock_scraper.scrape_company_posts.side_effect = Exception("Scraping failed")
        scraping_service.scraper = mock_scraper
        
        result = scraping_service.scrape_itu_posts()
        
        assert result == []
    
    def test_process_scraped_content_success(self, scraping_service, sample_posts, mock_vector_db):
        """Test successful processing of scraped content"""
        # Mock scraper validation
        scraping_service.scraper.validate_scraped_data = Mock(return_value=True)
        
        result = scraping_service.process_scraped_content(sample_posts)
        
        assert result is True
        assert mock_vector_db.add_document.call_count == 2
        
        # Check that documents were added with correct content and metadata
        calls = mock_vector_db.add_document.call_args_list
        assert calls[0][0][0] == sample_posts[0]['content']  # First post content
        assert calls[1][0][0] == sample_posts[1]['content']  # Second post content
        
        # Check metadata structure
        metadata = calls[0][0][1]
        assert metadata['source'] == 'linkedin_itu'
        assert metadata['author'] == 'ITU Official'
        assert 'scraped_at' in metadata
    
    def test_process_scraped_content_empty_posts(self, scraping_service):
        """Test processing with empty posts list"""
        result = scraping_service.process_scraped_content([])
        
        assert result is False
    
    def test_process_scraped_content_invalid_data(self, scraping_service, sample_posts, mock_vector_db):
        """Test processing with invalid post data"""
        # Mock scraper validation to return False
        scraping_service.scraper.validate_scraped_data = Mock(return_value=False)
        
        result = scraping_service.process_scraped_content(sample_posts)
        
        assert result is False
        mock_vector_db.add_document.assert_not_called()
    
    def test_process_scraped_content_with_duplicates(self, scraping_service, sample_posts, mock_vector_db):
        """Test processing with duplicate detection"""
        # Mock scraper validation
        scraping_service.scraper.validate_scraped_data = Mock(return_value=True)
        
        # Mock duplicate detection to return True for first post
        scraping_service.detect_duplicates = Mock(side_effect=[True, False])
        
        result = scraping_service.process_scraped_content(sample_posts)
        
        assert result is True
        # Only second post should be added (first is duplicate)
        assert mock_vector_db.add_document.call_count == 1
        
        # Check that second post was added
        call_args = mock_vector_db.add_document.call_args_list[0]
        assert call_args[0][0] == sample_posts[1]['content']
    
    def test_detect_duplicates_found(self, scraping_service, mock_vector_db):
        """Test duplicate detection when duplicate is found"""
        # Mock similarity search to return high similarity result
        mock_vector_db.similarity_search.return_value = [
            {'similarity': 0.98, 'content': 'Similar content'}
        ]
        
        result = scraping_service.detect_duplicates("Test content")
        
        assert result is True
        mock_vector_db.similarity_search.assert_called_once()
    
    def test_detect_duplicates_not_found(self, scraping_service, mock_vector_db):
        """Test duplicate detection when no duplicate is found"""
        # Mock similarity search to return low similarity result
        mock_vector_db.similarity_search.return_value = [
            {'similarity': 0.5, 'content': 'Different content'}
        ]
        
        result = scraping_service.detect_duplicates("Test content")
        
        assert result is False
    
    def test_detect_duplicates_no_results(self, scraping_service, mock_vector_db):
        """Test duplicate detection with no similar results"""
        mock_vector_db.similarity_search.return_value = []
        
        result = scraping_service.detect_duplicates("Test content")
        
        assert result is False
    
    def test_detect_duplicates_error(self, scraping_service, mock_vector_db):
        """Test duplicate detection with error"""
        mock_vector_db.similarity_search.side_effect = Exception("DB error")
        
        result = scraping_service.detect_duplicates("Test content")
        
        # Should return False on error to avoid losing content
        assert result is False
    
    @patch('services.scraping_service.schedule')
    def test_schedule_scraping_job(self, mock_schedule, scraping_service):
        """Test scheduling of scraping job"""
        mock_schedule.every.return_value.hours.do = Mock()
        
        scraping_service.schedule_scraping_job(interval_hours=12)
        
        mock_schedule.every.assert_called_once_with(12)
        mock_schedule.every.return_value.hours.do.assert_called_once()
    
    @patch('services.scraping_service.time.sleep')
    @patch('services.scraping_service.schedule')
    def test_run_scheduler(self, mock_schedule, mock_sleep, scraping_service):
        """Test running the scheduler"""
        # Mock schedule.run_pending to raise KeyboardInterrupt after first call
        mock_schedule.run_pending.side_effect = [None, KeyboardInterrupt()]
        
        scraping_service.run_scheduler()
        
        assert mock_schedule.run_pending.call_count == 2
        mock_sleep.assert_called_with(60)
    
    @patch('services.scraping_service.time.sleep')
    @patch('services.scraping_service.schedule')
    def test_run_scheduler_with_error(self, mock_schedule, mock_sleep, scraping_service):
        """Test scheduler with error handling"""
        # Mock schedule.run_pending to raise exception then KeyboardInterrupt
        mock_schedule.run_pending.side_effect = [
            Exception("Scheduler error"),
            KeyboardInterrupt()
        ]
        
        scraping_service.run_scheduler()
        
        # Should sleep for 5 minutes (300 seconds) on error
        mock_sleep.assert_any_call(300)
    
    def test_manual_scrape_and_process_success(self, scraping_service, sample_posts):
        """Test manual scraping and processing"""
        # Mock scraping and processing methods
        scraping_service.scrape_itu_posts = Mock(return_value=sample_posts)
        scraping_service.process_scraped_content = Mock(return_value=True)
        scraping_service.scraper.validate_scraped_data = Mock(return_value=True)
        
        result = scraping_service.manual_scrape_and_process(max_posts=25)
        
        assert result['success'] is True
        assert result['posts_scraped'] == 2
        assert result['posts_processed'] == 2
        assert 'duration_seconds' in result
        assert 'start_time' in result
        assert 'end_time' in result
        
        scraping_service.scrape_itu_posts.assert_called_once_with(25)
        scraping_service.process_scraped_content.assert_called_once_with(sample_posts)
    
    def test_manual_scrape_and_process_no_posts(self, scraping_service):
        """Test manual scraping with no posts found"""
        scraping_service.scrape_itu_posts = Mock(return_value=[])
        
        result = scraping_service.manual_scrape_and_process()
        
        assert result['success'] is False
        assert result['posts_scraped'] == 0
        assert result['posts_processed'] == 0
    
    def test_manual_scrape_and_process_error(self, scraping_service):
        """Test manual scraping with error"""
        scraping_service.scrape_itu_posts = Mock(side_effect=Exception("Scraping error"))
        
        result = scraping_service.manual_scrape_and_process()
        
        assert result['success'] is False
        assert 'error' in result
        assert result['posts_scraped'] == 0
        assert result['posts_processed'] == 0
    
    def test_initialization(self, mock_vector_db):
        """Test scraping service initialization"""
        itu_url = "https://linkedin.com/company/itu"
        service = ScrapingService(mock_vector_db, itu_url)
        
        assert service.vector_db == mock_vector_db
        assert service.itu_url == itu_url
        assert service.scraper is not None
        assert service.logger is not None