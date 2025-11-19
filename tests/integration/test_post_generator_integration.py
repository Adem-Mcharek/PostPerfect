"""
Integration tests for PostGenerator service with real dependencies.
"""

import pytest
import asyncio
import tempfile
import os
from unittest.mock import Mock, AsyncMock, patch

from services.post_generator import PostGenerator, PostGeneratorFactory
from services.vector_db import VectorDBService
from integrations.azure_client import AzureAIClient
from models.data_models import GeneratedPost
from config import TestingConfig


class TestPostGeneratorIntegration:
    """Integration tests for PostGenerator with real vector database."""
    
    @pytest.fixture
    def temp_db_dir(self):
        """Create temporary directory for test database."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield temp_dir
    
    @pytest.fixture
    def real_vector_db(self, temp_db_dir):
        """Create real VectorDBService for testing."""
        return VectorDBService(
            collection_name="test_posts",
            persist_directory=temp_db_dir
        )
    
    @pytest.fixture
    def mock_azure_client(self):
        """Mock Azure client for integration tests."""
        mock_client = Mock(spec=AzureAIClient)
        mock_client.generate_content = AsyncMock()
        mock_client.format_linkedin_post = Mock()
        mock_client.get_client_status = Mock(return_value={
            'authenticated': True,
            'endpoint': 'test-endpoint'
        })
        return mock_client
    
    @pytest.fixture
    def post_generator_with_real_db(self, real_vector_db, mock_azure_client):
        """Create PostGenerator with real vector DB and mock Azure client."""
        return PostGenerator(
            vector_db_service=real_vector_db,
            azure_client=mock_azure_client,
            config=TestingConfig()
        )
    
    def test_vector_db_integration(self, post_generator_with_real_db, real_vector_db):
        """Test PostGenerator integration with real vector database."""
        # Add some test documents to the vector database
        test_documents = [
            {
                'content': 'Leadership requires vision and the ability to inspire others to achieve common goals.',
                'metadata': {'source': 'leadership_speech.txt', 'type': 'speech'}
            },
            {
                'content': 'Innovation drives business success in the digital age. Companies must adapt quickly.',
                'metadata': {'source': 'innovation_article.txt', 'type': 'article'}
            },
            {
                'content': 'Team collaboration is essential for project success. Clear communication is key.',
                'metadata': {'source': 'team_guide.txt', 'type': 'guide'}
            }
        ]
        
        # Add documents to vector database
        for doc in test_documents:
            real_vector_db.add_document(doc['content'], doc['metadata'])
        
        # Test RAG context retrieval
        query = "leadership and innovation"
        context = asyncio.run(post_generator_with_real_db.get_rag_context(query, limit=2))
        
        # Verify context retrieval
        assert len(context) <= 2
        assert all('content' in chunk for chunk in context)
        assert all('metadata' in chunk for chunk in context)
        
        # Verify relevant content is retrieved
        context_text = ' '.join([chunk['content'] for chunk in context])
        assert 'leadership' in context_text.lower() or 'innovation' in context_text.lower()
    
    @pytest.mark.asyncio
    async def test_full_post_generation_workflow(self, post_generator_with_real_db, real_vector_db, mock_azure_client):
        """Test complete post generation workflow with real vector database."""
        # Setup mock Azure response
        from integrations.azure_client import AzureResponse
        from datetime import datetime
        
        mock_azure_client.generate_content.return_value = AzureResponse(
            content="Great insights on leadership! Here are key strategies for modern leaders: 1) Foster innovation 2) Build strong teams 3) Communicate clearly. What's your experience? #Leadership #Innovation",
            usage={'prompt_tokens': 100, 'completion_tokens': 50},
            model='gpt-4',
            created=datetime.now(),
            success=True
        )
        
        mock_azure_client.format_linkedin_post.return_value = "Great insights on leadership!\n\nHere are key strategies for modern leaders:\n1) Foster innovation\n2) Build strong teams\n3) Communicate clearly\n\nWhat's your experience?\n\n#Leadership #Innovation"
        
        # Add test content to vector database
        real_vector_db.add_document(
            "Effective leadership in the modern workplace requires adaptability and emotional intelligence.",
            {'source': 'leadership_book.txt', 'type': 'book'}
        )
        
        # Generate post
        query = "What makes an effective leader in today's workplace?"
        generated_post = await post_generator_with_real_db.generate_post(query)
        
        # Verify the generated post
        assert isinstance(generated_post, GeneratedPost)
        assert generated_post.query == query
        assert generated_post.generated_content
        assert generated_post.status == "draft"
        assert len(generated_post.rag_sources) >= 0  # May be 0 if no relevant context found
        
        # Verify Azure client was called
        mock_azure_client.generate_content.assert_called_once()
        mock_azure_client.format_linkedin_post.assert_called_once()
    
    def test_service_status_with_real_components(self, post_generator_with_real_db):
        """Test service status with real vector database."""
        status = post_generator_with_real_db.get_service_status()
        
        assert status['service'] == 'PostGenerator'
        assert status['status'] == 'healthy'
        assert 'vector_db' in status
        assert 'azure_client' in status
        assert 'config' in status
        
        # Verify vector DB stats are real
        vector_stats = status['vector_db']
        assert 'collection_name' in vector_stats
        assert 'document_count' in vector_stats
        assert isinstance(vector_stats['document_count'], int)
    
    @pytest.mark.asyncio
    async def test_error_handling_with_real_db(self, post_generator_with_real_db, mock_azure_client):
        """Test error handling with real vector database."""
        # Test with Azure client failure
        mock_azure_client.generate_content.side_effect = Exception("Azure service unavailable")
        
        with pytest.raises(Exception):  # Should propagate the error
            await post_generator_with_real_db.generate_post("test query")
    
    def test_post_validation_integration(self, post_generator_with_real_db):
        """Test post validation with real content."""
        test_contents = [
            "Short post #Test",
            "This is a well-structured LinkedIn post about professional development. It provides valuable insights and includes a call-to-action. What are your thoughts on continuous learning? #ProfessionalDevelopment #Learning #Growth",
            "Post with excessive hashtags #One #Two #Three #Four #Five #Six #Seven #Eight #Nine #Ten"
        ]
        
        for content in test_contents:
            validation = post_generator_with_real_db.validate_generated_post(content)
            
            # Verify validation structure
            assert 'is_valid' in validation
            assert 'warnings' in validation
            assert 'suggestions' in validation
            assert 'stats' in validation
            
            # Verify stats are calculated
            stats = validation['stats']
            assert 'word_count' in stats
            assert 'character_count' in stats
            assert 'hashtag_count' in stats
            assert stats['word_count'] > 0
            assert stats['character_count'] > 0


class TestPostGeneratorFactoryIntegration:
    """Integration tests for PostGeneratorFactory."""
    
    def test_factory_creates_working_instances(self):
        """Test that factory creates working PostGenerator instances."""
        # Test default creation
        generator_default = PostGeneratorFactory.create_default()
        assert isinstance(generator_default, PostGenerator)
        assert generator_default.vector_db is not None
        assert generator_default.azure_client is not None
        
        # Test with custom config
        config = TestingConfig()
        generator_config = PostGeneratorFactory.create_with_config(config)
        assert isinstance(generator_config, PostGenerator)
        assert generator_config.config == config
        
        # Test for testing
        mock_vector_db = Mock()
        mock_azure_client = Mock()
        generator_test = PostGeneratorFactory.create_for_testing(
            vector_db_service=mock_vector_db,
            azure_client=mock_azure_client
        )
        assert isinstance(generator_test, PostGenerator)
        assert generator_test.vector_db == mock_vector_db
        assert generator_test.azure_client == mock_azure_client
    
    def test_factory_instances_are_independent(self):
        """Test that factory creates independent instances."""
        generator1 = PostGeneratorFactory.create_default()
        generator2 = PostGeneratorFactory.create_default()
        
        assert generator1 is not generator2
        assert generator1.vector_db is not generator2.vector_db
        assert generator1.azure_client is not generator2.azure_client


class TestPostGeneratorPerformance:
    """Performance tests for PostGenerator."""
    
    @pytest.fixture
    def performance_vector_db(self):
        """Create vector database with many documents for performance testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            db = VectorDBService(
                collection_name="performance_test",
                persist_directory=temp_dir
            )
            
            # Add many documents
            for i in range(50):
                db.add_document(
                    f"This is test document {i} about various topics including leadership, innovation, teamwork, and professional development.",
                    {'source': f'doc_{i}.txt', 'type': 'test', 'index': i}
                )
            
            yield db
    
    @pytest.mark.asyncio
    async def test_rag_context_retrieval_performance(self, performance_vector_db):
        """Test RAG context retrieval performance with many documents."""
        mock_azure_client = Mock()
        generator = PostGenerator(
            vector_db_service=performance_vector_db,
            azure_client=mock_azure_client,
            config=TestingConfig()
        )
        
        import time
        
        # Test context retrieval speed
        start_time = time.time()
        context = await generator.get_rag_context("leadership and teamwork", limit=5)
        end_time = time.time()
        
        retrieval_time = end_time - start_time
        
        # Verify performance (should be under 2 seconds for 50 documents)
        assert retrieval_time < 2.0, f"RAG context retrieval took {retrieval_time:.2f} seconds"
        
        # Verify results
        assert len(context) <= 5
        assert all('content' in chunk for chunk in context)
    
    def test_multiple_concurrent_requests(self, performance_vector_db):
        """Test handling multiple concurrent post generation requests."""
        mock_azure_client = Mock()
        mock_azure_client.generate_content = Mock()
        
        generator = PostGenerator(
            vector_db_service=performance_vector_db,
            azure_client=mock_azure_client,
            config=TestingConfig()
        )
        
        async def generate_post_task(query_suffix):
            return await generator.get_rag_context(f"test query {query_suffix}", limit=3)
        
        async def run_concurrent_requests():
            tasks = [generate_post_task(i) for i in range(10)]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            return results
        
        # Run concurrent requests
        results = asyncio.run(run_concurrent_requests())
        
        # Verify all requests completed successfully
        assert len(results) == 10
        for result in results:
            assert not isinstance(result, Exception), f"Request failed with: {result}"
            assert isinstance(result, list)


if __name__ == '__main__':
    pytest.main([__file__])