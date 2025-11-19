"""
Unit tests for PostGenerator service.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime
from typing import List, Dict, Any

from services.post_generator import PostGenerator, PostGenerationError, PostGeneratorFactory
from models.data_models import GeneratedPost
from integrations.azure_client import AzureResponse
from config import TestingConfig


class TestPostGenerator:
    """Test cases for PostGenerator service."""
    
    @pytest.fixture
    def mock_vector_db(self):
        """Mock vector database service."""
        mock_db = Mock()
        mock_db.similarity_search.return_value = [
            {
                'id': 'doc1',
                'content': 'This is relevant content about leadership',
                'metadata': {'source': 'speech1.txt', 'type': 'speech'},
                'distance': 0.2
            },
            {
                'id': 'doc2', 
                'content': 'Another piece of content about innovation',
                'metadata': {'source': 'recommendation1.txt', 'type': 'recommendation'},
                'distance': 0.3
            }
        ]
        mock_db.get_collection_stats.return_value = {
            'collection_name': 'test_collection',
            'document_count': 10
        }
        return mock_db
    
    @pytest.fixture
    def mock_azure_client(self):
        """Mock Azure AI client."""
        mock_client = Mock()
        mock_client.generate_content = AsyncMock(return_value=AzureResponse(
            content="Here's a great LinkedIn post about leadership and innovation. It's important to stay ahead of the curve. #Leadership #Innovation",
            usage={'prompt_tokens': 100, 'completion_tokens': 50},
            model='gpt-4',
            created=datetime.now(),
            success=True
        ))
        mock_client.format_linkedin_post.return_value = "Here's a great LinkedIn post about leadership and innovation.\n\nIt's important to stay ahead of the curve.\n\n#Leadership #Innovation"
        mock_client.get_client_status.return_value = {
            'authenticated': True,
            'endpoint': 'test-endpoint'
        }
        return mock_client
    
    @pytest.fixture
    def post_generator(self, mock_vector_db, mock_azure_client):
        """Create PostGenerator instance with mocked dependencies."""
        return PostGenerator(
            vector_db_service=mock_vector_db,
            azure_client=mock_azure_client,
            config=TestingConfig()
        )
    
    @pytest.mark.asyncio
    async def test_generate_post_success(self, post_generator, mock_vector_db, mock_azure_client):
        """Test successful post generation."""
        query = "Write about leadership in tech"
        
        result = await post_generator.generate_post(query)
        
        # Verify the result
        assert isinstance(result, GeneratedPost)
        assert result.query == query
        assert result.generated_content
        assert result.status == "draft"
        assert len(result.rag_sources) == 2  # From mock data
        
        # Verify service calls
        mock_vector_db.similarity_search.assert_called_once()
        mock_azure_client.generate_content.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_generate_post_empty_query(self, post_generator):
        """Test post generation with empty query."""
        with pytest.raises(PostGenerationError, match="Query cannot be empty"):
            await post_generator.generate_post("")
    
    @pytest.mark.asyncio
    async def test_generate_post_azure_failure(self, post_generator, mock_azure_client):
        """Test post generation when Azure AI fails."""
        mock_azure_client.generate_content.return_value = AzureResponse(
            content="",
            usage={},
            model="",
            created=datetime.now(),
            success=False,
            error_message="API rate limit exceeded"
        )
        
        with pytest.raises(PostGenerationError, match="Azure AI generation failed"):
            await post_generator.generate_post("test query")
    
    def test_generate_post_sync(self, post_generator):
        """Test synchronous post generation wrapper."""
        query = "Write about innovation"
        
        result = post_generator.generate_post_sync(query)
        
        assert isinstance(result, GeneratedPost)
        assert result.query == query
    
    @pytest.mark.asyncio
    async def test_get_rag_context_success(self, post_generator, mock_vector_db):
        """Test successful RAG context retrieval."""
        query = "leadership"
        
        context = await post_generator.get_rag_context(query, limit=3)
        
        assert len(context) <= 3
        assert all('content' in chunk for chunk in context)
        mock_vector_db.similarity_search.assert_called_once_with(query=query, k=6)  # limit * 2
    
    @pytest.mark.asyncio
    async def test_get_rag_context_no_results(self, post_generator, mock_vector_db):
        """Test RAG context retrieval with no results."""
        mock_vector_db.similarity_search.return_value = []
        
        context = await post_generator.get_rag_context("nonexistent topic")
        
        assert context == []
    
    @pytest.mark.asyncio
    async def test_get_rag_context_exception(self, post_generator, mock_vector_db):
        """Test RAG context retrieval with database exception."""
        mock_vector_db.similarity_search.side_effect = Exception("Database error")
        
        # Should not raise exception, but return empty context
        context = await post_generator.get_rag_context("test query")
        
        assert context == []
    
    @pytest.mark.asyncio
    async def test_call_azure_model_success(self, post_generator, mock_azure_client):
        """Test successful Azure model call."""
        query = "test query"
        context = "test context"
        
        response = await post_generator.call_azure_model(query, context)
        
        assert response.success
        assert response.content
        mock_azure_client.generate_content.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_call_azure_model_failure(self, post_generator, mock_azure_client):
        """Test Azure model call failure."""
        mock_azure_client.generate_content.side_effect = Exception("Network error")
        
        with pytest.raises(PostGenerationError, match="Failed to call Azure AI model"):
            await post_generator.call_azure_model("test query")
    
    def test_format_post_output_success(self, post_generator):
        """Test successful post output formatting."""
        raw_output = "Here's a LinkedIn post: This is great content about leadership. #Leadership"
        
        formatted = post_generator.format_post_output(raw_output)
        
        assert formatted
        assert "Here's a LinkedIn post:" not in formatted  # Should be cleaned
    
    def test_format_post_output_empty(self, post_generator):
        """Test post output formatting with empty input."""
        with pytest.raises(PostGenerationError, match="Empty output from AI model"):
            post_generator.format_post_output("")
    
    def test_format_post_output_exception(self, post_generator, mock_azure_client):
        """Test post output formatting with exception."""
        mock_azure_client.format_linkedin_post.side_effect = Exception("Formatting error")
        raw_output = "Test content"
        
        # Should return raw output if formatting fails
        formatted = post_generator.format_post_output(raw_output)
        
        assert formatted == raw_output
    
    def test_validate_generated_post(self, post_generator):
        """Test post validation."""
        content = "This is a great LinkedIn post about leadership. What do you think? #Leadership #Innovation"
        
        validation = post_generator.validate_generated_post(content)
        
        assert 'is_valid' in validation
        assert 'warnings' in validation
        assert 'suggestions' in validation
        assert 'stats' in validation
    
    def test_validate_generated_post_exception(self, post_generator):
        """Test post validation with exception."""
        with patch('services.post_generator.ResponseProcessor.validate_linkedin_post', 
                  side_effect=Exception("Validation error")):
            
            validation = post_generator.validate_generated_post("test content")
            
            assert validation['is_valid'] is False
            assert "Validation error" in validation['warnings'][0]
    
    def test_get_post_with_metadata(self, post_generator):
        """Test getting post with metadata."""
        generated_post = GeneratedPost(
            query="test query",
            generated_content="test content",
            rag_sources=['doc1', 'doc2']
        )
        
        result = post_generator.get_post_with_metadata(generated_post)
        
        assert 'content' in result
        assert 'metadata' in result
        assert result['metadata']['post_id'] == generated_post.id
    
    def test_get_post_with_metadata_exception(self, post_generator):
        """Test getting post with metadata with exception."""
        generated_post = GeneratedPost()
        
        with patch('services.post_generator.ResponseProcessor.format_post_with_metadata',
                  side_effect=Exception("Metadata error")):
            
            result = post_generator.get_post_with_metadata(generated_post)
            
            assert 'error' in result
    
    @pytest.mark.asyncio
    async def test_regenerate_post(self, post_generator):
        """Test post regeneration."""
        original_post = GeneratedPost(
            query="original query",
            generated_content="original content"
        )
        
        new_post = await post_generator.regenerate_post(
            original_post, 
            new_style="casual"
        )
        
        assert isinstance(new_post, GeneratedPost)
        assert new_post.query == original_post.query
        assert new_post.id != original_post.id  # Should be a new post
    
    @pytest.mark.asyncio
    async def test_regenerate_post_failure(self, post_generator, mock_azure_client):
        """Test post regeneration failure."""
        mock_azure_client.generate_content.side_effect = Exception("Generation failed")
        
        original_post = GeneratedPost(query="test query")
        
        with pytest.raises(PostGenerationError, match="Post regeneration failed"):
            await post_generator.regenerate_post(original_post)
    
    def test_get_service_status(self, post_generator):
        """Test service status retrieval."""
        status = post_generator.get_service_status()
        
        assert status['service'] == 'PostGenerator'
        assert status['status'] == 'healthy'
        assert 'vector_db' in status
        assert 'azure_client' in status
        assert 'config' in status
    
    def test_get_service_status_exception(self, post_generator, mock_vector_db):
        """Test service status retrieval with exception."""
        mock_vector_db.get_collection_stats.side_effect = Exception("Stats error")
        
        status = post_generator.get_service_status()
        
        assert status['status'] == 'error'
        assert 'error' in status


class TestPostGeneratorFactory:
    """Test cases for PostGeneratorFactory."""
    
    def test_create_default(self):
        """Test creating default PostGenerator."""
        generator = PostGeneratorFactory.create_default()
        
        assert isinstance(generator, PostGenerator)
        assert generator.vector_db is not None
        assert generator.azure_client is not None
    
    def test_create_with_config(self):
        """Test creating PostGenerator with custom config."""
        config = TestingConfig()
        generator = PostGeneratorFactory.create_with_config(config)
        
        assert isinstance(generator, PostGenerator)
        assert generator.config == config
    
    def test_create_for_testing(self):
        """Test creating PostGenerator for testing."""
        mock_vector_db = Mock()
        mock_azure_client = Mock()
        
        generator = PostGeneratorFactory.create_for_testing(
            vector_db_service=mock_vector_db,
            azure_client=mock_azure_client
        )
        
        assert isinstance(generator, PostGenerator)
        assert generator.vector_db == mock_vector_db
        assert generator.azure_client == mock_azure_client


class TestPostGeneratorIntegration:
    """Integration tests for PostGenerator with real-like scenarios."""
    
    @pytest.fixture
    def realistic_vector_db(self):
        """Mock vector database with realistic data."""
        mock_db = Mock()
        mock_db.similarity_search.return_value = [
            {
                'id': 'speech_1',
                'content': 'Leadership in the digital age requires adaptability and continuous learning. We must embrace change and foster innovation within our teams.',
                'metadata': {'source': 'leadership_speech.txt', 'type': 'speech', 'date': '2024-01-15'},
                'distance': 0.15
            },
            {
                'id': 'rec_1',
                'content': 'John demonstrated exceptional project management skills and delivered results under tight deadlines. His ability to coordinate cross-functional teams was outstanding.',
                'metadata': {'source': 'john_recommendation.txt', 'type': 'recommendation', 'date': '2024-02-01'},
                'distance': 0.25
            },
            {
                'id': 'scraped_1',
                'content': 'The future of work is hybrid. Organizations that adapt to flexible work arrangements will attract and retain top talent.',
                'metadata': {'source': 'itu_linkedin', 'type': 'scraped', 'author': 'ITU', 'date': '2024-02-10'},
                'distance': 0.30
            }
        ]
        return mock_db
    
    @pytest.fixture
    def realistic_azure_client(self):
        """Mock Azure client with realistic responses."""
        mock_client = Mock()
        mock_client.generate_content = AsyncMock(return_value=AzureResponse(
            content="""The digital transformation has fundamentally changed how we approach leadership. In today's fast-paced environment, leaders must be adaptable, embrace continuous learning, and foster innovation within their teams.

Key insights from recent industry developments:
• Hybrid work models are becoming the new standard
• Cross-functional collaboration drives better results
• Adaptability is more valuable than rigid planning

What strategies have you found most effective for leading in the digital age? Share your thoughts below.

#Leadership #DigitalTransformation #Innovation #FutureOfWork""",
            usage={'prompt_tokens': 150, 'completion_tokens': 120},
            model='gpt-4',
            created=datetime.now(),
            success=True
        ))
        mock_client.format_linkedin_post.return_value = """The digital transformation has fundamentally changed how we approach leadership. In today's fast-paced environment, leaders must be adaptable, embrace continuous learning, and foster innovation within their teams.

Key insights from recent industry developments:
• Hybrid work models are becoming the new standard
• Cross-functional collaboration drives better results  
• Adaptability is more valuable than rigid planning

What strategies have you found most effective for leading in the digital age? Share your thoughts below.

#Leadership #DigitalTransformation #Innovation #FutureOfWork"""
        return mock_client
    
    @pytest.mark.asyncio
    async def test_realistic_post_generation(self, realistic_vector_db, realistic_azure_client):
        """Test post generation with realistic data and responses."""
        generator = PostGenerator(
            vector_db_service=realistic_vector_db,
            azure_client=realistic_azure_client,
            config=TestingConfig()
        )
        
        query = "How can leaders adapt to digital transformation?"
        
        result = await generator.generate_post(query, style="thought-leadership")
        
        # Verify the result structure
        assert isinstance(result, GeneratedPost)
        assert result.query == query
        assert len(result.generated_content) > 100  # Substantial content
        assert result.status == "draft"
        assert len(result.rag_sources) == 3  # All context sources used
        
        # Verify content quality
        content = result.generated_content
        assert "#Leadership" in content
        assert "#DigitalTransformation" in content
        assert "?" in content  # Has call-to-action
        
        # Verify service interactions
        realistic_vector_db.similarity_search.assert_called_once()
        realistic_azure_client.generate_content.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_context_optimization_workflow(self, realistic_vector_db, realistic_azure_client):
        """Test the complete context optimization workflow."""
        generator = PostGenerator(
            vector_db_service=realistic_vector_db,
            azure_client=realistic_azure_client,
            config=TestingConfig()
        )
        
        # Test with different context limits
        query = "Best practices for team management"
        
        # Test with limited context
        result_limited = await generator.generate_post(query, context_limit=2)
        
        # Test with more context
        result_full = await generator.generate_post(query, context_limit=5)
        
        # Both should succeed but may have different RAG sources
        assert isinstance(result_limited, GeneratedPost)
        assert isinstance(result_full, GeneratedPost)
        assert len(result_limited.rag_sources) <= 2
        assert len(result_full.rag_sources) <= 5
    
    def test_post_validation_comprehensive(self, realistic_vector_db, realistic_azure_client):
        """Test comprehensive post validation."""
        generator = PostGenerator(
            vector_db_service=realistic_vector_db,
            azure_client=realistic_azure_client,
            config=TestingConfig()
        )
        
        # Test various content types
        test_cases = [
            {
                'content': 'Short post #Test',
                'expected_warnings': ['Post might be too short for good engagement']
            },
            {
                'content': 'Perfect length post about leadership and innovation in the digital age. This content provides valuable insights and includes a call-to-action. What do you think about these trends? #Leadership #Innovation',
                'expected_warnings': []
            },
            {
                'content': 'Post with too many hashtags #One #Two #Three #Four #Five #Six #Seven',
                'expected_warnings': ['Too many hashtags might reduce reach']
            }
        ]
        
        for case in test_cases:
            validation = generator.validate_generated_post(case['content'])
            
            assert 'is_valid' in validation
            assert 'stats' in validation
            
            for expected_warning in case['expected_warnings']:
                assert any(expected_warning in warning for warning in validation['warnings'])


if __name__ == '__main__':
    pytest.main([__file__])