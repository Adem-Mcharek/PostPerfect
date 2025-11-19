"""
End-to-end tests for scraping and vector database integration workflow.

Tests the complete pipeline from LinkedIn scraping through content processing
to vector database indexing and RAG integration.
"""

import pytest
import json
import time
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta

from services.scraping_service import ScrapingService
from services.vector_db import VectorDBService
from integrations.linkedin_scraper import LinkedInScraper
from models.data_models import ScrapedPost
from config import TestingConfig


class TestScrapingWorkflow:
    """End-to-end tests for scraping and vector database integration."""
    
    @pytest.fixture
    def sample_scraped_posts(self):
        """Sample scraped posts for testing."""
        return [
            {
                "id": "itu_post_1",
                "content": "ITU announces new standards for 5G network deployment across developing nations.",
                "author": "ITU Official",
                "post_date": datetime.now() - timedelta(days=1),
                "url": "https://linkedin.com/company/itu/posts/123",
                "engagement": {"likes": 150, "comments": 25, "shares": 30}
            },
            {
                "id": "itu_post_2", 
                "content": "Digital inclusion remains a priority as we work towards connecting the unconnected globally.",
                "author": "ITU Director",
                "post_date": datetime.now() - timedelta(days=2),
                "url": "https://linkedin.com/company/itu/posts/124",
                "engagement": {"likes": 200, "comments": 40, "shares": 50}
            },
            {
                "id": "itu_post_3",
                "content": "Sustainable technology development is key to achieving UN SDGs in the digital age.",
                "author": "ITU Research",
                "post_date": datetime.now() - timedelta(days=3),
                "url": "https://linkedin.com/company/itu/posts/125",
                "engagement": {"likes": 180, "comments": 35, "shares": 25}
            }
        ]
    
    @pytest.fixture
    def mock_linkedin_scraper(self, sample_scraped_posts):
        """Mock LinkedIn scraper with sample data."""
        with patch('services.scraping_service.LinkedInScraper') as mock_scraper:
            mock_instance = MagicMock()
            mock_instance.scrape_company_posts.return_value = sample_scraped_posts
            mock_instance.is_healthy.return_value = True
            mock_scraper.return_value = mock_instance
            yield mock_instance
    
    @pytest.fixture
    def mock_vector_db(self):
        """Mock vector database service."""
        with patch('services.scraping_service.VectorDBService') as mock_vdb:
            mock_instance = MagicMock()
            mock_instance.add_document.return_value = "doc_id_123"
            mock_instance.similarity_search.return_value = []
            mock_instance.collection_exists.return_value = True
            mock_vdb.return_value = mock_instance
            yield mock_instance
    
    def test_complete_scraping_workflow(self, mock_linkedin_scraper, mock_vector_db, sample_scraped_posts):
        """Test complete scraping workflow from LinkedIn to vector database."""
        # Initialize scraping service
        scraping_service = ScrapingService(
            linkedin_scraper=mock_linkedin_scraper,
            vector_db_service=mock_vector_db
        )
        
        # Execute scraping workflow
        result = scraping_service.scrape_and_process_posts()
        
        # Verify scraping was successful
        assert result['success'] is True
        assert result['posts_scraped'] == 3
        assert result['posts_processed'] == 3
        
        # Verify LinkedIn scraper was called
        mock_linkedin_scraper.scrape_company_posts.assert_called_once()
        
        # Verify vector database operations
        assert mock_vector_db.add_document.call_count == 3
        
        # Verify each post was added to vector database
        for call_args in mock_vector_db.add_document.call_args_list:
            content, metadata = call_args[0]
            assert len(content) > 0
            assert 'source' in metadata
            assert 'post_date' in metadata
            assert 'author' in metadata
    
    def test_scraping_workflow_with_duplicates(self, mock_linkedin_scraper, mock_vector_db, sample_scraped_posts):
        """Test scraping workflow handles duplicate posts correctly."""
        # Setup vector database to return existing posts (simulating duplicates)
        mock_vector_db.similarity_search.side_effect = [
            [{"id": "existing_doc", "content": sample_scraped_posts[0]["content"]}],  # Duplicate found
            [],  # No duplicate
            []   # No duplicate
        ]
        
        scraping_service = ScrapingService(
            linkedin_scraper=mock_linkedin_scraper,
            vector_db_service=mock_vector_db
        )
        
        # Execute scraping workflow
        result = scraping_service.scrape_and_process_posts()
        
        # Verify duplicate handling
        assert result['success'] is True
        assert result['posts_scraped'] == 3
        assert result['posts_processed'] == 2  # One duplicate skipped
        assert result['duplicates_skipped'] == 1
        
        # Verify only non-duplicate posts were added
        assert mock_vector_db.add_document.call_count == 2
    
    def test_scraping_workflow_error_handling(self, mock_vector_db):
        """Test scraping workflow handles LinkedIn scraping errors."""
        # Setup LinkedIn scraper to raise error
        with patch('services.scraping_service.LinkedInScraper') as mock_scraper:
            mock_instance = MagicMock()
            mock_instance.scrape_company_posts.side_effect = Exception("LinkedIn rate limit exceeded")
            mock_scraper.return_value = mock_instance
            
            scraping_service = ScrapingService(
                linkedin_scraper=mock_instance,
                vector_db_service=mock_vector_db
            )
            
            # Execute scraping workflow
            result = scraping_service.scrape_and_process_posts()
            
            # Verify error handling
            assert result['success'] is False
            assert 'error' in result
            assert 'LinkedIn rate limit exceeded' in result['error']
            
            # Verify no posts were processed
            mock_vector_db.add_document.assert_not_called()
    
    def test_scraping_workflow_vector_db_error(self, mock_linkedin_scraper, sample_scraped_posts):
        """Test scraping workflow handles vector database errors."""
        # Setup vector database to raise error
        with patch('services.scraping_service.VectorDBService') as mock_vdb:
            mock_instance = MagicMock()
            mock_instance.add_document.side_effect = Exception("Vector DB connection failed")
            mock_vdb.return_value = mock_instance
            
            scraping_service = ScrapingService(
                linkedin_scraper=mock_linkedin_scraper,
                vector_db_service=mock_instance
            )
            
            # Execute scraping workflow
            result = scraping_service.scrape_and_process_posts()
            
            # Verify error handling
            assert result['success'] is False
            assert 'error' in result
            assert 'Vector DB connection failed' in result['error']
    
    def test_scheduled_scraping_workflow(self, mock_linkedin_scraper, mock_vector_db):
        """Test scheduled scraping workflow execution."""
        from services.scheduler_manager import SchedulerManager
        
        with patch('services.scheduler_manager.ScrapingService') as mock_scraping:
            # Setup mock scraping service
            mock_scraping_instance = MagicMock()
            mock_scraping_instance.scrape_and_process_posts.return_value = {
                'success': True,
                'posts_scraped': 5,
                'posts_processed': 4,
                'duplicates_skipped': 1
            }
            mock_scraping.return_value = mock_scraping_instance
            
            # Initialize scheduler
            scheduler = SchedulerManager()
            
            # Execute scheduled scraping job
            result = scheduler.run_scraping_job()
            
            # Verify scheduled job execution
            assert result['success'] is True
            assert result['posts_scraped'] == 5
            assert result['posts_processed'] == 4
            
            # Verify scraping service was called
            mock_scraping_instance.scrape_and_process_posts.assert_called_once()
    
    def test_scraping_content_processing_workflow(self, mock_linkedin_scraper, mock_vector_db, sample_scraped_posts):
        """Test content processing and metadata extraction workflow."""
        scraping_service = ScrapingService(
            linkedin_scraper=mock_linkedin_scraper,
            vector_db_service=mock_vector_db
        )
        
        # Execute scraping workflow
        result = scraping_service.scrape_and_process_posts()
        
        # Verify content processing
        assert result['success'] is True
        
        # Examine the processed content sent to vector database
        add_document_calls = mock_vector_db.add_document.call_args_list
        
        for i, call_args in enumerate(add_document_calls):
            content, metadata = call_args[0]
            original_post = sample_scraped_posts[i]
            
            # Verify content processing
            assert content == original_post['content']
            
            # Verify metadata extraction
            assert metadata['source'] == 'itu_linkedin'
            assert metadata['author'] == original_post['author']
            assert metadata['post_url'] == original_post['url']
            assert metadata['post_date'] == original_post['post_date'].isoformat()
            assert metadata['engagement_likes'] == original_post['engagement']['likes']
    
    def test_scraping_rag_integration_workflow(self, mock_linkedin_scraper, mock_vector_db, sample_scraped_posts):
        """Test integration between scraped content and RAG system."""
        # Setup vector database to return scraped content for similarity search
        mock_vector_db.similarity_search.return_value = [
            {
                "id": "scraped_doc_1",
                "content": sample_scraped_posts[0]['content'],
                "metadata": {
                    "source": "itu_linkedin",
                    "author": sample_scraped_posts[0]['author']
                }
            }
        ]
        
        scraping_service = ScrapingService(
            linkedin_scraper=mock_linkedin_scraper,
            vector_db_service=mock_vector_db
        )
        
        # Execute scraping workflow
        scraping_result = scraping_service.scrape_and_process_posts()
        assert scraping_result['success'] is True
        
        # Test RAG retrieval of scraped content
        rag_results = mock_vector_db.similarity_search("5G network deployment", k=5)
        
        # Verify scraped content is available for RAG
        assert len(rag_results) == 1
        assert "5G network deployment" in rag_results[0]['content']
        assert rag_results[0]['metadata']['source'] == 'itu_linkedin'
    
    def test_scraping_workflow_content_filtering(self, mock_vector_db, sample_scraped_posts):
        """Test content filtering during scraping workflow."""
        # Add posts with different content quality
        filtered_posts = sample_scraped_posts + [
            {
                "id": "low_quality_post",
                "content": "👍",  # Very short content
                "author": "ITU",
                "post_date": datetime.now(),
                "url": "https://linkedin.com/company/itu/posts/126",
                "engagement": {"likes": 5, "comments": 0, "shares": 0}
            }
        ]
        
        with patch('services.scraping_service.LinkedInScraper') as mock_scraper:
            mock_instance = MagicMock()
            mock_instance.scrape_company_posts.return_value = filtered_posts
            mock_scraper.return_value = mock_instance
            
            scraping_service = ScrapingService(
                linkedin_scraper=mock_instance,
                vector_db_service=mock_vector_db,
                min_content_length=20  # Filter out very short posts
            )
            
            # Execute scraping workflow
            result = scraping_service.scrape_and_process_posts()
            
            # Verify content filtering
            assert result['success'] is True
            assert result['posts_scraped'] == 4
            assert result['posts_processed'] == 3  # One filtered out
            assert result['posts_filtered'] == 1
            
            # Verify only quality posts were added to vector database
            assert mock_vector_db.add_document.call_count == 3
    
    @pytest.mark.performance
    def test_scraping_workflow_performance(self, mock_vector_db):
        """Test scraping workflow performance with large datasets."""
        # Create large dataset of posts
        large_dataset = []
        for i in range(100):
            large_dataset.append({
                "id": f"itu_post_{i}",
                "content": f"ITU post content number {i} about technology and innovation.",
                "author": f"ITU Author {i % 10}",
                "post_date": datetime.now() - timedelta(days=i),
                "url": f"https://linkedin.com/company/itu/posts/{i}",
                "engagement": {"likes": i * 2, "comments": i, "shares": i // 2}
            })
        
        with patch('services.scraping_service.LinkedInScraper') as mock_scraper:
            mock_instance = MagicMock()
            mock_instance.scrape_company_posts.return_value = large_dataset
            mock_scraper.return_value = mock_instance
            
            scraping_service = ScrapingService(
                linkedin_scraper=mock_instance,
                vector_db_service=mock_vector_db
            )
            
            # Measure scraping performance
            start_time = time.time()
            result = scraping_service.scrape_and_process_posts()
            end_time = time.time()
            
            processing_time = end_time - start_time
            
            # Verify performance and results
            assert result['success'] is True
            assert result['posts_processed'] == 100
            assert processing_time < 10.0  # Should complete within 10 seconds
            assert mock_vector_db.add_document.call_count == 100
    
    def test_scraping_workflow_monitoring(self, mock_linkedin_scraper, mock_vector_db, sample_scraped_posts):
        """Test scraping workflow monitoring and logging."""
        scraping_service = ScrapingService(
            linkedin_scraper=mock_linkedin_scraper,
            vector_db_service=mock_vector_db
        )
        
        with patch('services.scraping_service.logging') as mock_logging:
            # Execute scraping workflow
            result = scraping_service.scrape_and_process_posts()
            
            # Verify monitoring and logging
            assert result['success'] is True
            
            # Check that appropriate log messages were generated
            mock_logging.getLogger().info.assert_called()
            
            # Verify monitoring data is included in result
            assert 'execution_time' in result
            assert 'timestamp' in result
            assert result['posts_scraped'] == 3
            assert result['posts_processed'] == 3
    
    def test_scraping_workflow_recovery(self, mock_vector_db, sample_scraped_posts):
        """Test scraping workflow recovery from partial failures."""
        # Setup LinkedIn scraper to fail on some posts
        with patch('services.scraping_service.LinkedInScraper') as mock_scraper:
            mock_instance = MagicMock()
            
            # Return posts but simulate processing errors for some
            mock_instance.scrape_company_posts.return_value = sample_scraped_posts
            mock_scraper.return_value = mock_instance
            
            # Setup vector database to fail on second post
            def mock_add_document(content, metadata):
                if "Digital inclusion" in content:
                    raise Exception("Temporary vector DB error")
                return "doc_id_123"
            
            mock_vector_db.add_document.side_effect = mock_add_document
            
            scraping_service = ScrapingService(
                linkedin_scraper=mock_instance,
                vector_db_service=mock_vector_db
            )
            
            # Execute scraping workflow
            result = scraping_service.scrape_and_process_posts()
            
            # Verify partial success and recovery
            assert result['success'] is True  # Overall success despite partial failures
            assert result['posts_scraped'] == 3
            assert result['posts_processed'] == 2  # One failed
            assert result['processing_errors'] == 1
            
            # Verify successful posts were still processed
            assert mock_vector_db.add_document.call_count == 3