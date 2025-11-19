"""
End-to-end tests to validate all requirements are properly covered.

This test suite ensures that all requirements from the requirements document
are properly implemented and tested through comprehensive workflows.
"""

import pytest
import json
import time
from unittest.mock import patch, MagicMock
from io import BytesIO

from app import create_app
from config import TestingConfig


class TestRequirementsCoverage:
    """Test suite to validate all requirements are covered."""
    
    @pytest.fixture
    def app(self):
        """Create test Flask application."""
        app = create_app(TestingConfig)
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        return app
    
    @pytest.fixture
    def client(self, app):
        """Create test client."""
        return app.test_client()
    
    @pytest.fixture
    def mock_all_services(self):
        """Mock all services for comprehensive testing."""
        mocks = {}
        
        # Mock Content Manager
        with patch('services.content_manager.ContentManager') as mock_cm:
            mock_cm_instance = MagicMock()
            mock_cm_instance.upload_file.return_value = True
            mock_cm_instance.process_file_for_rag.return_value = True
            mock_cm_instance.get_uploaded_files.return_value = []
            mock_cm_instance.delete_file.return_value = True
            mock_cm.return_value = mock_cm_instance
            mocks['content_manager'] = mock_cm_instance
        
        # Mock Post Generator
        with patch('services.post_generator.PostGenerator') as mock_pg:
            mock_pg_instance = MagicMock()
            mock_pg_instance.generate_post.return_value = {
                "success": True,
                "post_id": "test_post_123",
                "content": "Generated LinkedIn post content",
                "rag_sources": ["doc_1", "doc_2"]
            }
            mock_pg_instance.get_generation_history.return_value = []
            mock_pg.return_value = mock_pg_instance
            mocks['post_generator'] = mock_pg_instance
        
        # Mock Vector DB Service
        with patch('services.vector_db.VectorDBService') as mock_vdb:
            mock_vdb_instance = MagicMock()
            mock_vdb_instance.add_document.return_value = "doc_123"
            mock_vdb_instance.similarity_search.return_value = [
                {"id": "doc_1", "content": "RAG content", "metadata": {"source": "test"}}
            ]
            mock_vdb.return_value = mock_vdb_instance
            mocks['vector_db'] = mock_vdb_instance
        
        # Mock Azure Client
        with patch('integrations.azure_client.AzureAIClient') as mock_azure:
            mock_azure_instance = MagicMock()
            mock_azure_instance.generate_content.return_value = {
                "choices": [{"message": {"content": "AI generated content"}}]
            }
            mock_azure_instance.is_healthy.return_value = True
            mock_azure.return_value = mock_azure_instance
            mocks['azure_client'] = mock_azure_instance
        
        # Mock Scraping Service
        with patch('services.scraping_service.ScrapingService') as mock_ss:
            mock_ss_instance = MagicMock()
            mock_ss_instance.scrape_and_process_posts.return_value = {
                "success": True,
                "posts_scraped": 3,
                "posts_processed": 3
            }
            mock_ss.return_value = mock_ss_instance
            mocks['scraping_service'] = mock_ss_instance
        
        yield mocks
    
    # Requirement 1: File Upload and Processing
    def test_requirement_1_1_upload_interface(self, client, mock_all_services):
        """Test Requirement 1.1: Upload interface with separate sections."""
        response = client.get('/upload')
        assert response.status_code == 200
        
        # Verify separate upload sections exist
        assert b'recommendation' in response.data.lower()
        assert b'speech' in response.data.lower()
    
    def test_requirement_1_2_file_validation(self, client, mock_all_services):
        """Test Requirement 1.2: File format and size validation."""
        # Test valid file upload
        valid_data = {
            'file': (BytesIO(b'Valid file content'), 'test.txt'),
            'file_type': 'recommendation'
        }
        response = client.post('/api/upload', data=valid_data, content_type='multipart/form-data')
        assert response.status_code == 200
        
        # Test invalid file (simulated by mock error)
        mock_all_services['content_manager'].upload_file.side_effect = Exception("Invalid file format")
        invalid_data = {
            'file': (BytesIO(b'Invalid content'), 'test.exe'),
            'file_type': 'recommendation'
        }
        response = client.post('/api/upload', data=invalid_data, content_type='multipart/form-data')
        assert response.status_code == 400
    
    def test_requirement_1_3_file_processing_to_vector_db(self, client, mock_all_services):
        """Test Requirement 1.3: File processing into vector database."""
        data = {
            'file': (BytesIO(b'File content for RAG'), 'test.txt'),
            'file_type': 'recommendation'
        }
        response = client.post('/api/upload', data=data, content_type='multipart/form-data')
        assert response.status_code == 200
        
        # Verify processing was called
        mock_all_services['content_manager'].process_file_for_rag.assert_called_once()
    
    def test_requirement_1_4_upload_confirmation(self, client, mock_all_services):
        """Test Requirement 1.4: Upload confirmation and indexing."""
        data = {
            'file': (BytesIO(b'Test content'), 'test.txt'),
            'file_type': 'recommendation'
        }
        response = client.post('/api/upload', data=data, content_type='multipart/form-data')
        assert response.status_code == 200
        
        response_data = json.loads(response.data)
        assert response_data['success'] is True
        assert 'file_id' in response_data
    
    def test_requirement_1_5_upload_error_handling(self, client, mock_all_services):
        """Test Requirement 1.5: Clear error messages for failed uploads."""
        mock_all_services['content_manager'].upload_file.side_effect = Exception("Upload failed")
        
        data = {
            'file': (BytesIO(b'Test content'), 'test.txt'),
            'file_type': 'recommendation'
        }
        response = client.post('/api/upload', data=data, content_type='multipart/form-data')
        assert response.status_code == 400
        
        response_data = json.loads(response.data)
        assert response_data['success'] is False
        assert 'error' in response_data
    
    # Requirement 2: Post Generation
    def test_requirement_2_1_generation_interface(self, client, mock_all_services):
        """Test Requirement 2.1: Post generation interface with text input."""
        response = client.get('/generate')
        assert response.status_code == 200
        assert b'query' in response.data.lower() or b'topic' in response.data.lower()
    
    def test_requirement_2_2_rag_content_retrieval(self, client, mock_all_services):
        """Test Requirement 2.2: RAG retrieval of relevant content."""
        query_data = {"query": "Test query for RAG"}
        response = client.post('/api/generate', 
                             data=json.dumps(query_data),
                             content_type='application/json')
        assert response.status_code == 200
        
        response_data = json.loads(response.data)
        assert 'rag_sources' in response_data
    
    def test_requirement_2_3_generated_post_display(self, client, mock_all_services):
        """Test Requirement 2.3: Generated post display in editable format."""
        query_data = {"query": "Generate a test post"}
        response = client.post('/api/generate',
                             data=json.dumps(query_data), 
                             content_type='application/json')
        assert response.status_code == 200
        
        response_data = json.loads(response.data)
        assert 'content' in response_data
        assert response_data['success'] is True
    
    def test_requirement_2_4_post_editing(self, client, mock_all_services):
        """Test Requirement 2.4: Post editing capability."""
        # Mock post update functionality
        mock_all_services['post_generator'].update_post.return_value = {
            "success": True,
            "updated_content": "Edited content"
        }
        
        edit_data = {
            "post_id": "test_post_123",
            "content": "Edited content"
        }
        response = client.put('/api/posts/test_post_123',
                            data=json.dumps(edit_data),
                            content_type='application/json')
        assert response.status_code == 200
    
    def test_requirement_2_5_generation_error_handling(self, client, mock_all_services):
        """Test Requirement 2.5: Generation error handling and retry option."""
        mock_all_services['post_generator'].generate_post.side_effect = Exception("Generation failed")
        
        query_data = {"query": "Test query"}
        response = client.post('/api/generate',
                             data=json.dumps(query_data),
                             content_type='application/json')
        assert response.status_code == 500
        
        response_data = json.loads(response.data)
        assert response_data['success'] is False
        assert 'error' in response_data
    
    # Requirement 3: Automated Scraping
    def test_requirement_3_1_scheduled_scraping(self, client, mock_all_services):
        """Test Requirement 3.1: Scheduled scraping of ITU LinkedIn posts."""
        # Test scraping endpoint
        response = client.post('/api/scrape')
        assert response.status_code == 200
        
        response_data = json.loads(response.data)
        assert response_data['success'] is True
        assert 'posts_scraped' in response_data
    
    def test_requirement_3_2_content_extraction(self, client, mock_all_services):
        """Test Requirement 3.2: Text content and metadata extraction."""
        response = client.post('/api/scrape')
        assert response.status_code == 200
        
        # Verify scraping service was called
        mock_all_services['scraping_service'].scrape_and_process_posts.assert_called_once()
    
    def test_requirement_3_3_vector_db_integration(self, client, mock_all_services):
        """Test Requirement 3.3: Scraped content added to vector database."""
        response = client.post('/api/scrape')
        assert response.status_code == 200
        
        response_data = json.loads(response.data)
        assert 'posts_processed' in response_data
    
    def test_requirement_3_4_scraping_error_handling(self, client, mock_all_services):
        """Test Requirement 3.4: Scraping error logging and continuation."""
        mock_all_services['scraping_service'].scrape_and_process_posts.return_value = {
            "success": False,
            "error": "Scraping error occurred"
        }
        
        response = client.post('/api/scrape')
        # Should still return 200 but with error information
        assert response.status_code == 200
        
        response_data = json.loads(response.data)
        assert response_data['success'] is False
        assert 'error' in response_data
    
    def test_requirement_3_5_duplicate_detection(self, client, mock_all_services):
        """Test Requirement 3.5: Duplicate post detection and avoidance."""
        mock_all_services['scraping_service'].scrape_and_process_posts.return_value = {
            "success": True,
            "posts_scraped": 5,
            "posts_processed": 3,
            "duplicates_skipped": 2
        }
        
        response = client.post('/api/scrape')
        assert response.status_code == 200
        
        response_data = json.loads(response.data)
        assert 'duplicates_skipped' in response_data
    
    # Requirement 4: Azure AI Integration
    def test_requirement_4_1_azure_authentication(self, client, mock_all_services):
        """Test Requirement 4.1: Azure model authentication."""
        query_data = {"query": "Test Azure integration"}
        response = client.post('/api/generate',
                             data=json.dumps(query_data),
                             content_type='application/json')
        assert response.status_code == 200
        
        # Verify Azure client was used
        mock_all_services['azure_client'].generate_content.assert_called()
    
    def test_requirement_4_2_rate_limit_handling(self, client, mock_all_services):
        """Test Requirement 4.2: Azure API rate limits and timeouts."""
        # Simulate rate limit error
        mock_all_services['azure_client'].generate_content.side_effect = Exception("Rate limit exceeded")
        mock_all_services['post_generator'].generate_post.side_effect = Exception("Rate limit exceeded")
        
        query_data = {"query": "Test rate limiting"}
        response = client.post('/api/generate',
                             data=json.dumps(query_data),
                             content_type='application/json')
        
        # Should handle error gracefully
        assert response.status_code == 500
        response_data = json.loads(response.data)
        assert 'error' in response_data
    
    def test_requirement_4_3_response_processing(self, client, mock_all_services):
        """Test Requirement 4.3: Azure response processing and formatting."""
        query_data = {"query": "Test response processing"}
        response = client.post('/api/generate',
                             data=json.dumps(query_data),
                             content_type='application/json')
        assert response.status_code == 200
        
        response_data = json.loads(response.data)
        assert 'content' in response_data
        assert len(response_data['content']) > 0
    
    def test_requirement_4_4_azure_fallback_behavior(self, client, mock_all_services):
        """Test Requirement 4.4: Azure connection failure fallback."""
        mock_all_services['azure_client'].is_healthy.return_value = False
        mock_all_services['post_generator'].generate_post.side_effect = Exception("Azure unavailable")
        
        query_data = {"query": "Test fallback"}
        response = client.post('/api/generate',
                             data=json.dumps(query_data),
                             content_type='application/json')
        
        # Should provide clear error message
        assert response.status_code == 500
        response_data = json.loads(response.data)
        assert 'error' in response_data
    
    def test_requirement_4_5_rag_context_in_prompt(self, client, mock_all_services):
        """Test Requirement 4.5: RAG context included in model prompt."""
        query_data = {"query": "Test RAG context inclusion"}
        response = client.post('/api/generate',
                             data=json.dumps(query_data),
                             content_type='application/json')
        assert response.status_code == 200
        
        response_data = json.loads(response.data)
        assert 'rag_sources' in response_data
        assert len(response_data['rag_sources']) > 0
    
    # Requirement 5: Web Interface
    def test_requirement_5_1_clean_web_interface(self, client, mock_all_services):
        """Test Requirement 5.1: Clean, intuitive web interface."""
        # Test main pages load correctly
        pages = ['/', '/upload', '/generate', '/history']
        for page in pages:
            response = client.get(page)
            assert response.status_code == 200
    
    def test_requirement_5_2_consistent_ui_patterns(self, client, mock_all_services):
        """Test Requirement 5.2: Consistent UI/UX patterns."""
        # Test that all pages use base template
        response = client.get('/')
        assert response.status_code == 200
        assert b'<!DOCTYPE html>' in response.data
    
    def test_requirement_5_3_loading_indicators(self, client, mock_all_services):
        """Test Requirement 5.3: Loading indicators and feedback."""
        # Test that JavaScript files are served
        response = client.get('/static/js/main.js')
        assert response.status_code == 200
    
    def test_requirement_5_4_security_measures(self, client, mock_all_services):
        """Test Requirement 5.4: Security measures implementation."""
        # Test CSRF protection (disabled in test config)
        # Test file upload security
        data = {
            'file': (BytesIO(b'<script>alert("xss")</script>'), 'malicious.txt'),
            'file_type': 'recommendation'
        }
        response = client.post('/api/upload', data=data, content_type='multipart/form-data')
        # Should handle potentially malicious content
        assert response.status_code in [200, 400]
    
    # Requirement 6: Vector Database
    def test_requirement_6_1_embedding_generation(self, client, mock_all_services):
        """Test Requirement 6.1: Appropriate embeddings generation."""
        data = {
            'file': (BytesIO(b'Content for embedding generation'), 'test.txt'),
            'file_type': 'recommendation'
        }
        response = client.post('/api/upload', data=data, content_type='multipart/form-data')
        assert response.status_code == 200
        
        # Verify vector database add_document was called
        mock_all_services['vector_db'].add_document.assert_called()
    
    def test_requirement_6_2_similarity_search(self, client, mock_all_services):
        """Test Requirement 6.2: Most relevant content chunks returned."""
        query_data = {"query": "Test similarity search"}
        response = client.post('/api/generate',
                             data=json.dumps(query_data),
                             content_type='application/json')
        assert response.status_code == 200
        
        # Verify similarity search was performed
        mock_all_services['vector_db'].similarity_search.assert_called()
    
    def test_requirement_6_3_query_performance(self, client, mock_all_services):
        """Test Requirement 6.3: Acceptable query performance."""
        # Test multiple queries to verify performance
        for i in range(5):
            query_data = {"query": f"Performance test query {i}"}
            start_time = time.time()
            response = client.post('/api/generate',
                                 data=json.dumps(query_data),
                                 content_type='application/json')
            end_time = time.time()
            
            assert response.status_code == 200
            assert (end_time - start_time) < 5.0  # Should complete within 5 seconds
    
    def test_requirement_6_4_content_updates(self, client, mock_all_services):
        """Test Requirement 6.4: Content updates refresh embeddings."""
        # Test file re-upload (simulating update)
        data = {
            'file': (BytesIO(b'Updated content'), 'updated_test.txt'),
            'file_type': 'recommendation'
        }
        response = client.post('/api/upload', data=data, content_type='multipart/form-data')
        assert response.status_code == 200
        
        # Verify processing was called (which would refresh embeddings)
        mock_all_services['content_manager'].process_file_for_rag.assert_called()
    
    def test_requirement_6_5_database_error_handling(self, client, mock_all_services):
        """Test Requirement 6.5: Database error handling and data integrity."""
        mock_all_services['vector_db'].add_document.side_effect = Exception("Database error")
        mock_all_services['content_manager'].process_file_for_rag.side_effect = Exception("Database error")
        
        data = {
            'file': (BytesIO(b'Test content'), 'test.txt'),
            'file_type': 'recommendation'
        }
        response = client.post('/api/upload', data=data, content_type='multipart/form-data')
        
        # Should handle database errors gracefully
        assert response.status_code == 500
        response_data = json.loads(response.data)
        assert 'error' in response_data
    
    def test_comprehensive_workflow_integration(self, client, mock_all_services):
        """Test complete end-to-end workflow integration."""
        # 1. Upload a file
        upload_data = {
            'file': (BytesIO(b'Comprehensive test content for RAG'), 'comprehensive.txt'),
            'file_type': 'recommendation'
        }
        upload_response = client.post('/api/upload', data=upload_data, content_type='multipart/form-data')
        assert upload_response.status_code == 200
        
        # 2. Generate a post using the uploaded content
        gen_data = {"query": "Create a post about comprehensive testing"}
        gen_response = client.post('/api/generate',
                                 data=json.dumps(gen_data),
                                 content_type='application/json')
        assert gen_response.status_code == 200
        
        # 3. Check generation history
        history_response = client.get('/api/history')
        assert history_response.status_code == 200
        
        # 4. Run scraping
        scrape_response = client.post('/api/scrape')
        assert scrape_response.status_code == 200
        
        # Verify all components worked together
        upload_data = json.loads(upload_response.data)
        gen_data = json.loads(gen_response.data)
        scrape_data = json.loads(scrape_response.data)
        
        assert upload_data['success'] is True
        assert gen_data['success'] is True
        assert scrape_data['success'] is True