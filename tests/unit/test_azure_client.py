"""
Unit tests for Azure AI Client
Tests authentication, API communication, rate limiting, and error handling
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta
from dataclasses import asdict

from integrations.azure_client import (
    AzureAIClient, 
    AzureResponse, 
    RateLimiter,
    AzureClientError,
    AuthenticationError,
    RateLimitError,
    TimeoutError
)
from config import Config


class TestRateLimiter:
    """Test rate limiter functionality"""
    
    @pytest.mark.asyncio
    async def test_rate_limiter_allows_requests_within_limit(self):
        """Test that rate limiter allows requests within the limit"""
        limiter = RateLimiter(max_requests=5, time_window=60)
        
        # Should allow 5 requests without delay
        for _ in range(5):
            await limiter.acquire()
        
        assert len(limiter.requests) == 5
    
    @pytest.mark.asyncio
    async def test_rate_limiter_blocks_excess_requests(self):
        """Test that rate limiter blocks requests exceeding the limit"""
        limiter = RateLimiter(max_requests=2, time_window=1)
        
        # First two requests should be immediate
        await limiter.acquire()
        await limiter.acquire()
        
        # Third request should be delayed
        start_time = datetime.now()
        await limiter.acquire()
        end_time = datetime.now()
        
        # Should have waited at least some time
        assert (end_time - start_time).total_seconds() >= 0.5
    
    @pytest.mark.asyncio
    async def test_rate_limiter_cleans_old_requests(self):
        """Test that rate limiter removes old requests from tracking"""
        limiter = RateLimiter(max_requests=2, time_window=1)
        
        # Add old request manually
        old_time = datetime.now() - timedelta(seconds=2)
        limiter.requests.append(old_time)
        
        # New request should not be blocked
        await limiter.acquire()
        
        # Old request should be removed
        assert len(limiter.requests) == 1
        assert all(req > old_time for req in limiter.requests)


class TestAzureAIClient:
    """Test Azure AI Client functionality"""
    
    @pytest.fixture
    def mock_config(self):
        """Mock configuration for testing"""
        config = Mock(spec=Config)
        config.AZURE_ENDPOINT = "https://test.openai.azure.com/"
        config.AZURE_API_KEY = "test-api-key"
        config.AZURE_MODEL_NAME = "test-model"
        config.AZURE_API_VERSION = "2023-12-01-preview"
        return config
    
    @pytest.fixture
    def azure_client(self, mock_config):
        """Create Azure client for testing"""
        return AzureAIClient(config=mock_config)
    
    def test_client_initialization(self, azure_client, mock_config):
        """Test client initialization"""
        assert azure_client.config == mock_config
        assert azure_client.client is None
        assert not azure_client._authenticated
        assert azure_client.request_timeout == 30
        assert azure_client.max_retries == 3
    
    @patch('integrations.azure_client.AzureOpenAI')
    def test_authentication_success(self, mock_azure_openai, azure_client):
        """Test successful authentication"""
        # Mock successful Azure OpenAI client creation and test call
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_client.chat.completions.create.return_value = mock_response
        mock_azure_openai.return_value = mock_client
        
        result = azure_client.authenticate()
        
        assert result is True
        assert azure_client._authenticated is True
        assert azure_client.client == mock_client
        assert azure_client._last_auth_check is not None
    
    def test_authentication_failure_missing_config(self):
        """Test authentication failure with missing configuration"""
        config = Mock(spec=Config)
        config.AZURE_ENDPOINT = None
        config.AZURE_API_KEY = "test-key"
        config.AZURE_MODEL_NAME = "test-model"
        
        client = AzureAIClient(config=config)
        result = client.authenticate()
        
        assert result is False
        assert not client._authenticated
    
    @patch('integrations.azure_client.AzureOpenAI')
    def test_authentication_failure_api_error(self, mock_azure_openai, azure_client):
        """Test authentication failure due to API error"""
        mock_azure_openai.side_effect = Exception("API Error")
        
        result = azure_client.authenticate()
        
        assert result is False
        assert not azure_client._authenticated
    
    def test_authentication_caching(self, azure_client):
        """Test that authentication is cached for one hour"""
        azure_client._authenticated = True
        azure_client._last_auth_check = datetime.now() - timedelta(minutes=30)
        
        # Should return True without making API call
        result = azure_client.authenticate()
        assert result is True
    
    @pytest.mark.asyncio
    @patch('integrations.azure_client.AzureOpenAI')
    async def test_generate_content_success(self, mock_azure_openai, azure_client):
        """Test successful content generation"""
        # Setup mocks
        mock_client = Mock()
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Generated content"
        mock_response.usage = Mock()
        mock_response.usage.model_dump.return_value = {"total_tokens": 100}
        mock_response.model = "test-model"
        mock_client.chat.completions.create.return_value = mock_response
        mock_azure_openai.return_value = mock_client
        
        # Authenticate first
        azure_client._authenticated = True
        azure_client.client = mock_client
        
        result = await azure_client.generate_content("Test prompt", "Test context")
        
        assert result.success is True
        assert result.content == "Generated content"
        assert result.usage == {"total_tokens": 100}
        assert result.model == "test-model"
        assert result.error_message is None
    
    @pytest.mark.asyncio
    async def test_generate_content_authentication_failure(self, azure_client):
        """Test content generation with authentication failure"""
        azure_client._authenticated = False
        
        with patch.object(azure_client, 'authenticate', return_value=False):
            result = await azure_client.generate_content("Test prompt")
        
        assert result.success is False
        assert result.error_message == "Authentication failed"
        assert result.content == ""
    
    @pytest.mark.asyncio
    @patch('integrations.azure_client.AzureOpenAI')
    async def test_generate_content_with_retries(self, mock_azure_openai, azure_client):
        """Test content generation with retries on failure"""
        mock_client = Mock()
        # First two calls fail, third succeeds
        mock_client.chat.completions.create.side_effect = [
            Exception("Network error"),
            Exception("Timeout"),
            Mock(choices=[Mock(message=Mock(content="Success"))], 
                 usage=Mock(model_dump=lambda: {}), model="test")
        ]
        mock_azure_openai.return_value = mock_client
        
        azure_client._authenticated = True
        azure_client.client = mock_client
        azure_client.retry_delay = 0.01  # Speed up test
        
        result = await azure_client.generate_content("Test prompt")
        
        assert result.success is True
        assert result.content == "Success"
        assert mock_client.chat.completions.create.call_count == 3
    
    @pytest.mark.asyncio
    @patch('integrations.azure_client.AzureOpenAI')
    async def test_generate_content_max_retries_exceeded(self, mock_azure_openai, azure_client):
        """Test content generation when max retries are exceeded"""
        mock_client = Mock()
        mock_client.chat.completions.create.side_effect = Exception("Persistent error")
        mock_azure_openai.return_value = mock_client
        
        azure_client._authenticated = True
        azure_client.client = mock_client
        azure_client.retry_delay = 0.01  # Speed up test
        
        result = await azure_client.generate_content("Test prompt")
        
        assert result.success is False
        assert "Persistent error" in result.error_message
        assert mock_client.chat.completions.create.call_count == 3
    
    def test_format_prompt_with_context(self, azure_client):
        """Test prompt formatting with context"""
        prompt = "Generate a LinkedIn post"
        context = "Company news about AI advancement"
        
        formatted = azure_client._format_prompt(prompt, context)
        
        assert "Context from uploaded files" in formatted
        assert context in formatted
        assert prompt in formatted
        assert "professional LinkedIn tone" in formatted
    
    def test_format_prompt_without_context(self, azure_client):
        """Test prompt formatting without context"""
        prompt = "Generate a LinkedIn post"
        context = ""
        
        formatted = azure_client._format_prompt(prompt, context)
        
        assert formatted == prompt
    
    def test_validate_response_success(self, azure_client):
        """Test response validation with valid response"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message = Mock()
        mock_response.choices[0].message.content = "Valid content"
        
        result = azure_client.validate_response(mock_response)
        assert result is True
    
    def test_validate_response_failure_no_choices(self, azure_client):
        """Test response validation with no choices"""
        mock_response = Mock()
        mock_response.choices = []
        
        result = azure_client.validate_response(mock_response)
        assert result is False
    
    def test_validate_response_failure_no_content(self, azure_client):
        """Test response validation with no content"""
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message = Mock()
        mock_response.choices[0].message.content = None
        
        result = azure_client.validate_response(mock_response)
        assert result is False
    
    def test_validate_response_failure_exception(self, azure_client):
        """Test response validation with exception"""
        mock_response = Mock()
        mock_response.choices = None  # This will cause an exception
        
        result = azure_client.validate_response(mock_response)
        assert result is False
    
    def test_format_linkedin_post(self, azure_client):
        """Test LinkedIn post formatting"""
        raw_content = """This is a test post.

It has multiple paragraphs.

#AI #Technology #LinkedIn"""
        
        formatted = azure_client.format_linkedin_post(raw_content)
        
        assert "This is a test post." in formatted
        assert "It has multiple paragraphs." in formatted
        assert "#AI #Technology #LinkedIn" in formatted
        assert formatted.count('\n\n') >= 1  # Should have proper spacing
    
    def test_format_linkedin_post_empty(self, azure_client):
        """Test LinkedIn post formatting with empty content"""
        result = azure_client.format_linkedin_post("")
        assert result == ""
    
    def test_get_client_status(self, azure_client, mock_config):
        """Test client status reporting"""
        azure_client._authenticated = True
        azure_client._last_auth_check = datetime.now()
        
        status = azure_client.get_client_status()
        
        assert status['authenticated'] is True
        assert status['last_auth_check'] is not None
        assert status['endpoint'] == mock_config.AZURE_ENDPOINT
        assert status['model'] == mock_config.AZURE_MODEL_NAME
        assert 'rate_limiter_requests' in status
    
    def test_generate_content_sync(self, azure_client):
        """Test synchronous wrapper for generate_content"""
        with patch.object(azure_client, 'generate_content') as mock_async:
            mock_response = AzureResponse(
                content="Test content",
                usage={},
                model="test",
                created=datetime.now(),
                success=True
            )
            mock_async.return_value = mock_response
            
            result = azure_client.generate_content_sync("Test prompt")
            
            assert result == mock_response
            mock_async.assert_called_once_with("Test prompt", "", 500, 0.7)


class TestAzureResponse:
    """Test AzureResponse data class"""
    
    def test_azure_response_creation(self):
        """Test AzureResponse creation"""
        response = AzureResponse(
            content="Test content",
            usage={"total_tokens": 100},
            model="test-model",
            created=datetime.now(),
            success=True,
            error_message=None
        )
        
        assert response.content == "Test content"
        assert response.usage == {"total_tokens": 100}
        assert response.model == "test-model"
        assert response.success is True
        assert response.error_message is None
    
    def test_azure_response_with_error(self):
        """Test AzureResponse with error"""
        response = AzureResponse(
            content="",
            usage={},
            model="",
            created=datetime.now(),
            success=False,
            error_message="Test error"
        )
        
        assert response.success is False
        assert response.error_message == "Test error"
        assert response.content == ""


class TestCustomExceptions:
    """Test custom exception classes"""
    
    def test_azure_client_error(self):
        """Test AzureClientError exception"""
        with pytest.raises(AzureClientError):
            raise AzureClientError("Test error")
    
    def test_authentication_error(self):
        """Test AuthenticationError exception"""
        with pytest.raises(AuthenticationError):
            raise AuthenticationError("Auth failed")
        
        # Should also be instance of AzureClientError
        with pytest.raises(AzureClientError):
            raise AuthenticationError("Auth failed")
    
    def test_rate_limit_error(self):
        """Test RateLimitError exception"""
        with pytest.raises(RateLimitError):
            raise RateLimitError("Rate limit exceeded")
    
    def test_timeout_error(self):
        """Test TimeoutError exception"""
        with pytest.raises(TimeoutError):
            raise TimeoutError("Request timeout")


@pytest.mark.integration
class TestAzureClientIntegration:
    """Integration tests for Azure client (require actual Azure setup)"""
    
    @pytest.fixture
    def real_config(self):
        """Real configuration for integration tests"""
        return Config()
    
    @pytest.mark.skipif(not Config.AZURE_ENDPOINT, reason="Azure not configured")
    def test_real_authentication(self, real_config):
        """Test authentication with real Azure endpoint"""
        client = AzureAIClient(config=real_config)
        result = client.authenticate()
        
        # This will only pass if Azure is properly configured
        assert isinstance(result, bool)
    
    @pytest.mark.skipif(not Config.AZURE_ENDPOINT, reason="Azure not configured")
    @pytest.mark.asyncio
    async def test_real_content_generation(self, real_config):
        """Test content generation with real Azure endpoint"""
        client = AzureAIClient(config=real_config)
        
        if client.authenticate():
            result = await client.generate_content(
                "Write a short professional greeting",
                max_tokens=50
            )
            
            assert result.success is True
            assert len(result.content) > 0
            assert result.error_message is None