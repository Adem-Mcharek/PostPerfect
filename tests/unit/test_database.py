"""
Unit tests for database utilities and repository patterns.
"""

import unittest
import tempfile
import os
from datetime import datetime
from unittest.mock import patch, MagicMock

from utils.database import (
    DatabaseConnection, DatabaseError, 
    UploadedFileRepository, GeneratedPostRepository, ScrapedPostRepository
)
from models.data_models import UploadedFile, GeneratedPost, ScrapedPost


class TestDatabaseConnection(unittest.TestCase):
    """Test cases for DatabaseConnection utility class."""
    
    def setUp(self):
        """Set up test fixtures with temporary database."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db_path = self.temp_db.name
        self.db_connection = DatabaseConnection(self.db_path)
    
    def tearDown(self):
        """Clean up temporary database file."""
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
    
    def test_database_creation(self):
        """Test that database and tables are created properly."""
        self.assertTrue(os.path.exists(self.db_path))
        
        # Check that tables exist
        with self.db_connection.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            self.assertIn('uploaded_files', tables)
            self.assertIn('generated_posts', tables)
            self.assertIn('scraped_posts', tables)
    
    def test_get_connection_context_manager(self):
        """Test that connection context manager works properly."""
        with self.db_connection.get_connection() as conn:
            self.assertIsNotNone(conn)
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            self.assertEqual(result[0], 1)
    
    def test_database_error_handling(self):
        """Test that database errors are properly handled."""
        # Test that DatabaseError is raised when database operations fail
        # This test verifies the error handling mechanism works correctly
        try:
            invalid_db = DatabaseConnection("/invalid/path/database.db")
            self.fail("Expected DatabaseError to be raised")
        except DatabaseError as e:
            self.assertIn("Database error", str(e))


class TestUploadedFileRepository(unittest.TestCase):
    """Test cases for UploadedFileRepository."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db_path = self.temp_db.name
        self.db_connection = DatabaseConnection(self.db_path)
        self.repository = UploadedFileRepository(self.db_connection)
    
    def tearDown(self):
        """Clean up temporary database file."""
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
    
    def test_create_uploaded_file(self):
        """Test creating an uploaded file record."""
        file = UploadedFile(
            filename="test.pdf",
            file_type="recommendation",
            file_size=1024
        )
        
        file_id = self.repository.create(file)
        
        self.assertEqual(file_id, file.id)
        
        # Verify it was stored correctly
        retrieved_file = self.repository.get_by_id(file_id)
        self.assertIsNotNone(retrieved_file)
        self.assertEqual(retrieved_file.filename, "test.pdf")
        self.assertEqual(retrieved_file.file_type, "recommendation")
        self.assertEqual(retrieved_file.file_size, 1024)
    
    def test_get_by_id_nonexistent(self):
        """Test getting a file that doesn't exist."""
        result = self.repository.get_by_id("nonexistent-id")
        self.assertIsNone(result)
    
    def test_get_all_uploaded_files(self):
        """Test retrieving all uploaded files."""
        file1 = UploadedFile(filename="file1.pdf", file_type="recommendation", file_size=1024)
        file2 = UploadedFile(filename="file2.txt", file_type="speech", file_size=2048)
        
        self.repository.create(file1)
        self.repository.create(file2)
        
        all_files = self.repository.get_all()
        
        self.assertEqual(len(all_files), 2)
        filenames = [f.filename for f in all_files]
        self.assertIn("file1.pdf", filenames)
        self.assertIn("file2.txt", filenames)
    
    def test_get_by_type(self):
        """Test retrieving files by type."""
        file1 = UploadedFile(filename="rec.pdf", file_type="recommendation", file_size=1024)
        file2 = UploadedFile(filename="speech.txt", file_type="speech", file_size=2048)
        file3 = UploadedFile(filename="rec2.pdf", file_type="recommendation", file_size=512)
        
        self.repository.create(file1)
        self.repository.create(file2)
        self.repository.create(file3)
        
        recommendation_files = self.repository.get_by_type("recommendation")
        speech_files = self.repository.get_by_type("speech")
        
        self.assertEqual(len(recommendation_files), 2)
        self.assertEqual(len(speech_files), 1)
        self.assertEqual(speech_files[0].filename, "speech.txt")
    
    def test_update_uploaded_file(self):
        """Test updating an uploaded file record."""
        file = UploadedFile(filename="test.pdf", file_type="recommendation", file_size=1024)
        file_id = self.repository.create(file)
        
        # Update the file
        file.processed = True
        file.vector_ids = ["vec1", "vec2"]
        
        success = self.repository.update(file)
        self.assertTrue(success)
        
        # Verify the update
        updated_file = self.repository.get_by_id(file_id)
        self.assertTrue(updated_file.processed)
        self.assertEqual(updated_file.vector_ids, ["vec1", "vec2"])
    
    def test_delete_uploaded_file(self):
        """Test deleting an uploaded file record."""
        file = UploadedFile(filename="test.pdf", file_type="recommendation", file_size=1024)
        file_id = self.repository.create(file)
        
        # Verify it exists
        self.assertIsNotNone(self.repository.get_by_id(file_id))
        
        # Delete it
        success = self.repository.delete(file_id)
        self.assertTrue(success)
        
        # Verify it's gone
        self.assertIsNone(self.repository.get_by_id(file_id))
    
    def test_delete_nonexistent_file(self):
        """Test deleting a file that doesn't exist."""
        success = self.repository.delete("nonexistent-id")
        self.assertFalse(success)


class TestGeneratedPostRepository(unittest.TestCase):
    """Test cases for GeneratedPostRepository."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db_path = self.temp_db.name
        self.db_connection = DatabaseConnection(self.db_path)
        self.repository = GeneratedPostRepository(self.db_connection)
    
    def tearDown(self):
        """Clean up temporary database file."""
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
    
    def test_create_generated_post(self):
        """Test creating a generated post record."""
        post = GeneratedPost(
            query="Test query",
            generated_content="Generated content",
            rag_sources=["source1", "source2"]
        )
        
        post_id = self.repository.create(post)
        
        self.assertEqual(post_id, post.id)
        
        # Verify it was stored correctly
        retrieved_post = self.repository.get_by_id(post_id)
        self.assertIsNotNone(retrieved_post)
        self.assertEqual(retrieved_post.query, "Test query")
        self.assertEqual(retrieved_post.generated_content, "Generated content")
        self.assertEqual(retrieved_post.rag_sources, ["source1", "source2"])
    
    def test_update_generated_post(self):
        """Test updating a generated post record."""
        post = GeneratedPost(
            query="Test query",
            generated_content="Generated content"
        )
        post_id = self.repository.create(post)
        
        # Update the post
        post.edited_content = "Edited content"
        post.status = "edited"
        
        success = self.repository.update(post)
        self.assertTrue(success)
        
        # Verify the update
        updated_post = self.repository.get_by_id(post_id)
        self.assertEqual(updated_post.edited_content, "Edited content")
        self.assertEqual(updated_post.status, "edited")


class TestScrapedPostRepository(unittest.TestCase):
    """Test cases for ScrapedPostRepository."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        self.db_path = self.temp_db.name
        self.db_connection = DatabaseConnection(self.db_path)
        self.repository = ScrapedPostRepository(self.db_connection)
    
    def tearDown(self):
        """Clean up temporary database file."""
        if os.path.exists(self.db_path):
            os.unlink(self.db_path)
    
    def test_create_scraped_post(self):
        """Test creating a scraped post record."""
        post = ScrapedPost(
            source_url="https://linkedin.com/post/123",
            content="Scraped content",
            author="Test Author",
            engagement_metrics={"likes": 10, "comments": 5}
        )
        
        post_id = self.repository.create(post)
        
        self.assertEqual(post_id, post.id)
        
        # Verify it was stored correctly
        retrieved_post = self.repository.get_by_id(post_id)
        self.assertIsNotNone(retrieved_post)
        self.assertEqual(retrieved_post.source_url, "https://linkedin.com/post/123")
        self.assertEqual(retrieved_post.content, "Scraped content")
        self.assertEqual(retrieved_post.author, "Test Author")
        self.assertEqual(retrieved_post.engagement_metrics, {"likes": 10, "comments": 5})
    
    def test_get_all_scraped_posts(self):
        """Test retrieving all scraped posts."""
        post1 = ScrapedPost(content="Content 1", author="Author 1", source_url="url1")
        post2 = ScrapedPost(content="Content 2", author="Author 2", source_url="url2")
        
        self.repository.create(post1)
        self.repository.create(post2)
        
        all_posts = self.repository.get_all()
        
        self.assertEqual(len(all_posts), 2)
        contents = [p.content for p in all_posts]
        self.assertIn("Content 1", contents)
        self.assertIn("Content 2", contents)


if __name__ == '__main__':
    unittest.main()