"""
File validation utilities for upload processing.
"""

import os
import mimetypes
from typing import Dict, List, Optional, Tuple
from werkzeug.datastructures import FileStorage


class FileValidationError(Exception):
    """Custom exception for file validation errors."""
    pass


class FileValidator:
    """
    Utility class for validating uploaded files.
    """
    
    # Allowed file extensions and their corresponding MIME types
    ALLOWED_EXTENSIONS = {
        'pdf': ['application/pdf'],
        'txt': ['text/plain'],
        'doc': ['application/msword'],
        'docx': ['application/vnd.openxmlformats-officedocument.wordprocessingml.document'],
        'rtf': ['application/rtf', 'text/rtf'],
        'md': ['text/markdown', 'text/plain']
    }
    
    # Maximum file size in bytes (16MB by default)
    MAX_FILE_SIZE = 16 * 1024 * 1024
    
    # Valid file types for the application
    VALID_FILE_TYPES = ['recommendation', 'speech', 'general', 'document', 'general_document', 'knowledge_base', 'report']
    
    @classmethod
    def validate_file(cls, file: FileStorage, file_type: str, max_size: Optional[int] = None) -> Dict[str, any]:
        """
        Validate an uploaded file.
        
        Args:
            file: The uploaded file object
            file_type: Type of file ('recommendation' or 'speech')
            max_size: Maximum allowed file size in bytes (optional)
            
        Returns:
            Dict containing validation results and file info
            
        Raises:
            FileValidationError: If validation fails
        """
        if max_size is None:
            max_size = cls.MAX_FILE_SIZE
            
        validation_result = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'file_info': {}
        }
        
        try:
            # Check if file exists
            if not file or not file.filename:
                raise FileValidationError("No file provided")
            
            # Validate file type parameter
            if file_type not in cls.VALID_FILE_TYPES:
                raise FileValidationError(f"Invalid file_type: {file_type}. Must be one of {cls.VALID_FILE_TYPES}")
            
            # Get file extension
            filename = file.filename.lower()
            file_extension = cls._get_file_extension(filename)
            
            # Validate file extension
            if file_extension not in cls.ALLOWED_EXTENSIONS:
                raise FileValidationError(f"File extension '{file_extension}' not allowed. Allowed extensions: {list(cls.ALLOWED_EXTENSIONS.keys())}")
            
            # Validate MIME type
            mime_type = file.content_type or mimetypes.guess_type(filename)[0]
            if mime_type not in cls.ALLOWED_EXTENSIONS[file_extension]:
                validation_result['warnings'].append(f"MIME type '{mime_type}' doesn't match expected types for .{file_extension} files")
            
            # Check file size
            file.seek(0, os.SEEK_END)
            file_size = file.tell()
            file.seek(0)  # Reset file pointer
            
            if file_size == 0:
                raise FileValidationError("File is empty")
            
            if file_size > max_size:
                raise FileValidationError(f"File size ({file_size} bytes) exceeds maximum allowed size ({max_size} bytes)")
            
            # Store file information
            validation_result['file_info'] = {
                'filename': file.filename,
                'file_extension': file_extension,
                'mime_type': mime_type,
                'file_size': file_size,
                'file_type': file_type
            }
            
        except FileValidationError as e:
            validation_result['valid'] = False
            validation_result['errors'].append(str(e))
        except Exception as e:
            validation_result['valid'] = False
            validation_result['errors'].append(f"Unexpected error during validation: {str(e)}")
        
        return validation_result
    
    @classmethod
    def _get_file_extension(cls, filename: str) -> str:
        """Extract file extension from filename."""
        return filename.split('.')[-1].lower() if '.' in filename else ''
    
    @classmethod
    def is_text_file(cls, file_extension: str) -> bool:
        """Check if the file extension represents a text-based file."""
        text_extensions = ['txt', 'md', 'rtf']
        return file_extension in text_extensions
    
    @classmethod
    def get_allowed_extensions_for_type(cls, file_type: str) -> List[str]:
        """Get list of allowed extensions for a specific file type."""
        if file_type not in cls.VALID_FILE_TYPES:
            return []
        return list(cls.ALLOWED_EXTENSIONS.keys())
    
    @classmethod
    def validate_filename(cls, filename: str) -> Tuple[bool, List[str]]:
        """
        Validate filename for security and format issues.
        
        Args:
            filename: The filename to validate
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        if not filename:
            errors.append("Filename cannot be empty")
            return False, errors
        
        # Check for dangerous characters
        dangerous_chars = ['..', '/', '\\', ':', '*', '?', '"', '<', '>', '|']
        for char in dangerous_chars:
            if char in filename:
                errors.append(f"Filename contains dangerous character: '{char}'")
        
        # Check filename length
        if len(filename) > 255:
            errors.append("Filename is too long (maximum 255 characters)")
        
        # Check for reserved names (Windows)
        reserved_names = ['CON', 'PRN', 'AUX', 'NUL', 'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9', 'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9']
        name_without_ext = filename.split('.')[0].upper()
        if name_without_ext in reserved_names:
            errors.append(f"Filename uses reserved name: '{name_without_ext}'")
        
        return len(errors) == 0, errors
    
    def validate_upload_file(self, file: FileStorage, file_type: str = None) -> Dict[str, any]:
        """
        Validate an uploaded file for the web interface.
        
        Args:
            file: The uploaded file object
            file_type: Optional file type ('recommendation' or 'speech')
            
        Returns:
            Dict containing validation results and file info
        """
        try:
            if not file or not file.filename:
                return {'valid': False, 'error': 'No file provided'}
            
            # Use the main validation method for consistency
            if file_type and file_type not in self.VALID_FILE_TYPES:
                return {'valid': False, 'error': f'Invalid file_type: {file_type}. Must be one of {self.VALID_FILE_TYPES}'}
            
            # Use default file_type if not provided
            if not file_type:
                file_type = 'recommendation'
            
            validation_result = self.validate_file(file, file_type)
            
            # Return simplified format for API compatibility
            if validation_result['valid']:
                return {
                    'valid': True,
                    'file_info': validation_result['file_info'],
                    'warnings': validation_result.get('warnings', [])
                }
            else:
                return {
                    'valid': False,
                    'error': '; '.join(validation_result['errors'])
                }
            
        except Exception as e:
            return {'valid': False, 'error': f"Validation error: {str(e)}"}