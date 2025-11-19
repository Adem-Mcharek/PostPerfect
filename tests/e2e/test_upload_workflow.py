"""
End-to-end tests for complete file upload and processing workflow.

Tests the entire pipeline from file upload through web interface to vector database indexing.
"""

import pytest
import os
import tempfile
import shutil
import json
from unittest.mock import patch, MagicMock
from flask import Flask
from werkzeug.test import Client
from werkzeug.datastructures import FileStorage
from io import BytesIO

from app import create_app
from services.content_manager import ContentManager
from services.vector_db import VectorDBService
from models.data_models import UploadedFile
from config import TestingConfig


class TestUploadWorkflow:
    """End-to-end tests for file upload and processing workflow."""
    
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
    def temp_upload_dir(self):
        """Create temporary upload directory."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def sample_files(self):
        """Create sample files for testing."""
        files = {
            'recommendation': {
                'filename': 'recommendation.txt',
                'content': b'This is a sample recommendation letter content for testing RAG functionality.'
            },
            'speech': {
                'filename': 'speech.txt', 
                'content': b'This is a sample speech content about leadership and innovation in technology.'
            }
        }
        return files
    
    @pytest.fixture
    def mock_vector_db(self):
        """Mock vector database service."""
        with patch('services.content_manager.VectorDBService') as mock_vdb:
            mock_instance = MagicMock()
            mock_instance.add_document.return_value = "doc_123"
            mock_instance.similarity_search.return_value = [
                {"id": "doc_123", "content": "sample content", "metadata": {"source": "test"}}
            ]
            mock_vdb.return_value = mock_instance
            yield mock_instance
    
    def test_complete_upload_workflow_recommendation(self, client, temp_upload_dir, sample_files, mock_vector_db):
        """Test complete workflow for recommendation file upload and processing."""
        with patch('services.content_manager.ContentManager') as mock_cm:
            # Setup mock content manager
            mock_cm_instance = MagicMock()
            mock_cm_instance.upload_folder = temp_upload_dir
            mock_cm_instance.upload_file.return_value = True
            mock_cm_instance.process_file_for_rag.return_value = True
            mock_cm.return_value = mock_cm_instance
            
            # Test file upload via web interface
            file_data = sample_files['recommendation']
            data = {
                'file': (BytesIO(file_data['content']), file_data['filename']),
                'file_type': 'recommendation'
            }
            
            response = client.post('/api/upload', 
                                 data=data,
                                 content_type='multipart/form-data')
            
            # Verify upload response
            assert response.status_code == 200
            response_data = json.loads(response.data)
            assert response_data['success'] is True
            assert 'file_id' in response_data
            
            # Verify content manager was called correctly
            mock_cm_instance.upload_file.assert_called_once()
            mock_cm_instance.process_file_for_rag.assert_called_once()
    
    def test_complete_upload_workflow_speech(self, client, temp_upload_dir, sample_files, mock_vector_db):
        """Test complete workflow for speech file upload and processing."""
        with patch('services.content_manager.ContentManager') as mock_cm:
            # Setup mock content manager
            mock_cm_instance = MagicMock()
            mock_cm_instance.upload_folder = temp_upload_dir
            mock_cm_instance.upload_file.return_value = True
            mock_cm_instance.process_file_for_rag.return_value = True
            mock_cm.return_value = mock_cm_instance
            
            # Test file upload via web interface
            file_data = sample_files['speech']
            data = {
                'file': (BytesIO(file_data['content']), file_data['filename']),
                'file_type': 'speech'
            }
            
            response = client.post('/api/upload',
                                 data=data,
                                 content_type='multipart/form-data')
            
            # Verify upload response
            assert response.status_code == 200
            response_data = json.loads(response.data)
            assert response_data['success'] is True
            assert 'file_id' in response_data
            
            # Verify content manager was called correctly
            mock_cm_instance.upload_file.assert_called_once()
            mock_cm_instance.process_file_for_rag.assert_called_once()
    
    def test_upload_workflow_with_validation_error(self, client, temp_upload_dir, mock_vector_db):
        """Test upload workflow handles validation errors properly."""
        with patch('services.content_manager.ContentManager') as mock_cm:
            # Setup mock content manager to raise validation error
            mock_cm_instance = MagicMock()
            mock_cm_instance.upload_file.side_effect = Exception("Invalid file format")
            mock_cm.return_value = mock_cm_instance
            
            # Test upload with invalid file
            data = {
                'file': (BytesIO(b'invalid content'), 'invalid.exe'),
                'file_type': 'recommendation'
            }
            
            response = client.post('/api/upload',
                                 data=data,
                                 content_type='multipart/form-data')
            
            # Verify error response
            assert response.status_code == 400
            response_data = json.loads(response.data)
            assert response_data['success'] is False
            assert 'error' in response_data
    
    def test_upload_workflow_with_processing_error(self, client, temp_upload_dir, sample_files, mock_vector_db):
        """Test upload workflow handles processing errors properly."""
        with patch('services.content_manager.ContentManager') as mock_cm:
            # Setup mock content manager with processing error
            mock_cm_instance = MagicMock()
            mock_cm_instance.upload_file.return_value = True
            mock_cm_instance.process_file_for_rag.side_effect = Exception("Vector DB error")
            mock_cm.return_value = mock_cm_instance
            
            # Test file upload
            file_data = sample_files['recommendation']
            data = {
                'file': (BytesIO(file_data['content']), file_data['filename']),
                'file_type': 'recommendation'
            }
            
            response = client.post('/api/upload',
                                 data=data,
                                 content_type='multipart/form-data')
            
            # Verify error handling
            assert response.status_code == 500
            response_data = json.loads(response.data)
            assert response_data['success'] is False
            assert 'error' in response_data
    
    def test_file_listing_after_upload(self, client, temp_upload_dir, sample_files, mock_vector_db):
        """Test file listing functionality after successful uploads."""
        with patch('services.content_manager.ContentManager') as mock_cm:
            # Setup mock content manager
            mock_cm_instance = MagicMock()
            mock_cm_instance.upload_file.return_value = True
            mock_cm_instance.process_file_for_rag.return_value = True
            mock_cm_instance.get_uploaded_files.return_value = [
                {
                    'id': 'file_123',
                    'filename': 'recommendation.txt',
                    'file_type': 'recommendation',
                    'upload_date': '2024-01-01T10:00:00',
                    'processed': True
                }
            ]
            mock_cm.return_value = mock_cm_instance
            
            # Upload file first
            file_data = sample_files['recommendation']
            data = {
                'file': (BytesIO(file_data['content']), file_data['filename']),
                'file_type': 'recommendation'
            }
            
            upload_response = client.post('/api/upload',
                                        data=data,
                                        content_type='multipart/form-data')
            assert upload_response.status_code == 200
            
            # Test file listing
            list_response = client.get('/api/files')
            assert list_response.status_code == 200
            
            response_data = json.loads(list_response.data)
            assert len(response_data['files']) == 1
            assert response_data['files'][0]['filename'] == 'recommendation.txt'
            assert response_data['files'][0]['processed'] is True
    
    def test_file_deletion_workflow(self, client, temp_upload_dir, mock_vector_db):
        """Test complete file deletion workflow."""
        with patch('services.content_manager.ContentManager') as mock_cm:
            # Setup mock content manager
            mock_cm_instance = MagicMock()
            mock_cm_instance.delete_file.return_value = True
            mock_cm.return_value = mock_cm_instance
            
            # Test file deletion
            response = client.delete('/api/files/file_123')
            assert response.status_code == 200
            
            response_data = json.loads(response.data)
            assert response_data['success'] is True
            
            # Verify delete was called
            mock_cm_instance.delete_file.assert_called_once_with('file_123')
    
    def test_upload_web_interface_rendering(self, client):
        """Test upload web interface renders correctly."""
        response = client.get('/upload')
        assert response.status_code == 200
        assert b'Upload Files' in response.data
        assert b'recommendation' in response.data
        assert b'speech' in response.data
    
    @pytest.mark.performance
    def test_upload_workflow_performance(self, client, temp_upload_dir, mock_vector_db):
        """Test upload workflow performance with larger files."""
        import time
        
        with patch('services.content_manager.ContentManager') as mock_cm:
            # Setup mock content manager
            mock_cm_instance = MagicMock()
            mock_cm_instance.upload_file.return_value = True
            mock_cm_instance.process_file_for_rag.return_value = True
            mock_cm.return_value = mock_cm_instance
            
            # Create larger test file (1MB)
            large_content = b'A' * (1024 * 1024)
            data = {
                'file': (BytesIO(large_content), 'large_file.txt'),
                'file_type': 'recommendation'
            }
            
            # Measure upload time
            start_time = time.time()
            response = client.post('/api/upload',
                                 data=data,
                                 content_type='multipart/form-data')
            end_time = time.time()
            
            # Verify response and performance
            assert response.status_code == 200
            upload_time = end_time - start_time
            assert upload_time < 5.0  # Should complete within 5 seconds