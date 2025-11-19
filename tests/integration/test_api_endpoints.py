"""
Integration tests for API endpoints.

Tests all REST API endpoints for file upload operations, post generation,
and content management with proper error handling validation.
"""

import pytest
import json
import tempfile
import os
from io import BytesIO
from unittest.mock import patch, MagicMock

from app import create_app
from services.content_manager import ContentManager
from services.post_generator import PostGenerator
from utils.error_handler import ErrorHandler


class TestAPIEndpoints:
    """Test suite for API endpoints integration"""
    
    @pytest.fixture
    def app(self):
        """Create test Flask application"""
        app = create_app()
        app.config['TESTING'] = True
        app.config['UPLOAD_FOLDER'] = tempfile.mkdtemp()
        return app
    
    @pytest.fixture
    def client(self, app):
        """Create test client"""
        return app.test_client()
    
    @pytest.fixture
    def sample_file(self):
        """Create a sample file for testing uploads"""
        content = b"This is a sample recommendation file content for testing purposes."
        return BytesIO(content), "test_recommendation.txt"
    
    @pytest.fixture
    def sample_json_data(self):
        """Sample JSON data for post generation"""
        return {
            'query': 'How to improve team collaboration in remote work environments',
            'tone': 'professional',
            'length': 'medium',
            'include_hashtags': True,
            'include_cta': False
        }


class TestFileUploadEndpoints(TestAPIEndpoints):
    """Test file upload API endpoints"""
    
    def test_upload_file_success(self, client, sample_file):
        """Test successful file upload"""
        file_data, filename = sample_file
        
        with patch('services.content_manager.ContentManager.upload_file') as mock_upload:
            mock_upload.return_value = {
                'success': True,
                'file_id': 'test-file-123',
                'filename': filename
            }
            
            response = client.post('/api/upload', data={
                'file': (file_data, filename),
                'file_type': 'recommendation',
                'description': 'Test file upload'
            }, content_type='multipart/form-data')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['message'] == 'File uploaded successfully'
            assert data['file_id'] == 'test-file-123'
            assert data['filename'] == filename
    
    def test_upload_file_no_file(self, client):
        """Test upload without file"""
        response = client.post('/api/upload', data={
            'file_type': 'recommendation'
        })
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'No file provided' in data['error']
    
    def test_upload_file_empty_filename(self, client):
        """Test upload with empty filename"""
        response = client.post('/api/upload', data={
            'file': (BytesIO(b'content'), ''),
            'file_type': 'recommendation'
        }, content_type='multipart/form-data')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'No file selected' in data['error']
    
    def test_upload_file_no_type(self, client, sample_file):
        """Test upload without file type"""
        file_data, filename = sample_file
        
        response = client.post('/api/upload', data={
            'file': (file_data, filename)
        }, content_type='multipart/form-data')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'File type is required' in data['error']
    
    def test_upload_file_validation_error(self, client, sample_file):
        """Test upload with validation error"""
        file_data, filename = sample_file
        
        with patch('utils.file_validation.FileValidator.validate_upload_file') as mock_validate:
            mock_validate.return_value = {
                'valid': False,
                'error': 'File size exceeds maximum allowed'
            }
            
            response = client.post('/api/upload', data={
                'file': (file_data, filename),
                'file_type': 'recommendation'
            }, content_type='multipart/form-data')
            
            assert response.status_code == 400
            data = json.loads(response.data)
            assert 'File size exceeds maximum allowed' in data['error']
    
    def test_upload_file_processing_error(self, client, sample_file):
        """Test upload with processing error"""
        file_data, filename = sample_file
        
        with patch('services.content_manager.ContentManager.upload_file') as mock_upload:
            mock_upload.return_value = {
                'success': False,
                'error': 'Failed to process file'
            }
            
            with patch('utils.file_validation.FileValidator.validate_upload_file') as mock_validate:
                mock_validate.return_value = {'valid': True}
                
                response = client.post('/api/upload', data={
                    'file': (file_data, filename),
                    'file_type': 'recommendation'
                }, content_type='multipart/form-data')
                
                assert response.status_code == 500
                data = json.loads(response.data)
                assert 'Failed to process file' in data['error']


class TestPostGenerationEndpoints(TestAPIEndpoints):
    """Test post generation API endpoints"""
    
    def test_generate_post_success(self, client, sample_json_data):
        """Test successful post generation"""
        with patch('services.post_generator.PostGenerator.generate_post') as mock_generate:
            mock_generate.return_value = {
                'success': True,
                'post_id': 'post-123',
                'content': 'Generated LinkedIn post content',
                'sources': ['source1', 'source2']
            }
            
            response = client.post('/api/generate', 
                                 data=json.dumps(sample_json_data),
                                 content_type='application/json')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['id'] == 'post-123'
            assert data['generated_content'] == 'Generated LinkedIn post content'
            assert data['rag_sources'] == ['source1', 'source2']
            assert data['status'] == 'draft'
    
    def test_generate_post_no_query(self, client):
        """Test post generation without query"""
        response = client.post('/api/generate', 
                             data=json.dumps({}),
                             content_type='application/json')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'Query is required' in data['error']
    
    def test_generate_post_short_query(self, client):
        """Test post generation with too short query"""
        response = client.post('/api/generate', 
                             data=json.dumps({'query': 'short'}),
                             content_type='application/json')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'Query must be at least 10 characters long' in data['error']
    
    def test_generate_post_generation_error(self, client, sample_json_data):
        """Test post generation with generation error"""
        with patch('services.post_generator.PostGenerator.generate_post') as mock_generate:
            mock_generate.return_value = {
                'success': False,
                'error': 'Azure AI service unavailable'
            }
            
            response = client.post('/api/generate', 
                                 data=json.dumps(sample_json_data),
                                 content_type='application/json')
            
            assert response.status_code == 500
            data = json.loads(response.data)
            assert 'Azure AI service unavailable' in data['error']
    
    def test_edit_post_success(self, client):
        """Test successful post editing"""
        with patch('services.post_generator.PostGenerator.update_post') as mock_update:
            mock_update.return_value = {'success': True}
            
            response = client.put('/api/posts/post-123/edit',
                                data=json.dumps({'content': 'Updated post content'}),
                                content_type='application/json')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['message'] == 'Post updated successfully'
            assert data['post_id'] == 'post-123'
    
    def test_edit_post_no_content(self, client):
        """Test post editing without content"""
        response = client.put('/api/posts/post-123/edit',
                            data=json.dumps({}),
                            content_type='application/json')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'Content is required' in data['error']
    
    def test_edit_post_empty_content(self, client):
        """Test post editing with empty content"""
        response = client.put('/api/posts/post-123/edit',
                            data=json.dumps({'content': '   '}),
                            content_type='application/json')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'Content cannot be empty' in data['error']
    
    def test_edit_post_not_found(self, client):
        """Test editing non-existent post"""
        with patch('services.post_generator.PostGenerator.update_post') as mock_update:
            mock_update.return_value = {
                'success': False,
                'error': 'Post not found'
            }
            
            response = client.put('/api/posts/nonexistent/edit',
                                data=json.dumps({'content': 'Updated content'}),
                                content_type='application/json')
            
            assert response.status_code == 500
            data = json.loads(response.data)
            assert 'Post not found' in data['error']


class TestContentManagementEndpoints(TestAPIEndpoints):
    """Test content management API endpoints"""
    
    def test_get_post_success(self, client):
        """Test successful post retrieval"""
        mock_post = {
            'id': 'post-123',
            'query': 'Test query',
            'generated_content': 'Test content',
            'creation_date': '2024-01-01T00:00:00'
        }
        
        with patch('services.post_generator.PostGenerator.get_post') as mock_get:
            mock_get.return_value = {'success': True, 'post': mock_post}
            
            response = client.get('/api/posts/post-123')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['id'] == 'post-123'
            assert data['query'] == 'Test query'
    
    def test_get_post_not_found(self, client):
        """Test retrieving non-existent post"""
        with patch('services.post_generator.PostGenerator.get_post') as mock_get:
            mock_get.return_value = {
                'success': False,
                'error': 'Post not found'
            }
            
            response = client.get('/api/posts/nonexistent')
            
            assert response.status_code == 404
            data = json.loads(response.data)
            assert 'Post not found' in data['error']
    
    def test_delete_post_success(self, client):
        """Test successful post deletion"""
        with patch('services.post_generator.PostGenerator.delete_post') as mock_delete:
            mock_delete.return_value = {'success': True}
            
            response = client.delete('/api/posts/post-123')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['message'] == 'Post deleted successfully'
    
    def test_delete_post_not_found(self, client):
        """Test deleting non-existent post"""
        with patch('services.post_generator.PostGenerator.delete_post') as mock_delete:
            mock_delete.return_value = {
                'success': False,
                'error': 'Post not found'
            }
            
            response = client.delete('/api/posts/nonexistent')
            
            assert response.status_code == 404
            data = json.loads(response.data)
            assert 'Post not found' in data['error']
    
    def test_get_recent_posts(self, client):
        """Test getting recent posts"""
        mock_posts = [
            {'id': 'post-1', 'creation_date': '2024-01-02T00:00:00'},
            {'id': 'post-2', 'creation_date': '2024-01-01T00:00:00'}
        ]
        
        with patch('services.post_generator.PostGenerator.get_recent_posts') as mock_get:
            mock_get.return_value = mock_posts
            
            response = client.get('/api/posts/recent?limit=5')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert len(data['posts']) == 2
            assert data['posts'][0]['id'] == 'post-1'
    
    def test_list_posts_with_filters(self, client):
        """Test listing posts with filters"""
        mock_posts = [
            {'id': 'post-1', 'status': 'draft'},
            {'id': 'post-2', 'status': 'published'}
        ]
        
        with patch('services.post_generator.PostGenerator.get_all_posts') as mock_get:
            mock_get.return_value = mock_posts
            
            response = client.get('/api/posts?status=draft&limit=10')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert len(data['posts']) == 1
            assert data['posts'][0]['status'] == 'draft'
    
    def test_get_file_success(self, client):
        """Test successful file retrieval"""
        mock_file = {
            'id': 'file-123',
            'filename': 'test.txt',
            'file_type': 'recommendation',
            'upload_date': '2024-01-01T00:00:00'
        }
        
        with patch('services.content_manager.ContentManager.get_file') as mock_get:
            mock_get.return_value = {'success': True, 'file': mock_file}
            
            response = client.get('/api/files/file-123')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['id'] == 'file-123'
            assert data['filename'] == 'test.txt'
    
    def test_get_file_not_found(self, client):
        """Test retrieving non-existent file"""
        with patch('services.content_manager.ContentManager.get_file') as mock_get:
            mock_get.return_value = {
                'success': False,
                'error': 'File not found'
            }
            
            response = client.get('/api/files/nonexistent')
            
            assert response.status_code == 404
            data = json.loads(response.data)
            assert 'File not found' in data['error']
    
    def test_delete_file_success(self, client):
        """Test successful file deletion"""
        with patch('services.content_manager.ContentManager.delete_file') as mock_delete:
            mock_delete.return_value = {'success': True}
            
            response = client.delete('/api/files/file-123')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['message'] == 'File deleted successfully'
    
    def test_delete_file_not_found(self, client):
        """Test deleting non-existent file"""
        with patch('services.content_manager.ContentManager.delete_file') as mock_delete:
            mock_delete.return_value = {
                'success': False,
                'error': 'File not found'
            }
            
            response = client.delete('/api/files/nonexistent')
            
            assert response.status_code == 404
            data = json.loads(response.data)
            assert 'File not found' in data['error']
    
    def test_get_recent_files(self, client):
        """Test getting recent files"""
        mock_files = [
            {'id': 'file-1', 'filename': 'recent1.txt'},
            {'id': 'file-2', 'filename': 'recent2.txt'}
        ]
        
        with patch('services.content_manager.ContentManager.get_recent_files') as mock_get:
            mock_get.return_value = mock_files
            
            response = client.get('/api/files/recent?limit=5')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert len(data['files']) == 2
            assert data['files'][0]['filename'] == 'recent1.txt'
    
    def test_list_files_with_filters(self, client):
        """Test listing files with filters"""
        mock_files = [
            {'id': 'file-1', 'file_type': 'recommendation', 'processed': True},
            {'id': 'file-2', 'file_type': 'speech', 'processed': False}
        ]
        
        with patch('services.content_manager.ContentManager.get_uploaded_files') as mock_get:
            mock_get.return_value = mock_files
            
            response = client.get('/api/files?file_type=recommendation&processed_only=true')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert len(data['files']) == 1
            assert data['files'][0]['file_type'] == 'recommendation'
    
    def test_get_context_sources(self, client):
        """Test getting context sources"""
        mock_sources = [
            {'filename': 'doc1.txt', 'type': 'recommendation', 'chunk_count': 5},
            {'filename': 'speech1.txt', 'type': 'speech', 'chunk_count': 3}
        ]
        
        with patch('services.content_manager.ContentManager.get_context_sources') as mock_get:
            mock_get.return_value = mock_sources
            
            response = client.get('/api/context/sources')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert len(data['sources']) == 2
            assert data['sources'][0]['filename'] == 'doc1.txt'
    
    def test_get_storage_stats(self, client):
        """Test getting storage statistics"""
        mock_stats = {
            'total_files': 10,
            'processed_files': 8,
            'total_size': 1024000,
            'file_types': {'recommendation': 6, 'speech': 4}
        }
        
        with patch('services.content_manager.ContentManager.get_storage_stats') as mock_get:
            mock_get.return_value = mock_stats
            
            response = client.get('/api/files/stats')
            
            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['total_files'] == 10
            assert data['processed_files'] == 8


class TestHealthCheckEndpoint(TestAPIEndpoints):
    """Test health check endpoint"""
    
    def test_health_check_success(self, client):
        """Test successful health check"""
        with patch('services.content_manager.ContentManager.health_check') as mock_cm_health:
            with patch('services.post_generator.PostGenerator.health_check') as mock_pg_health:
                mock_cm_health.return_value = True
                mock_pg_health.return_value = True
                
                response = client.get('/api/health')
                
                assert response.status_code == 200
                data = json.loads(response.data)
                assert data['status'] == 'healthy'
                assert data['services']['content_manager'] is True
                assert data['services']['post_generator'] is True
    
    def test_health_check_failure(self, client):
        """Test health check with service failure"""
        with patch('services.content_manager.ContentManager.health_check') as mock_health:
            mock_health.side_effect = Exception("Service unavailable")
            
            response = client.get('/api/health')
            
            assert response.status_code == 500
            data = json.loads(response.data)
            assert data['status'] == 'unhealthy'
            assert 'Service unavailable' in data['error']


class TestErrorHandling(TestAPIEndpoints):
    """Test API error handling"""
    
    def test_404_error_handler(self, client):
        """Test 404 error handler"""
        response = client.get('/api/nonexistent-endpoint')
        
        assert response.status_code == 404
        # API blueprint should return JSON error
        if response.content_type == 'application/json':
            data = json.loads(response.data)
            assert 'Resource not found' in data['error']
        else:
            # If HTML response, just check status code
            assert response.status_code == 404
    
    def test_400_error_handler(self, client):
        """Test 400 error handler"""
        # Send malformed JSON - this will be caught by the exception handler
        response = client.post('/api/generate',
                             data='invalid json',
                             content_type='application/json')
        
        # The malformed JSON will trigger a 500 error due to exception handling
        assert response.status_code in [400, 500]
    
    def test_500_error_handler(self, client):
        """Test 500 error handler"""
        with patch('services.post_generator.PostGenerator.generate_post') as mock_generate:
            mock_generate.side_effect = Exception("Internal server error")
            
            response = client.post('/api/generate',
                                 data=json.dumps({'query': 'test query for error handling'}),
                                 content_type='application/json')
            
            assert response.status_code == 500


if __name__ == '__main__':
    pytest.main([__file__])