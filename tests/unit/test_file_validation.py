"""
Unit tests for file validation utilities.
"""

import unittest
from unittest.mock import Mock, patch
from io import BytesIO
from werkzeug.datastructures import FileStorage

from utils.file_validation import FileValidator, FileValidationError


class TestFileValidator(unittest.TestCase):
    """Test cases for FileValidator utility class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.validator = FileValidator()
    
    def _create_mock_file(self, filename: str, content: bytes = b"test content", content_type: str = None):
        """Helper method to create mock FileStorage objects."""
        file_obj = BytesIO(content)
        return FileStorage(
            stream=file_obj,
            filename=filename,
            content_type=content_type
        )
    
    def test_validate_valid_pdf_file(self):
        """Test validation of a valid PDF file."""
        mock_file = self._create_mock_file("test.pdf", b"PDF content", "application/pdf")
        
        result = FileValidator.validate_file(mock_file, "recommendation")
        
        self.assertTrue(result['valid'])
        self.assertEqual(len(result['errors']), 0)
        self.assertEqual(result['file_info']['filename'], "test.pdf")
        self.assertEqual(result['file_info']['file_extension'], "pdf")
        self.assertEqual(result['file_info']['file_type'], "recommendation")
    
    def test_validate_valid_txt_file(self):
        """Test validation of a valid text file."""
        mock_file = self._create_mock_file("speech.txt", b"Text content", "text/plain")
        
        result = FileValidator.validate_file(mock_file, "speech")
        
        self.assertTrue(result['valid'])
        self.assertEqual(len(result['errors']), 0)
        self.assertEqual(result['file_info']['file_extension'], "txt")
        self.assertEqual(result['file_info']['file_type'], "speech")
    
    def test_validate_no_file_provided(self):
        """Test validation when no file is provided."""
        result = FileValidator.validate_file(None, "recommendation")
        
        self.assertFalse(result['valid'])
        self.assertIn("No file provided", result['errors'][0])
    
    def test_validate_empty_filename(self):
        """Test validation with empty filename."""
        mock_file = self._create_mock_file("", b"content")
        
        result = FileValidator.validate_file(mock_file, "recommendation")
        
        self.assertFalse(result['valid'])
        self.assertIn("No file provided", result['errors'][0])
    
    def test_validate_invalid_file_type(self):
        """Test validation with invalid file_type parameter."""
        mock_file = self._create_mock_file("test.pdf", b"content")
        
        result = FileValidator.validate_file(mock_file, "invalid_type")
        
        self.assertFalse(result['valid'])
        self.assertIn("Invalid file_type", result['errors'][0])
    
    def test_validate_invalid_extension(self):
        """Test validation with invalid file extension."""
        mock_file = self._create_mock_file("test.exe", b"content")
        
        result = FileValidator.validate_file(mock_file, "recommendation")
        
        self.assertFalse(result['valid'])
        self.assertIn("File extension 'exe' not allowed", result['errors'][0])
    
    def test_validate_empty_file(self):
        """Test validation of empty file."""
        mock_file = self._create_mock_file("test.pdf", b"")
        
        result = FileValidator.validate_file(mock_file, "recommendation")
        
        self.assertFalse(result['valid'])
        self.assertIn("File is empty", result['errors'][0])
    
    def test_validate_file_too_large(self):
        """Test validation of file that exceeds size limit."""
        large_content = b"x" * (17 * 1024 * 1024)  # 17MB
        mock_file = self._create_mock_file("large.pdf", large_content)
        
        result = FileValidator.validate_file(mock_file, "recommendation")
        
        self.assertFalse(result['valid'])
        self.assertIn("File size", result['errors'][0])
        self.assertIn("exceeds maximum", result['errors'][0])
    
    def test_validate_file_with_custom_size_limit(self):
        """Test validation with custom size limit."""
        content = b"x" * 1024  # 1KB
        mock_file = self._create_mock_file("test.pdf", content)
        
        # Set limit to 512 bytes
        result = FileValidator.validate_file(mock_file, "recommendation", max_size=512)
        
        self.assertFalse(result['valid'])
        self.assertIn("exceeds maximum", result['errors'][0])
    
    def test_validate_mime_type_mismatch_warning(self):
        """Test that MIME type mismatch generates warning."""
        # PDF file with wrong MIME type
        mock_file = self._create_mock_file("test.pdf", b"content", "text/plain")
        
        result = FileValidator.validate_file(mock_file, "recommendation")
        
        self.assertTrue(result['valid'])  # Should still be valid
        self.assertEqual(len(result['warnings']), 1)
        self.assertIn("MIME type", result['warnings'][0])
    
    def test_get_file_extension(self):
        """Test file extension extraction."""
        self.assertEqual(FileValidator._get_file_extension("test.pdf"), "pdf")
        self.assertEqual(FileValidator._get_file_extension("document.docx"), "docx")
        self.assertEqual(FileValidator._get_file_extension("file.TXT"), "txt")  # Should be lowercase
        self.assertEqual(FileValidator._get_file_extension("noextension"), "")
    
    def test_is_text_file(self):
        """Test text file detection."""
        self.assertTrue(FileValidator.is_text_file("txt"))
        self.assertTrue(FileValidator.is_text_file("md"))
        self.assertTrue(FileValidator.is_text_file("rtf"))
        self.assertFalse(FileValidator.is_text_file("pdf"))
        self.assertFalse(FileValidator.is_text_file("docx"))
    
    def test_get_allowed_extensions_for_type(self):
        """Test getting allowed extensions for file type."""
        extensions = FileValidator.get_allowed_extensions_for_type("recommendation")
        self.assertIn("pdf", extensions)
        self.assertIn("txt", extensions)
        self.assertIn("docx", extensions)
        
        # Invalid type should return empty list
        invalid_extensions = FileValidator.get_allowed_extensions_for_type("invalid")
        self.assertEqual(invalid_extensions, [])
    
    def test_validate_filename_valid(self):
        """Test filename validation with valid filenames."""
        valid, errors = FileValidator.validate_filename("test.pdf")
        self.assertTrue(valid)
        self.assertEqual(len(errors), 0)
        
        valid, errors = FileValidator.validate_filename("my_document_2023.docx")
        self.assertTrue(valid)
        self.assertEqual(len(errors), 0)
    
    def test_validate_filename_empty(self):
        """Test filename validation with empty filename."""
        valid, errors = FileValidator.validate_filename("")
        self.assertFalse(valid)
        self.assertIn("Filename cannot be empty", errors)
    
    def test_validate_filename_dangerous_characters(self):
        """Test filename validation with dangerous characters."""
        dangerous_filenames = [
            "../test.pdf",
            "test/file.pdf",
            "test\\file.pdf",
            "test:file.pdf",
            "test*file.pdf",
            "test?file.pdf",
            'test"file.pdf',
            "test<file.pdf",
            "test>file.pdf",
            "test|file.pdf"
        ]
        
        for filename in dangerous_filenames:
            valid, errors = FileValidator.validate_filename(filename)
            self.assertFalse(valid, f"Filename '{filename}' should be invalid")
            self.assertTrue(any("dangerous character" in error for error in errors))
    
    def test_validate_filename_too_long(self):
        """Test filename validation with overly long filename."""
        long_filename = "x" * 256 + ".pdf"
        valid, errors = FileValidator.validate_filename(long_filename)
        self.assertFalse(valid)
        self.assertIn("Filename is too long", errors[0])
    
    def test_validate_filename_reserved_names(self):
        """Test filename validation with Windows reserved names."""
        reserved_names = ["CON.pdf", "PRN.txt", "AUX.docx", "NUL.md", "COM1.rtf"]
        
        for filename in reserved_names:
            valid, errors = FileValidator.validate_filename(filename)
            self.assertFalse(valid, f"Filename '{filename}' should be invalid")
            self.assertTrue(any("reserved name" in error for error in errors))
    
    def test_validate_docx_file(self):
        """Test validation of DOCX file."""
        mock_file = self._create_mock_file(
            "document.docx", 
            b"DOCX content", 
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        
        result = FileValidator.validate_file(mock_file, "speech")
        
        self.assertTrue(result['valid'])
        self.assertEqual(result['file_info']['file_extension'], "docx")
    
    def test_validate_markdown_file(self):
        """Test validation of Markdown file."""
        mock_file = self._create_mock_file("readme.md", b"# Markdown content", "text/markdown")
        
        result = FileValidator.validate_file(mock_file, "recommendation")
        
        self.assertTrue(result['valid'])
        self.assertEqual(result['file_info']['file_extension'], "md")


if __name__ == '__main__':
    unittest.main()