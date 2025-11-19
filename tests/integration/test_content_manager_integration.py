"""
Integration tests for the ContentManager service with real file operations and vector database.
"""

import os
import tempfile
import shutil
import pytest
from io import BytesIO
from werkzeug.datastructures import FileStorage

from services.content_manager import ContentManager
from services.vector_db import VectorDBService


class TestContentManagerIntegration:
    """Integration test cases for ContentManager with real dependencies."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def vector_db_dir(self):
        """Create a temporary directory for vector database."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        # Try to cleanup, but don't fail if files are locked (Windows issue)
        try:
            shutil.rmtree(temp_dir)
        except (PermissionError, OSError):
            pass
    
    @pytest.fixture
    def content_manager(self, temp_dir, vector_db_dir):
        """Create a ContentManager instance with real vector database."""
        vector_db = VectorDBService(
            collection_name="test_collection",
            persist_directory=vector_db_dir
        )
        return ContentManager(
            upload_folder=temp_dir,
            vector_db_service=vector_db
        )
    
    @pytest.fixture
    def sample_files(self):
        """Create sample files for testing."""
        files = {}
        
        # Text file
        files['text'] = FileStorage(
            stream=BytesIO(b"This is a sample recommendation text file with multiple sentences. It contains information about a person's skills and achievements."),
            filename="recommendation.txt",
            content_type="text/plain"
        )
        
        # Markdown file
        files['markdown'] = FileStorage(
            stream=BytesIO(b"# Speech Title\n\nThis is a sample speech content with **bold** text and *italic* text.\n\n## Section 1\n\nMore content here."),
            filename="speech.md",
            content_type="text/markdown"
        )
        
        return files
    
    def test_complete_upload_and_processing_workflow(self, content_manager, sample_files):
        """Test the complete workflow from upload to RAG processing."""
        # Upload text file
        upload_result = content_manager.upload_file(sample_files['text'], 'recommendation')
        
        assert upload_result['success'] is True
        file_id = upload_result['file_id']
        
        # Verify file is uploaded but not processed
        file_info = content_manager.get_file_info(file_id)
        assert file_info['processed'] is False
        assert len(file_info['vector_ids']) == 0
        
        # Process file for RAG
        process_result = content_manager.process_file_for_rag(file_id)
        assert process_result is True
        
        # Verify file is now processed
        updated_file_info = content_manager.get_file_info(file_id)
        assert updated_file_info['processed'] is True
        assert len(updated_file_info['vector_ids']) > 0
        
        # Verify vectors were added to database
        vector_db = content_manager.vector_db
        search_results = vector_db.similarity_search("recommendation skills", k=5)
        assert len(search_results) > 0
        
        # Verify search results contain our content
        found_content = any("sample recommendation" in result['content'].lower() 
                          for result in search_results)
        assert found_content
    
    def test_multiple_file_types_workflow(self, content_manager, sample_files):
        """Test workflow with multiple file types."""
        # Upload both files
        text_result = content_manager.upload_file(sample_files['text'], 'recommendation')
        md_result = content_manager.upload_file(sample_files['markdown'], 'speech')
        
        assert text_result['success'] is True
        assert md_result['success'] is True
        
        text_file_id = text_result['file_id']
        md_file_id = md_result['file_id']
        
        # Process both files
        content_manager.process_file_for_rag(text_file_id)
        content_manager.process_file_for_rag(md_file_id)
        
        # Verify both files are processed
        all_files = content_manager.get_uploaded_files()
        assert len(all_files) == 2
        assert all(file_info['processed'] for file_info in all_files)
        
        # Test filtering by file type
        recommendation_files = content_manager.get_uploaded_files(file_type='recommendation')
        speech_files = content_manager.get_uploaded_files(file_type='speech')
        
        assert len(recommendation_files) == 1
        assert len(speech_files) == 1
        assert recommendation_files[0]['file_type'] == 'recommendation'
        assert speech_files[0]['file_type'] == 'speech'
        
        # Test search across both file types
        vector_db = content_manager.vector_db
        search_results = vector_db.similarity_search("speech title", k=10)
        
        # Should find content from markdown file
        found_speech_content = any("speech" in result['content'].lower() 
                                 for result in search_results)
        assert found_speech_content
    
    def test_file_chunking_and_search_accuracy(self, content_manager):
        """Test that large files are properly chunked and searchable."""
        # Create a large text file with distinct sections
        large_content = """
        Section 1: Technical Skills
        The candidate demonstrates exceptional programming abilities in Python, JavaScript, and SQL.
        They have extensive experience with machine learning frameworks including TensorFlow and PyTorch.
        
        Section 2: Leadership Experience  
        As a team lead, they successfully managed a team of 8 developers on multiple projects.
        Their leadership style focuses on mentorship and collaborative problem-solving.
        
        Section 3: Communication Skills
        The candidate excels at presenting complex technical concepts to non-technical stakeholders.
        They have given presentations at industry conferences and written technical documentation.
        
        Section 4: Project Management
        They have experience with Agile methodologies and have led several successful product launches.
        Their project management skills include risk assessment and timeline optimization.
        """ * 5  # Repeat to make it large enough to chunk
        
        large_file = FileStorage(
            stream=BytesIO(large_content.encode('utf-8')),
            filename="large_recommendation.txt",
            content_type="text/plain"
        )
        
        # Upload and process the large file
        upload_result = content_manager.upload_file(large_file, 'recommendation')
        file_id = upload_result['file_id']
        
        process_result = content_manager.process_file_for_rag(file_id, chunk_size=500, chunk_overlap=50)
        assert process_result is True
        
        # Verify file was chunked
        file_info = content_manager.get_file_info(file_id)
        assert file_info['chunk_count'] > 1
        
        # Test search accuracy for different sections
        vector_db = content_manager.vector_db
        
        # Search for technical skills
        tech_results = vector_db.similarity_search("Python programming machine learning", k=3)
        assert len(tech_results) > 0
        tech_content = " ".join([result['content'] for result in tech_results])
        assert "python" in tech_content.lower() or "programming" in tech_content.lower()
        
        # Search for leadership
        leadership_results = vector_db.similarity_search("team lead management", k=3)
        assert len(leadership_results) > 0
        leadership_content = " ".join([result['content'] for result in leadership_results])
        assert "team" in leadership_content.lower() or "lead" in leadership_content.lower()
    
    def test_file_deletion_and_vector_cleanup(self, content_manager, sample_files):
        """Test that file deletion properly removes vectors from database."""
        # Upload and process file
        upload_result = content_manager.upload_file(sample_files['text'], 'recommendation')
        file_id = upload_result['file_id']
        
        content_manager.process_file_for_rag(file_id)
        
        # Verify vectors exist in database
        vector_db = content_manager.vector_db
        initial_search = vector_db.similarity_search("recommendation", k=10)
        initial_count = len(initial_search)
        assert initial_count > 0
        
        # Delete the file
        delete_result = content_manager.delete_file(file_id, remove_from_vector_db=True)
        assert delete_result is True
        
        # Verify file is deleted from metadata
        assert content_manager.get_file_info(file_id) is None
        
        # Verify vectors are removed from database
        final_search = vector_db.similarity_search("recommendation", k=10)
        final_count = len(final_search)
        
        # Should have fewer results (or none if this was the only file)
        assert final_count < initial_count
    
    def test_reprocessing_workflow(self, content_manager, sample_files):
        """Test file reprocessing with different parameters."""
        # Upload and process file with default parameters
        upload_result = content_manager.upload_file(sample_files['text'], 'recommendation')
        file_id = upload_result['file_id']
        
        content_manager.process_file_for_rag(file_id, chunk_size=100, chunk_overlap=20)
        
        # Get initial processing info
        initial_info = content_manager.get_file_info(file_id)
        initial_vector_count = len(initial_info['vector_ids'])
        
        # Reprocess with different parameters
        reprocess_result = content_manager.reprocess_file(file_id, chunk_size=200, chunk_overlap=50)
        assert reprocess_result is True
        
        # Verify reprocessing results
        updated_info = content_manager.get_file_info(file_id)
        assert updated_info['processed'] is True
        
        # Vector count might be different due to different chunking
        new_vector_count = len(updated_info['vector_ids'])
        assert new_vector_count > 0
        
        # Verify search still works
        vector_db = content_manager.vector_db
        search_results = vector_db.similarity_search("sample recommendation", k=5)
        assert len(search_results) > 0
    
    def test_storage_stats_accuracy(self, content_manager, sample_files):
        """Test that storage statistics are accurate."""
        # Initial stats should be empty
        initial_stats = content_manager.get_storage_stats()
        assert initial_stats['total_files'] == 0
        assert initial_stats['processed_files'] == 0
        
        # Upload files
        content_manager.upload_file(sample_files['text'], 'recommendation')
        content_manager.upload_file(sample_files['markdown'], 'speech')
        
        # Check stats after upload
        upload_stats = content_manager.get_storage_stats()
        assert upload_stats['total_files'] == 2
        assert upload_stats['processed_files'] == 0
        assert upload_stats['file_types']['recommendation'] == 1
        assert upload_stats['file_types']['speech'] == 1
        assert upload_stats['total_size'] > 0
        
        # Process one file
        files = content_manager.get_uploaded_files()
        content_manager.process_file_for_rag(files[0]['id'])
        
        # Check stats after processing
        process_stats = content_manager.get_storage_stats()
        assert process_stats['total_files'] == 2
        assert process_stats['processed_files'] == 1
        assert process_stats['total_chunks'] > 0
    
    def test_error_handling_and_recovery(self, content_manager, temp_dir):
        """Test error handling and system recovery."""
        # Create a file that will cause processing errors
        invalid_content = b"\x00\x01\x02\x03"  # Binary content that might cause issues
        invalid_file = FileStorage(
            stream=BytesIO(invalid_content),
            filename="invalid.txt",
            content_type="text/plain"
        )
        
        # Upload should succeed (validation only checks format, not content)
        upload_result = content_manager.upload_file(invalid_file, 'recommendation')
        
        if upload_result['success']:
            file_id = upload_result['file_id']
            
            # Processing might fail due to invalid content
            try:
                content_manager.process_file_for_rag(file_id)
            except Exception:
                # This is expected for invalid content
                pass
            
            # System should still be functional
            stats = content_manager.get_storage_stats()
            assert 'error' not in stats
            
            # Should be able to delete the problematic file
            delete_result = content_manager.delete_file(file_id)
            assert delete_result is True