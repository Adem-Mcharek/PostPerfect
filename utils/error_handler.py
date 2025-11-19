"""
Error handling utilities for LinkedIn Post Generator application.
"""
import logging
import traceback
from typing import Dict, Any, Optional
from enum import Enum


class ErrorCategory(Enum):
    """Error categories for classification."""
    FILE_UPLOAD = "file_upload"
    AI_MODEL = "ai_model"
    SCRAPING = "scraping"
    DATABASE = "database"
    VALIDATION = "validation"
    AUTHENTICATION = "authentication"
    NETWORK = "network"
    SYSTEM = "system"


class ErrorHandler:
    """Centralized error handling and logging."""
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger('linkedin_post_generator')
    
    def handle_error(
        self,
        error: Exception,
        category: ErrorCategory,
        context: Optional[Dict[str, Any]] = None,
        user_message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Handle and log errors with context.
        
        Args:
            error: The exception that occurred
            category: Error category for classification
            context: Additional context information
            user_message: User-friendly error message
            
        Returns:
            Error response dictionary
        """
        error_id = self._generate_error_id()
        context = context or {}
        
        # Log the error with full details
        self.logger.error(
            f"Error {error_id} [{category.value}]: {str(error)}",
            extra={
                'error_id': error_id,
                'category': category.value,
                'context': context,
                'traceback': traceback.format_exc()
            }
        )
        
        # Return user-friendly response
        return {
            'error': True,
            'error_id': error_id,
            'category': category.value,
            'message': user_message or self._get_default_message(category),
            'details': str(error) if self._should_expose_details(category) else None
        }
    
    def handle_upload_error(self, error: Exception, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Handle file upload errors."""
        user_messages = {
            'FileNotFoundError': 'The uploaded file could not be found.',
            'PermissionError': 'Permission denied while processing the file.',
            'OSError': 'File system error occurred during upload.',
            'ValueError': 'Invalid file format or content.'
        }
        
        user_message = user_messages.get(type(error).__name__, 'File upload failed.')
        
        return self.handle_error(
            error,
            ErrorCategory.FILE_UPLOAD,
            context,
            user_message
        )
    
    def handle_ai_model_error(self, error: Exception, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Handle AI model integration errors."""
        user_messages = {
            'ConnectionError': 'Unable to connect to AI service. Please try again later.',
            'TimeoutError': 'AI service request timed out. Please try again.',
            'AuthenticationError': 'Authentication failed with AI service.',
            'RateLimitError': 'Rate limit exceeded. Please wait before trying again.'
        }
        
        user_message = user_messages.get(type(error).__name__, 'AI service error occurred.')
        
        return self.handle_error(
            error,
            ErrorCategory.AI_MODEL,
            context,
            user_message
        )
    
    def handle_scraping_error(self, error: Exception, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Handle web scraping errors."""
        user_message = 'Content scraping encountered an issue. This may affect content recommendations.'
        
        return self.handle_error(
            error,
            ErrorCategory.SCRAPING,
            context,
            user_message
        )
    
    def handle_database_error(self, error: Exception, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Handle database operation errors."""
        user_message = 'Database operation failed. Please try again.'
        
        return self.handle_error(
            error,
            ErrorCategory.DATABASE,
            context,
            user_message
        )
    
    def handle_validation_error(self, error: Exception, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Handle validation errors."""
        return self.handle_error(
            error,
            ErrorCategory.VALIDATION,
            context,
            str(error)  # Validation errors are usually user-friendly
        )
    
    def handle_general_error(self, error: Exception, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Handle general errors."""
        return self.handle_error(
            error,
            ErrorCategory.SYSTEM,
            context,
            'An unexpected error occurred. Please try again.'
        )
    
    def _generate_error_id(self) -> str:
        """Generate unique error ID for tracking."""
        import uuid
        return str(uuid.uuid4())[:8]
    
    def _get_default_message(self, category: ErrorCategory) -> str:
        """Get default user message for error category."""
        messages = {
            ErrorCategory.FILE_UPLOAD: 'File upload failed.',
            ErrorCategory.AI_MODEL: 'AI service error occurred.',
            ErrorCategory.SCRAPING: 'Content scraping error occurred.',
            ErrorCategory.DATABASE: 'Database error occurred.',
            ErrorCategory.VALIDATION: 'Validation error occurred.',
            ErrorCategory.AUTHENTICATION: 'Authentication failed.',
            ErrorCategory.NETWORK: 'Network error occurred.',
            ErrorCategory.SYSTEM: 'System error occurred.'
        }
        return messages.get(category, 'An unexpected error occurred.')
    
    def _should_expose_details(self, category: ErrorCategory) -> bool:
        """Determine if error details should be exposed to user."""
        # Only expose details for validation errors
        return category == ErrorCategory.VALIDATION


# Global error handler instance
error_handler = ErrorHandler()