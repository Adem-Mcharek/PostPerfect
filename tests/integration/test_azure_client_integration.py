"""
Integration test to verify Azure client works with existing Azure helper
"""
import pytest
import asyncio
from unittest.mock import patch, Mock

from integrations.azure_client import AzureAIClient
from azure_openai_helper import AzureOpenAIHelper
from config import Config


class TestAzureClientIntegration:
    """Test integration between new Azure client and existing helper"""
    
    def test_config_compatibility(self):
        """Test that both clients use the same configuration"""
        client = AzureAIClient()
        
        # Test that client uses config values correctly
        assert client.config.AZURE_ENDPOINT == Config.AZURE_ENDPOINT
        assert client.config.AZURE_API_KEY == Config.AZURE_API_KEY
        assert client.config.AZURE_MODEL_NAME == Config.AZURE_MODEL_NAME
        assert client.config.AZURE_API_VERSION == Config.AZURE_API_VERSION
        
        # Test that config validation works
        missing = Config.validate_required_settings()
        assert isinstance(missing, list)
    
    @patch('integrations.azure_client.AzureOpenAI')
    @patch('azure_openai_helper.AzureOpenAI')
    def test_both_clients_can_authenticate(self, mock_helper_azure, mock_client_azure):
        """Test that both clients can authenticate successfully"""
        # Mock successful responses for both
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Test response"
        
        mock_helper_client = Mock()
        mock_helper_client.chat.completions.create.return_value = mock_response
        mock_helper_azure.return_value = mock_helper_client
        
        mock_new_client = Mock()
        mock_new_client.chat.completions.create.return_value = mock_response
        mock_client_azure.return_value = mock_new_client
        
        # Test helper authentication
        helper = AzureOpenAIHelper()
        helper_result = helper.generate_response("Test prompt")
        
        # Test new client authentication
        client = AzureAIClient()
        client_result = client.authenticate()
        
        # Both should work
        assert helper_result == "Test response"
        assert client_result is True
    
    @pytest.mark.asyncio
    @patch('integrations.azure_client.AzureOpenAI')
    async def test_new_client_advanced_features(self, mock_azure):
        """Test that new client provides advanced features not in helper"""
        # Mock successful response
        mock_response = Mock()
        mock_response.choices = [Mock()]
        mock_response.choices[0].message.content = "Advanced response"
        mock_response.usage = Mock()
        mock_response.usage.model_dump.return_value = {"total_tokens": 50}
        mock_response.model = "test-model"
        
        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_azure.return_value = mock_client
        
        client = AzureAIClient()
        client._authenticated = True
        client.client = mock_client
        
        # Test advanced features
        result = await client.generate_content("Test prompt", "Test context")
        
        # New client should provide structured response
        assert result.success is True
        assert result.content == "Advanced response"
        assert result.usage == {"total_tokens": 50}
        assert result.model == "test-model"
        assert result.error_message is None
        
        # Test rate limiting (should not raise error)
        await client.handle_rate_limits()
        
        # Test status monitoring
        status = client.get_client_status()
        assert 'authenticated' in status
        assert 'rate_limiter_requests' in status
    
    def test_migration_path(self):
        """Test that existing code can gradually migrate to new client"""
        # Existing helper usage
        helper = AzureOpenAIHelper()
        
        # New client usage with similar interface
        client = AzureAIClient()
        
        # Both should have similar basic functionality
        assert hasattr(helper, 'generate_response')
        assert hasattr(client, 'generate_content_sync')  # Sync wrapper
        
        # New client provides additional features
        assert hasattr(client, 'authenticate')
        assert hasattr(client, 'get_client_status')
        assert hasattr(client, 'format_linkedin_post')
        
        # Helper doesn't have these advanced features
        assert not hasattr(helper, 'get_client_status')
        assert not hasattr(helper, 'format_linkedin_post')
    
    @patch('integrations.azure_client.AzureOpenAI')
    def test_error_handling_comparison(self, mock_azure):
        """Test that new client has better error handling than helper"""
        # Mock authentication failure
        mock_azure.side_effect = Exception("Authentication failed")
        
        # New client should handle errors gracefully
        client = AzureAIClient()
        result = client.authenticate()
        
        assert result is False  # Should return False, not raise exception
        assert not client._authenticated
        
        # Helper would raise exception (based on its current implementation)
        helper = AzureOpenAIHelper()
        with pytest.raises(Exception):
            # This would fail in helper's __init__ method
            helper.client.chat.completions.create(
                model="test",
                messages=[{"role": "user", "content": "test"}],
                max_tokens=1
            )
    
    def test_configuration_validation(self):
        """Test configuration validation in new client"""
        client = AzureAIClient()
        
        # Test validation method
        missing = Config.validate_required_settings()
        
        # Should return list of missing settings
        assert isinstance(missing, list)
        
        # If settings are missing, authentication should fail
        if missing:
            result = client.authenticate()
            assert result is False
    
    @pytest.mark.asyncio
    async def test_context_formatting_integration(self):
        """Test that context formatting works with content generation"""
        from integrations.prompt_utils import PromptFormatter
        
        # Test context formatting
        context_chunks = [
            {"content": "Test context 1", "metadata": {"source": "file1"}},
            {"content": "Test context 2", "metadata": {"source": "file2"}}
        ]
        
        formatted_context = PromptFormatter.format_rag_context(context_chunks)
        
        # Should format properly
        assert "1. Test context 1 (Source: file1)" in formatted_context
        assert "2. Test context 2 (Source: file2)" in formatted_context
        
        # Test prompt formatting
        prompt = PromptFormatter.format_linkedin_post_prompt(
            "Test query", formatted_context
        )
        
        # Should include context
        assert "Context from your uploaded files" in prompt
        assert "Test context 1" in prompt
        assert "Test query" in prompt