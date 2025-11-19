"""
Unit tests for ErrorHandler class and error handling scenarios
"""

import pytest
import logging
from unittest.mock import Mock, patch
from datetime import datetime

from utils.error_handler import ErrorHandler, ErrorCategory, error_handler


class TestErrorHandler:
    """Test cases for ErrorHandler class"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.logger = Mock(spec=logging.Logger)
        self.error_handler = ErrorHandler(self.logger)
    
    def test_handle_error_basic(self):
        """Test basic error handling"""
        error = ValueError("Test error")
        result = self.error_handler.handle_error(
            error, 
            ErrorCategory.VALIDATION,
            context={'test': 'context'}
        )
        
        assert result['error'] is True
        assert result['category'] == 'validation'
        assert 'error_id' in result
        assert result['message'] is not None
        assert self.logger.error.called
    
    def test_handle_upload_error(self):
        """Test file upload error handling"""
        error = FileNotFoundError("File not found")
        result = self.error_handler.handle_upload_error(error)
        
        assert result['error'] is True
        assert result['category'] == 'file_upload'
        assert 'uploaded file could not be found' in result['message'].lower()
    
    def test_handle_ai_model_error(self):
        """Test AI model error handling"""
        error = ConnectionError("Connection failed")
        result = self.error_handler.handle_ai_model_error(error)
        
        assert result['error'] is True
        assert result['category'] == 'ai_model'
        assert 'unable to connect to ai service' in result['message'].lower()
    
    def test_handle_scraping_error(self):
        """Test scraping error handling"""
        error = Exception("Scraping failed")
        result = self.error_handler.handle_scraping_error(error)
        
        assert result['error'] is True
        assert result['category'] == 'scraping'
        assert 'content scraping' in result['message'].lower()
    
    def test_handle_database_error(self):
        """Test database error handling"""
        error = Exception("Database connection failed")
        result = self.error_handler.handle_database_error(error)
        
        assert result['error'] is True
        assert result['category'] == 'database'
        assert 'database operation failed' in result['message'].lower()
    
    def test_handle_validation_error(self):
        """Test validation error handling"""
        error = ValueError("Invalid input")
        result = self.error_handler.handle_validation_error(error)
        
        assert result['error'] is True
        assert result['category'] == 'validation'
        assert result['message'] == 'Invalid input'  # Validation errors expose details
    
    def test_handle_general_error(self):
        """Test general error handling"""
        error = Exception("Unexpected error")
        result = self.error_handler.handle_general_error(error)
        
        assert result['error'] is True
        assert result['category'] == 'system'
        assert 'unexpected error occurred' in result['message'].lower()
    
    def test_error_id_generation(self):
        """Test that error IDs are generated and unique"""
        error = ValueError("Test")
        result1 = self.error_handler.handle_error(error, ErrorCategory.VALIDATION)
        result2 = self.error_handler.handle_error(error, ErrorCategory.VALIDATION)
        
        assert result1['error_id'] != result2['error_id']
        assert len(result1['error_id']) == 8
    
    def test_context_logging(self):
        """Test that context is properly logged"""
        error = ValueError("Test error")
        context = {'operation': 'test_op', 'user_id': '123'}
        
        self.error_handler.handle_error(error, ErrorCategory.VALIDATION, context)
        
        # Verify logger was called with context
        call_args = self.logger.error.call_args
        assert call_args is not None
        assert 'extra' in call_args[1]
        assert call_args[1]['extra']['context'] == context
    
    def test_should_expose_details(self):
        """Test error detail exposure logic"""
        # Validation errors should expose details
        assert self.error_handler._should_expose_details(ErrorCategory.VALIDATION) is True
        
        # Other errors should not expose details
        assert self.error_handler._should_expose_details(ErrorCategory.AI_MODEL) is False
        assert self.error_handler._should_expose_details(ErrorCategory.DATABASE) is False
    
    def test_default_messages(self):
        """Test default error messages for each category"""
        categories_and_messages = [
            (ErrorCategory.FILE_UPLOAD, 'file upload failed'),
            (ErrorCategory.AI_MODEL, 'ai service error'),
            (ErrorCategory.SCRAPING, 'content scraping error'),
            (ErrorCategory.DATABASE, 'database error'),
            (ErrorCategory.VALIDATION, 'validation error'),
            (ErrorCategory.AUTHENTICATION, 'authentication failed'),
            (ErrorCategory.NETWORK, 'network error'),
            (ErrorCategory.SYSTEM, 'system error')
        ]
        
        for category, expected_text in categories_and_messages:
            message = self.error_handler._get_default_message(category)
            assert expected_text in message.lower()


class TestErrorHandlerIntegration:
    """Integration tests for error handler with services"""
    
    def test_global_error_handler_instance(self):
        """Test that global error handler instance exists"""
        assert error_handler is not None
        assert isinstance(error_handler, ErrorHandler)
    
    @patch('utils.error_handler.error_handler')
    def test_content_manager_error_handling(self, mock_error_handler):
        """Test error handling integration with ContentManager"""
        from services.content_manager import ContentManager
        
        # Mock error handler response
        mock_error_handler.handle_database_error.return_value = {
            'error': True,
            'message': 'Database error occurred',
            'error_id': 'test123'
        }
        
        # Create content manager and trigger error scenario
        cm = ContentManager()
        
        # Mock file operations to trigger error
        with patch('os.path.exists', return_value=False):
            with patch('builtins.open', side_effect=FileNotFoundError()):
                result = cm.get_uploaded_files()
        
        # Should return empty list as fallback
        assert result == []
        # Error handler should have been called
        assert mock_error_handler.handle_database_error.called
    
    @patch('utils.error_handler.error_handler')
    def test_post_generator_error_handling(self, mock_error_handler):
        """Test error handling integration with PostGenerator"""
        from services.post_generator import PostGenerator
        
        # Mock error handler response
        mock_error_handler.handle_general_error.return_value = {
            'error': True,
            'message': 'Generation failed',
            'error_id': 'test456'
        }
        
        pg = PostGenerator()
        
        # Test error handling in generate_post
        with patch.object(pg, '_generate_with_azure', side_effect=Exception("Azure failed")):
            result = pg.generate_post("test query")
        
        # Should still succeed with fallback
        assert result['success'] is True
        assert 'fallback' in result.get('generation_method', '')
    
    @patch('utils.error_handler.error_handler')
    def test_azure_client_error_handling(self, mock_error_handler):
        """Test error handling integration with AzureAIClient"""
        from integrations.azure_client import AzureAIClient
        
        # Mock error handler response
        mock_error_handler.handle_ai_model_error.return_value = {
            'error': True,
            'message': 'Authentication failed',
            'error_id': 'test789'
        }
        
        client = AzureAIClient()
        
        # Test authentication error handling
        with patch.object(client, 'client', None):
            with patch('openai.AzureOpenAI', side_effect=Exception("Auth failed")):
                result = client.authenticate()
        
        assert result is False
        assert mock_error_handler.handle_ai_model_error.called
    
    @patch('utils.error_handler.error_handler')
    def test_scraping_service_error_handling(self, mock_error_handler):
        """Test error handling integration with ScrapingService"""
        from services.scraping_service import ScrapingService
        from services.vector_db import VectorDBService
        
        # Mock error handler response
        mock_error_handler.handle_scraping_error.return_value = {
            'error': True,
            'message': 'Scraping failed',
            'error_id': 'test101'
        }
        
        vector_db = Mock(spec=VectorDBService)
        scraping_service = ScrapingService(vector_db, "https://test.com")
        
        # Test scraping error handling
        with patch.object(scraping_service.scraper, 'scrape_company_posts', side_effect=Exception("Scraping failed")):
            result = scraping_service.scrape_itu_posts()
        
        # Should return empty list as fallback
        assert result == []
        assert mock_error_handler.handle_scraping_error.called


class TestErrorHandlerFallbackBehaviors:
    """Test fallback behaviors for external service failures"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.error_handler = ErrorHandler()
    
    def test_vector_db_fallback(self):
        """Test fallback when vector database is unavailable"""
        from services.content_manager import ContentManager
        
        cm = ContentManager()
        
        # Mock vector DB failure
        with patch.object(cm.vector_db, 'add_document', side_effect=Exception("DB unavailable")):
            # Should still allow file upload without vector processing
            with patch('os.path.exists', return_value=False):
                with patch('builtins.open', mock_open_write()):
                    with patch('os.path.getsize', return_value=1000):
                        mock_file = Mock()
                        mock_file.filename = 'test.txt'
                        mock_file.save = Mock()
                        
                        result = cm.upload_file(mock_file, 'recommendation')
        
        # Should succeed even if vector processing fails
        assert result['success'] is True
        assert result['processed'] is False  # But processing should be marked as failed
    
    def test_azure_ai_fallback(self):
        """Test fallback when Azure AI is unavailable"""
        from services.post_generator import PostGenerator
        
        pg = PostGenerator()
        
        # Mock Azure AI failure
        with patch.object(pg, '_generate_with_azure', side_effect=Exception("Azure unavailable")):
            result = pg.generate_post("test query")
        
        # Should succeed with template-based fallback
        assert result['success'] is True
        assert result['generation_method'] == 'fallback'
        assert len(result['content']) > 0
    
    def test_scraping_fallback(self):
        """Test fallback when scraping fails"""
        from services.scraping_service import ScrapingService
        from services.vector_db import VectorDBService
        
        vector_db = Mock(spec=VectorDBService)
        scraping_service = ScrapingService(vector_db, "https://test.com")
        
        # Mock scraping failure
        with patch.object(scraping_service.scraper, 'scrape_company_posts', side_effect=Exception("Network error")):
            result = scraping_service.scrape_itu_posts()
        
        # Should return empty list gracefully
        assert result == []
        # Service should remain operational
        assert scraping_service.health_check() is True


def mock_open_write():
    """Mock for file writing operations"""
    from unittest.mock import mock_open
    return mock_open()


if __name__ == '__main__':
    pytest.main([__file__])