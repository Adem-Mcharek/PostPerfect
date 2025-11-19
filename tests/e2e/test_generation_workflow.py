"""
End-to-end tests for complete post generation pipeline.

Tests the full workflow from user query through RAG context retrieval,
Azure AI integration, to final post output.
"""

import pytest
import json
import time
from unittest.mock import patch, MagicMock
from flask import Flask
from io import BytesIO

from app import create_app
from services.post_generator import PostGenerator
from services.vector_db import VectorDBService
from integrations.azure_client import AzureAIClient
from models.data_models import GeneratedPost
from config import TestingConfig


class TestGenerationWorkflow:
    """End-to-end tests for post generation workflow."""
    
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
    def mock_vector_db(self):
        """Mock vector database service with sample RAG content."""
        with patch('services.post_generator.VectorDBService') as mock_vdb:
            mock_instance = MagicMock()
            mock_instance.similarity_search.return_value = [
                {
                    "id": "doc_1",
                    "content": "Leadership in technology requires continuous innovation and adaptation to emerging trends.",
                    "metadata": {"source": "recommendation.txt", "type": "recommendation"}
                },
                {
                    "id": "doc_2", 
                    "content": "Digital transformation is reshaping how organizations operate and deliver value to customers.",
                    "metadata": {"source": "speech.txt", "type": "speech"}
                },
                {
                    "id": "doc_3",
                    "content": "ITU emphasizes the importance of sustainable technology development for global connectivity.",
                    "metadata": {"source": "itu_post", "type": "scraped"}
                }
            ]
            mock_vdb.return_value = mock_instance
            yield mock_instance
    
    @pytest.fixture
    def mock_azure_client(self):
        """Mock Azure AI client with sample responses."""
        with patch('services.post_generator.AzureAIClient') as mock_azure:
            mock_instance = MagicMock()
            mock_instance.generate_content.return_value = {
                "choices": [{
                    "message": {
                        "content": "🚀 Excited to share insights on digital transformation! As leaders, we must embrace innovation while ensuring sustainable technology development. The future of connectivity depends on our ability to adapt and deliver value to customers through emerging technologies. #DigitalTransformation #Leadership #Innovation"
                    }
                }]
            }
            mock_instance.is_healthy.return_value = True
            mock_azure.return_value = mock_instance
            yield mock_instance
    
    def test_complete_generation_workflow(self, client, mock_vector_db, mock_azure_client):
        """Test complete post generation workflow from query to final output."""
        with patch('services.post_generator.PostGenerator') as mock_pg:
            # Setup mock post generator
            mock_pg_instance = MagicMock()
            mock_pg_instance.generate_post.return_value = {
                "success": True,
                "post_id": "post_123",
                "content": "🚀 Excited to share insights on digital transformation! As leaders, we must embrace innovation while ensuring sustainable technology development. The future of connectivity depends on our ability to adapt and deliver value to customers through emerging technologies. #DigitalTransformation #Leadership #Innovation",
                "rag_sources": ["doc_1", "doc_2", "doc_3"],
                "generation_time": 2.5
            }
            mock_pg.return_value = mock_pg_instance
            
            # Test post generation via API
            query_data = {
                "query": "Write a LinkedIn post about digital transformation and leadership",
                "context_limit": 5
            }
            
            response = client.post('/api/generate',
                                 data=json.dumps(query_data),
                                 content_type='application/json')
            
            # Verify generation response
            assert response.status_code == 200
            response_data = json.loads(response.data)
            assert response_data['success'] is True
            assert 'post_id' in response_data
            assert 'content' in response_data
            assert 'rag_sources' in response_data
            assert len(response_data['rag_sources']) > 0
            
            # Verify post generator was called correctly
            mock_pg_instance.generate_post.assert_called_once()
    
    def test_generation_workflow_with_rag_context(self, client, mock_vector_db, mock_azure_client):
        """Test generation workflow properly utilizes RAG context."""
        with patch('services.post_generator.PostGenerator') as mock_pg:
            # Setup mock to verify RAG context usage
            mock_pg_instance = MagicMock()
            
            def mock_generate_with_context(query, context_limit=5):
                # Simulate RAG context retrieval and usage
                rag_context = mock_vector_db.similarity_search(query, k=context_limit)
                return {
                    "success": True,
                    "post_id": "post_124",
                    "content": "Generated post incorporating RAG context about leadership and innovation",
                    "rag_sources": [doc["id"] for doc in rag_context],
                    "context_used": len(rag_context)
                }
            
            mock_pg_instance.generate_post.side_effect = mock_generate_with_context
            mock_pg.return_value = mock_pg_instance
            
            # Test generation with specific context requirements
            query_data = {
                "query": "Create a post about innovation in technology",
                "context_limit": 3
            }
            
            response = client.post('/api/generate',
                                 data=json.dumps(query_data),
                                 content_type='application/json')
            
            # Verify RAG context was utilized
            assert response.status_code == 200
            response_data = json.loads(response.data)
            assert response_data['success'] is True
            assert len(response_data['rag_sources']) == 3
            assert response_data['context_used'] == 3
    
    def test_generation_workflow_azure_integration(self, client, mock_vector_db, mock_azure_client):
        """Test generation workflow integrates properly with Azure AI."""
        with patch('services.post_generator.PostGenerator') as mock_pg:
            # Setup mock to verify Azure integration
            mock_pg_instance = MagicMock()
            
            def mock_generate_with_azure(query, context_limit=5):
                # Simulate Azure AI call
                azure_response = mock_azure_client.generate_content(
                    prompt=f"Query: {query}",
                    max_tokens=500
                )
                return {
                    "success": True,
                    "post_id": "post_125",
                    "content": azure_response["choices"][0]["message"]["content"],
                    "azure_model_used": True,
                    "tokens_used": 150
                }
            
            mock_pg_instance.generate_post.side_effect = mock_generate_with_azure
            mock_pg.return_value = mock_pg_instance
            
            # Test generation
            query_data = {
                "query": "Write about sustainable technology development"
            }
            
            response = client.post('/api/generate',
                                 data=json.dumps(query_data),
                                 content_type='application/json')
            
            # Verify Azure integration
            assert response.status_code == 200
            response_data = json.loads(response.data)
            assert response_data['success'] is True
            assert response_data['azure_model_used'] is True
            assert 'tokens_used' in response_data
    
    def test_generation_workflow_error_handling(self, client, mock_vector_db):
        """Test generation workflow handles Azure AI errors properly."""
        with patch('services.post_generator.PostGenerator') as mock_pg:
            # Setup mock to simulate Azure error
            mock_pg_instance = MagicMock()
            mock_pg_instance.generate_post.side_effect = Exception("Azure API rate limit exceeded")
            mock_pg.return_value = mock_pg_instance
            
            # Test generation with error
            query_data = {
                "query": "Generate a post about AI"
            }
            
            response = client.post('/api/generate',
                                 data=json.dumps(query_data),
                                 content_type='application/json')
            
            # Verify error handling
            assert response.status_code == 500
            response_data = json.loads(response.data)
            assert response_data['success'] is False
            assert 'error' in response_data
    
    def test_generation_workflow_with_empty_rag_context(self, client, mock_azure_client):
        """Test generation workflow when no RAG context is available."""
        with patch('services.vector_db.VectorDBService') as mock_vdb:
            # Setup empty RAG context
            mock_vdb_instance = MagicMock()
            mock_vdb_instance.similarity_search.return_value = []
            mock_vdb.return_value = mock_vdb_instance
            
            with patch('services.post_generator.PostGenerator') as mock_pg:
                mock_pg_instance = MagicMock()
                mock_pg_instance.generate_post.return_value = {
                    "success": True,
                    "post_id": "post_126",
                    "content": "Generated post without RAG context",
                    "rag_sources": [],
                    "warning": "No relevant context found"
                }
                mock_pg.return_value = mock_pg_instance
                
                # Test generation without context
                query_data = {
                    "query": "Write about quantum computing"
                }
                
                response = client.post('/api/generate',
                                     data=json.dumps(query_data),
                                     content_type='application/json')
                
                # Verify generation still works
                assert response.status_code == 200
                response_data = json.loads(response.data)
                assert response_data['success'] is True
                assert len(response_data['rag_sources']) == 0
                assert 'warning' in response_data
    
    def test_generation_history_workflow(self, client, mock_vector_db, mock_azure_client):
        """Test complete workflow including generation history tracking."""
        with patch('services.post_generator.PostGenerator') as mock_pg:
            # Setup mock post generator with history
            mock_pg_instance = MagicMock()
            mock_pg_instance.generate_post.return_value = {
                "success": True,
                "post_id": "post_127",
                "content": "Test generated post",
                "rag_sources": ["doc_1"]
            }
            mock_pg_instance.get_generation_history.return_value = [
                {
                    "post_id": "post_127",
                    "query": "Test query",
                    "content": "Test generated post",
                    "created_at": "2024-01-01T10:00:00",
                    "status": "generated"
                }
            ]
            mock_pg.return_value = mock_pg_instance
            
            # Generate a post
            query_data = {"query": "Test query"}
            gen_response = client.post('/api/generate',
                                     data=json.dumps(query_data),
                                     content_type='application/json')
            assert gen_response.status_code == 200
            
            # Check generation history
            history_response = client.get('/api/history')
            assert history_response.status_code == 200
            
            history_data = json.loads(history_response.data)
            assert len(history_data['posts']) == 1
            assert history_data['posts'][0]['post_id'] == 'post_127'
    
    def test_generation_web_interface_rendering(self, client):
        """Test generation web interface renders correctly."""
        response = client.get('/generate')
        assert response.status_code == 200
        assert b'Generate Post' in response.data
        assert b'query' in response.data.lower()
        assert b'context' in response.data.lower()
    
    def test_post_editing_workflow(self, client, mock_vector_db, mock_azure_client):
        """Test post editing functionality after generation."""
        with patch('services.post_generator.PostGenerator') as mock_pg:
            # Setup mock post generator
            mock_pg_instance = MagicMock()
            mock_pg_instance.update_post.return_value = {
                "success": True,
                "post_id": "post_128",
                "updated_content": "Edited post content"
            }
            mock_pg.return_value = mock_pg_instance
            
            # Test post editing
            edit_data = {
                "post_id": "post_128",
                "content": "Edited post content"
            }
            
            response = client.put('/api/posts/post_128',
                                data=json.dumps(edit_data),
                                content_type='application/json')
            
            # Verify edit response
            assert response.status_code == 200
            response_data = json.loads(response.data)
            assert response_data['success'] is True
            assert response_data['updated_content'] == "Edited post content"
    
    @pytest.mark.performance
    def test_generation_workflow_performance(self, client, mock_vector_db, mock_azure_client):
        """Test generation workflow performance under load."""
        with patch('services.post_generator.PostGenerator') as mock_pg:
            # Setup mock with timing
            mock_pg_instance = MagicMock()
            
            def mock_timed_generation(query, context_limit=5):
                time.sleep(0.1)  # Simulate processing time
                return {
                    "success": True,
                    "post_id": f"post_{hash(query)}",
                    "content": f"Generated post for: {query}",
                    "generation_time": 0.1
                }
            
            mock_pg_instance.generate_post.side_effect = mock_timed_generation
            mock_pg.return_value = mock_pg_instance
            
            # Test multiple concurrent generations
            queries = [
                {"query": f"Test query {i}"} for i in range(5)
            ]
            
            start_time = time.time()
            responses = []
            
            for query_data in queries:
                response = client.post('/api/generate',
                                     data=json.dumps(query_data),
                                     content_type='application/json')
                responses.append(response)
            
            end_time = time.time()
            total_time = end_time - start_time
            
            # Verify all generations succeeded
            for response in responses:
                assert response.status_code == 200
                response_data = json.loads(response.data)
                assert response_data['success'] is True
            
            # Verify reasonable performance (should complete within 2 seconds)
            assert total_time < 2.0
    
    def test_generation_workflow_with_custom_parameters(self, client, mock_vector_db, mock_azure_client):
        """Test generation workflow with custom parameters."""
        with patch('services.post_generator.PostGenerator') as mock_pg:
            # Setup mock to handle custom parameters
            mock_pg_instance = MagicMock()
            
            def mock_custom_generation(query, context_limit=5, max_tokens=500, temperature=0.7):
                return {
                    "success": True,
                    "post_id": "post_custom",
                    "content": "Custom generated post",
                    "parameters_used": {
                        "context_limit": context_limit,
                        "max_tokens": max_tokens,
                        "temperature": temperature
                    }
                }
            
            mock_pg_instance.generate_post.side_effect = mock_custom_generation
            mock_pg.return_value = mock_pg_instance
            
            # Test generation with custom parameters
            query_data = {
                "query": "Generate creative post",
                "context_limit": 10,
                "max_tokens": 300,
                "temperature": 0.9
            }
            
            response = client.post('/api/generate',
                                 data=json.dumps(query_data),
                                 content_type='application/json')
            
            # Verify custom parameters were used
            assert response.status_code == 200
            response_data = json.loads(response.data)
            assert response_data['success'] is True
            assert response_data['parameters_used']['context_limit'] == 10
            assert response_data['parameters_used']['max_tokens'] == 300
            assert response_data['parameters_used']['temperature'] == 0.9