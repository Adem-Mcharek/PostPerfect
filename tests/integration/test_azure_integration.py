"""
Integration tests for Azure AI Client
Tests real Azure API integration, rate limiting behavior, and error scenarios
"""
import pytest
import asyncio
import time
from unittest.mock import patch, Mock
from datetime import datetime

from integrations.azure_client import AzureAIClient, AzureResponse, RateLimitError
from config import Config


class TestAzureIntegration:
    """Integration tests for Azure AI client"""
    
    @pytest.fixture
    def azure_client(self):
        """Create Azure client for integration testing"""
        return AzureAIClient()
    
    @pytest.fixture
    def mock_azure_client(self):
        """Create Azure client with mocked Azure OpenAI for controlled testing"""
        client = AzureAIClient()
        
        # Mock the Azure OpenAI client
        mock_openai_client = Mock()
        client.client = mock_openai_client
        client._authenticated = True
        
        return client, mock_openai_client
    
    def test_client_initialization_with_config_validation(self):
        """Test client initialization and configuration validation"""
        client = AzureAIClient()
        
        # Test configuration validation
        missing_settings = Config.validate_required_settings()
        
        # If settings are missing, authentication should fail gracefully
        if missing_settings:
            assert not client.authenticate()
        else:
            # If all settings are present, authentication might succeed
            result = client.authenticate()
            assert isinstance(result, bool)
    
    @pytest.mark.asyncio
    async def test_rate_limiting_behavior(self, mock_azure_client):
        """Test rate limiting behavior with multiple concurrent requests"""
        client, mock_openai_client = mock_azure_client
        
        # Configure rate limiter for testing
        client.rate_limiter.max_requests = 3
        client.rate_limiter.time_window = 2
        
        # Mock successful responses
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Test response"
        mock_response.usage = Mock()
        mock_response.usage.model_dump.return_value = {"total_tokens": 10}
        mock_response.model = "test-model"
        mock_openai_client.chat.completions.create.return_value = mock_response
        
        # Make multiple concurrent requests
        start_time = time.time()
        tasks = [
            client.generate_content(f"Test prompt {i}")
            for i in range(5)
        ]
        
        results = await asyncio.gather(*tasks)
        end_time = time.time()
        
        # All requests should succeed
        assert all(result.success for result in results)
        
        # Should have taken some time due to rate limiting
        assert end_time - start_time >= 1.0  # At least 1 second delay
    
    @pytest.mark.asyncio
    async def test_error_handling_and_retries(self, mock_azure_client):
        """Test error handling and retry mechanism"""
        client, mock_openai_client = mock_azure_client
        client.retry_delay = 0.1  # Speed up test
        
        # Configure mock to fail twice, then succeed
        mock_openai_client.chat.completions.create.side_effect = [
            Exception("Network timeout"),
            Exception("Service unavailable"),
            Mock(
                choices=[Mock(message=Mock(content="Success after retries"))],
                usage=Mock(model_dump=lambda: {"total_tokens": 15}),
                model="test-model"
            )
        ]
        
        result = await client.generate_content("Test prompt with retries")
        
        # Should succeed after retries
        assert result.success is True
        assert result.content == "Success after retries"
        assert result.usage == {"total_tokens": 15}
        
        # Should have made 3 attempts
        assert mock_openai_client.chat.completions.create.call_count == 3
    
    @pytest.mark.asyncio
    async def test_timeout_handling(self, mock_azure_client):
        """Test timeout handling for long-running requests"""
        client, mock_openai_client = mock_azure_client
        client.request_timeout = 0.1  # Very short timeout for testing
        
        # Mock a timeout exception
        mock_openai_client.chat.completions.create.side_effect = Exception("Request timeout")
        
        result = await client.generate_content("Test prompt")
        
        assert result.success is False
        assert "timeout" in result.error_message.lower()
    
    def test_prompt_formatting_with_various_contexts(self, azure_client):
        """Test prompt formatting with different types of context"""
        test_cases = [
            {
                "prompt": "Write a LinkedIn post about AI",
                "context": "Recent breakthrough in machine learning at our company",
                "expected_elements": ["Context from uploaded files", "machine learning", "LinkedIn post about AI"]
            },
            {
                "prompt": "Create a professional update",
                "context": "",
                "expected_elements": ["Create a professional update"]
            },
            {
                "prompt": "Share industry insights",
                "context": "ITU published new telecommunications standards\nAI adoption increasing in telecom sector",
                "expected_elements": ["ITU published", "telecommunications standards", "Share industry insights"]
            }
        ]
        
        for case in test_cases:
            formatted = azure_client._format_prompt(case["prompt"], case["context"])
            
            for element in case["expected_elements"]:
                assert element in formatted
    
    def test_response_validation_edge_cases(self, azure_client):
        """Test response validation with various edge cases"""
        # Test with None response
        assert not azure_client.validate_response(None)
        
        # Test with empty response object
        empty_response = Mock()
        empty_response.choices = []
        assert not azure_client.validate_response(empty_response)
        
        # Test with response missing message
        no_message_response = Mock()
        no_message_response.choices = [Mock()]
        no_message_response.choices[0].message = None
        assert not azure_client.validate_response(no_message_response)
        
        # Test with response having empty content
        empty_content_response = Mock()
        empty_content_response.choices = [Mock()]
        empty_content_response.choices[0].message = Mock()
        empty_content_response.choices[0].message.content = ""
        assert not azure_client.validate_response(empty_content_response)
        
        # Test with valid response
        valid_response = Mock()
        valid_response.choices = [Mock()]
        valid_response.choices[0].message = Mock()
        valid_response.choices[0].message.content = "Valid content"
        assert azure_client.validate_response(valid_response)
    
    def test_linkedin_post_formatting_edge_cases(self, azure_client):
        """Test LinkedIn post formatting with various content types"""
        test_cases = [
            {
                "input": "Simple post without formatting",
                "expected_contains": ["Simple post without formatting"]
            },
            {
                "input": "Post with\n\nmultiple\n\nparagraphs",
                "expected_contains": ["Post with", "multiple", "paragraphs"]
            },
            {
                "input": "Post with hashtags\n\n#AI #Technology #Innovation",
                "expected_contains": ["Post with hashtags", "#AI #Technology #Innovation"]
            },
            {
                "input": "- Bullet point 1\n- Bullet point 2\n- Bullet point 3",
                "expected_contains": ["Bullet point 1", "Bullet point 2", "Bullet point 3"]
            },
            {
                "input": "",
                "expected_result": ""
            }
        ]
        
        for case in test_cases:
            result = azure_client.format_linkedin_post(case["input"])
            
            if "expected_result" in case:
                assert result == case["expected_result"]
            else:
                for expected in case["expected_contains"]:
                    assert expected in result
    
    @pytest.mark.asyncio
    async def test_concurrent_authentication_attempts(self):
        """Test concurrent authentication attempts"""
        clients = [AzureAIClient() for _ in range(3)]
        
        # Mock successful authentication for all clients
        with patch('integrations.azure_client.AzureOpenAI') as mock_azure:
            mock_client = Mock()
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_client.chat.completions.create.return_value = mock_response
            mock_azure.return_value = mock_client
            
            # Attempt authentication concurrently
            auth_tasks = [
                asyncio.create_task(asyncio.to_thread(client.authenticate))
                for client in clients
            ]
            
            results = await asyncio.gather(*auth_tasks)
            
            # All authentications should succeed or fail consistently
            assert all(isinstance(result, bool) for result in results)
    
    def test_client_status_monitoring(self, azure_client):
        """Test client status monitoring functionality"""
        # Initial status
        status = azure_client.get_client_status()
        
        assert 'authenticated' in status
        assert 'last_auth_check' in status
        assert 'endpoint' in status
        assert 'model' in status
        assert 'rate_limiter_requests' in status
        
        # Status after authentication attempt
        azure_client.authenticate()  # This might fail, but should update status
        
        updated_status = azure_client.get_client_status()
        assert isinstance(updated_status['authenticated'], bool)
    
    @pytest.mark.asyncio
    async def test_context_integration_with_generation(self, mock_azure_client):
        """Test context integration in content generation"""
        client, mock_openai_client = mock_azure_client
        
        # Mock response that we can verify includes context
        def mock_create(**kwargs):
            messages = kwargs.get('messages', [])
            user_message = next((msg for msg in messages if msg['role'] == 'user'), {})
            content = user_message.get('content', '')
            
            # Verify context is included in the prompt
            assert 'Context from uploaded files' in content
            assert 'test context data' in content
            assert 'generate a post' in content
            
            mock_response = Mock()
            mock_response.choices = [Mock()]
            mock_response.choices[0].message.content = f"Generated content based on: {content[:50]}..."
            mock_response.usage = Mock()
            mock_response.usage.model_dump.return_value = {"total_tokens": 25}
            mock_response.model = "test-model"
            return mock_response
        
        mock_openai_client.chat.completions.create.side_effect = mock_create
        
        result = await client.generate_content(
            "generate a post",
            "test context data from uploaded files"
        )
        
        assert result.success is True
        assert "Generated content based on" in result.content
    
    @pytest.mark.asyncio
    async def test_error_recovery_scenarios(self, mock_azure_client):
        """Test various error recovery scenarios"""
        client, mock_openai_client = mock_azure_client
        
        error_scenarios = [
            ("Network error", "network"),
            ("Rate limit exceeded", "rate limit"),
            ("Authentication failed", "auth"),
            ("Service unavailable", "service"),
            ("Invalid request format", "request")
        ]
        
        for error_message, error_type in error_scenarios:
            # Reset mock
            mock_openai_client.reset_mock()
            mock_openai_client.chat.completions.create.side_effect = Exception(error_message)
            
            result = await client.generate_content(f"Test prompt for {error_type}")
            
            assert result.success is False
            assert error_message.lower() in result.error_message.lower()
    
    def test_synchronous_wrapper_functionality(self, mock_azure_client):
        """Test synchronous wrapper for async methods"""
        client, mock_openai_client = mock_azure_client
        
        # Mock successful response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Sync test response"
        mock_response.usage = Mock()
        mock_response.usage.model_dump.return_value = {"total_tokens": 20}
        mock_response.model = "test-model"
        mock_openai_client.chat.completions.create.return_value = mock_response
        
        # Test synchronous call
        result = client.generate_content_sync("Test sync prompt")
        
        assert result.success is True
        assert result.content == "Sync test response"
        assert result.usage == {"total_tokens": 20}


@pytest.mark.slow
class TestAzurePerformance:
    """Performance tests for Azure client"""
    
    @pytest.mark.asyncio
    async def test_rate_limiter_performance(self):
        """Test rate limiter performance with many requests"""
        from integrations.azure_client import RateLimiter
        
        limiter = RateLimiter(max_requests=100, time_window=60)
        
        start_time = time.time()
        
        # Make 50 requests (within limit)
        tasks = [limiter.acquire() for _ in range(50)]
        await asyncio.gather(*tasks)
        
        end_time = time.time()
        
        # Should be fast since within rate limit
        assert end_time - start_time < 1.0
        assert len(limiter.requests) == 50
    
    @pytest.mark.asyncio
    async def test_concurrent_generation_performance(self, mock_azure_client):
        """Test performance with concurrent content generation"""
        client, mock_openai_client = mock_azure_client
        
        # Mock fast responses
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Fast response"
        mock_response.usage = Mock()
        mock_response.usage.model_dump.return_value = {"total_tokens": 5}
        mock_response.model = "test-model"
        mock_openai_client.chat.completions.create.return_value = mock_response
        
        # Disable rate limiting for performance test
        client.rate_limiter.max_requests = 1000
        
        start_time = time.time()
        
        # Generate 10 concurrent requests
        tasks = [
            client.generate_content(f"Performance test {i}")
            for i in range(10)
        ]
        
        results = await asyncio.gather(*tasks)
        
        end_time = time.time()
        
        # All should succeed
        assert all(result.success for result in results)
        
        # Should complete reasonably quickly
        assert end_time - start_time < 5.0