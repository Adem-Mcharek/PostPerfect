"""
Unit tests for the ContentManager service.
"""

import os
import json
import tempfile
import shutil
import pytest
from unittest.mock import Mock, patch, MagicMock
from werkzeug.datastructures import FileStorage
from io import BytesIO

from services.content_manager import ContentManager, ContentManagerError
from models.data_models import UploadedFile
from services.vector_db import VectorDBService


class TestContentManager:
    """Test cases for ContentManager service."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def mock_vector_db(self):
        """Create a mock vector database service."""
        mock_db = Mock(spec=VectorDBService)
        mock_db.add_document.return_value = "vector_id_123"
        mock_db.delete_document.return_value = True
        return mock_db
    
    @pytest.fixture
    def content_manager(self, temp_dir, mock_vector_db):
        """Create a ContentManager instance for testing."""
        return ContentManager(
            upload_folder=temp_dir,
            vector_db_service=mock_vector_db
        )
    
    @pytest.fixture
    def sample_text_file(self):
        """Create a sample text file for testing."""
        content = "This is a sample text file for testing purposes."
        file_obj = BytesIO(content.encode('utf-8'))
        return FileStorage(
            stream=file_obj,
            filename="test_file.txt",
            content_type="text/plain"
        )
    
    @pytest.fixture
    def sample_large_file(self):
        """Create a large file that exceeds size limits."""
        content = "x" * (20 * 1024 * 1024)  # 20MB
        file_obj = BytesIO(content.encode('utf-8'))
        return FileStorage(
            stream=file_obj,
            filename="large_file.txt",
            content_type="text/plain"
        )
    
    def test_init_creates_directory_structure(self, temp_dir, mock_vector_db):
        """Test that ContentManager creates necessary directory structure."""
        content_manager = ContentManager(
            upload_folder=temp_dir,
            vector_db_service=mock_vector_db
        )
        
        assert os.path.exists(temp_dir)
        assert os.path.exists(os.path.join(temp_dir, 'recommendation'))
        assert os.path.exists(os.path.join(temp_dir, 'speech'))
    
    def test_upload_file_success(self, content_manager, sample_text_file):
        """Test successful file upload."""
        result = content_manager.upload_file(sample_text_file, 'recommendation')
        
        assert result['success'] is True
        assert 'file_id' in result
        assert 'file_info' in result
        assert result['file_info']['filename'] == 'test_file.txt'
        assert result['file_info']['file_type'] == 'recommendation'
        assert result['file_info']['processed'] is False
    
    def test_upload_file_invalid_type(self, content_manager, sample_text_file):
        """Test file upload with invalid file type."""
        result = content_manager.upload_file(sample_text_file, 'invalid_type')
        
        assert result['success'] is False
        assert 'errors' in result
        assert any('Invalid file_type' in error for error in result['errors'])
    
    def test_upload_file_too_large(self, content_manager, sample_large_file):
        """Test file upload that exceeds size limit."""
        result = content_manager.upload_file(sample_large_file, 'recommendation', max_size=1024)
        
        assert result['success'] is False
        assert 'errors' in result
        assert any('exceeds maximum allowed size' in error for error in result['errors'])
    
    def test_upload_file_no_file(self, content_manager):
        """Test file upload with no file provided."""
        empty_file = FileStorage(stream=BytesIO(), filename="")
        result = content_manager.upload_file(empty_file, 'recommendation')
        
        assert result['success'] is False
        assert 'errors' in result
    
    @patch('services.content_manager.ContentManager._extract_text_content')
    def test_process_file_for_rag_success(self, mock_extract, content_manager, sample_text_file):
        """Test successful file processing for RAG."""
        # Upload file first
        upload_result = content_manager.upload_file(sample_text_file, 'recommendation')
        file_id = upload_result['file_id']
        
        # Mock text extraction
        mock_extract.return_value = "This is extracted text content for testing."
        
        # Process file
        result = content_manager.process_file_for_rag(file_id)
        
        assert result is True
        
        # Check that file is marked as processed
        file_info = content_manager.get_file_info(file_id)
        assert file_info['processed'] is True
        assert len(file_info['vector_ids']) > 0
        
        # Verify vector database was called
        content_manager.vector_db.add_document.assert_called()
    
    def test_process_file_for_rag_file_not_found(self, content_manager):
        """Test processing non-existent file."""
        with pytest.raises(ContentManagerError, match="File with ID .* not found"):
            content_manager.process_file_for_rag("non_existent_id")
    
    @patch('services.content_manager.ContentManager._extract_text_content')
    def test_process_file_for_rag_empty_content(self, mock_extract, content_manager, sample_text_file):
        """Test processing file with empty content."""
        # Upload file first
        upload_result = content_manager.upload_file(sample_text_file, 'recommendation')
        file_id = upload_result['file_id']
        
        # Mock empty text extraction
        mock_extract.return_value = ""
        
        # Process file should fail
        with pytest.raises(ContentManagerError, match="No text content found"):
            content_manager.process_file_for_rag(file_id)
    
    def test_get_uploaded_files_empty(self, content_manager):
        """Test getting uploaded files when none exist."""
        files = content_manager.get_uploaded_files()
        assert files == []
    
    def test_get_uploaded_files_with_filter(self, content_manager, sample_text_file):
        """Test getting uploaded files with type filter."""
        # Upload files of different types
        content_manager.upload_file(sample_text_file, 'recommendation')
        
        # Create another file for speech
        speech_file = FileStorage(
            stream=BytesIO(b"Speech content"),
            filename="speech.txt",
            content_type="text/plain"
        )
        content_manager.upload_file(speech_file, 'speech')
        
        # Test filtering
        recommendation_files = content_manager.get_uploaded_files(file_type='recommendation')
        speech_files = content_manager.get_uploaded_files(file_type='speech')
        all_files = content_manager.get_uploaded_files()
        
        assert len(recommendation_files) == 1
        assert len(speech_files) == 1
        assert len(all_files) == 2
        assert recommendation_files[0]['file_type'] == 'recommendation'
        assert speech_files[0]['file_type'] == 'speech'
    
    def test_get_file_info_exists(self, content_manager, sample_text_file):
        """Test getting info for existing file."""
        upload_result = content_manager.upload_file(sample_text_file, 'recommendation')
        file_id = upload_result['file_id']
        
        file_info = content_manager.get_file_info(file_id)
        
        assert file_info is not None
        assert file_info['id'] == file_id
        assert file_info['filename'] == 'test_file.txt'
        assert file_info['exists'] is True
    
    def test_get_file_info_not_exists(self, content_manager):
        """Test getting info for non-existent file."""
        file_info = content_manager.get_file_info("non_existent_id")
        assert file_info is None
    
    def test_delete_file_success(self, content_manager, sample_text_file):
        """Test successful file deletion."""
        # Upload file first
        upload_result = content_manager.upload_file(sample_text_file, 'recommendation')
        file_id = upload_result['file_id']
        
        # Delete file
        result = content_manager.delete_file(file_id)
        
        assert result is True
        assert content_manager.get_file_info(file_id) is None
    
    def test_delete_file_not_found(self, content_manager):
        """Test deleting non-existent file."""
        with pytest.raises(ContentManagerError, match="File with ID .* not found"):
            content_manager.delete_file("non_existent_id")
    
    @patch('services.content_manager.ContentManager._extract_text_content')
    def test_delete_file_with_vectors(self, mock_extract, content_manager, sample_text_file):
        """Test deleting file that has been processed (has vectors)."""
        # Upload and process file
        upload_result = content_manager.upload_file(sample_text_file, 'recommendation')
        file_id = upload_result['file_id']
        
        mock_extract.return_value = "Test content"
        content_manager.process_file_for_rag(file_id)
        
        # Delete file
        result = content_manager.delete_file(file_id, remove_from_vector_db=True)
        
        assert result is True
        # Verify vector database delete was called
        content_manager.vector_db.delete_document.assert_called()
    
    def test_get_storage_stats(self, content_manager, sample_text_file):
        """Test getting storage statistics."""
        # Upload a file
        content_manager.upload_file(sample_text_file, 'recommendation')
        
        stats = content_manager.get_storage_stats()
        
        assert stats['total_files'] == 1
        assert stats['processed_files'] == 0
        assert stats['file_types']['recommendation'] == 1
        assert stats['file_types']['speech'] == 0
        assert stats['total_size'] > 0
    
    def test_split_text_into_chunks(self, content_manager):
        """Test text chunking functionality."""
        text = "This is a long text. " * 100  # Create long text
        chunks = content_manager._split_text_into_chunks(text, chunk_size=100, chunk_overlap=20)
        
        assert len(chunks) > 1
        assert all(len(chunk) <= 120 for chunk in chunks)  # Allow for overlap
    
    def test_split_text_short_text(self, content_manager):
        """Test text chunking with short text."""
        text = "Short text"
        chunks = content_manager._split_text_into_chunks(text, chunk_size=100, chunk_overlap=20)
        
        assert len(chunks) == 1
        assert chunks[0] == text
    
    @patch('builtins.open', side_effect=IOError("File read error"))
    def test_extract_text_content_error(self, mock_open, content_manager):
        """Test text extraction error handling."""
        with pytest.raises(ContentManagerError, match="Failed to extract text content"):
            content_manager._extract_text_content("/fake/path.txt", {'filename': 'test.txt'})
    
    def test_extract_text_content_txt_file(self, content_manager, temp_dir):
        """Test extracting text from .txt file."""
        # Create a test file
        test_file = os.path.join(temp_dir, "test.txt")
        test_content = "This is test content"
        
        with open(test_file, 'w', encoding='utf-8') as f:
            f.write(test_content)
        
        extracted = content_manager._extract_text_content(test_file, {'filename': 'test.txt'})
        assert extracted == test_content
    
    def test_validate_file_integrity(self, content_manager, sample_text_file):
        """Test file integrity validation."""
        # Upload a file
        upload_result = content_manager.upload_file(sample_text_file, 'recommendation')
        
        validation = content_manager.validate_file_integrity()
        
        assert validation['total_files'] == 1
        assert validation['valid_files'] == 1
        assert validation['invalid_files'] == 0
        assert validation['missing_files'] == 0
    
    def test_cleanup_orphaned_files(self, content_manager, sample_text_file):
        """Test cleanup of orphaned files."""
        # Upload a file
        upload_result = content_manager.upload_file(sample_text_file, 'recommendation')
        file_id = upload_result['file_id']
        
        # Manually remove the physical file to create orphaned metadata
        file_info = content_manager.get_file_info(file_id)
        os.remove(file_info['file_path'])
        
        # Run cleanup
        cleanup_result = content_manager.cleanup_orphaned_files()
        
        assert cleanup_result['orphaned_metadata_removed'] == 1
        assert content_manager.get_file_info(file_id) is None
    
    @patch('services.content_manager.ContentManager._extract_text_content')
    def test_reprocess_file(self, mock_extract, content_manager, sample_text_file):
        """Test reprocessing a file."""
        # Upload and process file
        upload_result = content_manager.upload_file(sample_text_file, 'recommendation')
        file_id = upload_result['file_id']
        
        mock_extract.return_value = "Original content"
        content_manager.process_file_for_rag(file_id)
        
        # Get original vector IDs
        original_info = content_manager.get_file_info(file_id)
        original_vector_ids = original_info['vector_ids'].copy()
        
        # Reprocess with different content
        mock_extract.return_value = "New content for reprocessing"
        result = content_manager.reprocess_file(file_id)
        
        assert result is True
        
        # Verify old vectors were deleted and new ones created
        content_manager.vector_db.delete_document.assert_called()
        
        # Check that file has new vector IDs
        new_info = content_manager.get_file_info(file_id)
        assert new_info['processed'] is True
        assert len(new_info['vector_ids']) > 0


class TestContentManagerFileExtraction:
    """Test cases for file content extraction methods."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def content_manager(self, temp_dir):
        """Create a ContentManager instance for testing."""
        mock_vector_db = Mock(spec=VectorDBService)
        return ContentManager(
            upload_folder=temp_dir,
            vector_db_service=mock_vector_db
        )
    
    @patch('PyPDF2.PdfReader')
    def test_extract_pdf_text_success(self, mock_pdf_reader, content_manager):
        """Test successful PDF text extraction."""
        # Mock PDF reader
        mock_page = Mock()
        mock_page.extract_text.return_value = "PDF content"
        mock_reader_instance = Mock()
        mock_reader_instance.pages = [mock_page]
        mock_pdf_reader.return_value = mock_reader_instance
        
        result = content_manager._extract_pdf_text("/fake/path.pdf")
        assert "PDF content" in result
    
    @patch('PyPDF2.PdfReader', side_effect=ImportError())
    def test_extract_pdf_text_no_library(self, mock_pdf_reader, content_manager):
        """Test PDF extraction when PyPDF2 is not installed."""
        with pytest.raises(ContentManagerError, match="PyPDF2 not installed"):
            content_manager._extract_pdf_text("/fake/path.pdf")
    
    @patch('docx.Document')
    def test_extract_docx_text_success(self, mock_document, content_manager):
        """Test successful DOCX text extraction."""
        # Mock document
        mock_paragraph = Mock()
        mock_paragraph.text = "DOCX content"
        mock_doc_instance = Mock()
        mock_doc_instance.paragraphs = [mock_paragraph]
        mock_document.return_value = mock_doc_instance
        
        result = content_manager._extract_docx_text("/fake/path.docx")
        assert "DOCX content" in result
    
    @patch('docx.Document', side_effect=ImportError())
    def test_extract_docx_text_no_library(self, mock_document, content_manager):
        """Test DOCX extraction when python-docx is not installed."""
        with pytest.raises(ContentManagerError, match="python-docx not installed"):
            content_manager._extract_docx_text("/fake/path.docx")
    
    @patch('textract.process')
    def test_extract_doc_text_success(self, mock_textract, content_manager):
        """Test successful DOC text extraction."""
        mock_textract.return_value = b"DOC content"
        
        result = content_manager._extract_doc_text("/fake/path.doc")
        assert result == "DOC content"
    
    @patch('textract.process', side_effect=ImportError())
    def test_extract_doc_text_no_library(self, mock_textract, content_manager):
        """Test DOC extraction when textract is not installed."""
        with pytest.raises(ContentManagerError, match="textract not installed"):
            content_manager._extract_doc_text("/fake/path.doc")
    
    @patch('striprtf.striprtf.rtf_to_text')
    @patch('builtins.open')
    def test_extract_rtf_text_success(self, mock_open, mock_rtf_to_text, content_manager):
        """Test successful RTF text extraction."""
        mock_open.return_value.__enter__.return_value.read.return_value = "RTF content"
        mock_rtf_to_text.return_value = "Extracted RTF content"
        
        result = content_manager._extract_rtf_text("/fake/path.rtf")
        assert result == "Extracted RTF content"
    
    @patch('striprtf.striprtf.rtf_to_text', side_effect=ImportError())
    def test_extract_rtf_text_no_library(self, mock_rtf_to_text, content_manager):
        """Test RTF extraction when striprtf is not installed."""
        with pytest.raises(ContentManagerError, match="striprtf not installed"):
            content_manager._extract_rtf_text("/fake/path.rtf")