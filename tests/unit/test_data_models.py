"""
Unit tests for data models.
"""

import unittest
from datetime import datetime
from models.data_models import UploadedFile, GeneratedPost, ScrapedPost


class TestUploadedFile(unittest.TestCase):
    """Test cases for UploadedFile data model."""
    
    def test_uploaded_file_creation(self):
        """Test creating an UploadedFile instance."""
        file = UploadedFile(
            filename="test.pdf",
            file_type="recommendation",
            file_size=1024
        )
        
        self.assertIsNotNone(file.id)
        self.assertEqual(file.filename, "test.pdf")
        self.assertEqual(file.file_type, "recommendation")
        self.assertEqual(file.file_size, 1024)
        self.assertFalse(file.processed)
        self.assertEqual(file.vector_ids, [])
        self.assertIsInstance(file.upload_date, datetime)
    
    def test_uploaded_file_invalid_type(self):
        """Test that invalid file_type raises ValueError."""
        with self.assertRaises(ValueError):
            UploadedFile(
                filename="test.pdf",
                file_type="invalid_type",
                file_size=1024
            )
    
    def test_uploaded_file_to_dict(self):
        """Test converting UploadedFile to dictionary."""
        file = UploadedFile(
            filename="test.pdf",
            file_type="speech",
            file_size=2048,
            processed=True,
            vector_ids=["vec1", "vec2"]
        )
        
        file_dict = file.to_dict()
        
        self.assertEqual(file_dict['filename'], "test.pdf")
        self.assertEqual(file_dict['file_type'], "speech")
        self.assertEqual(file_dict['file_size'], 2048)
        self.assertTrue(file_dict['processed'])
        self.assertEqual(file_dict['vector_ids'], ["vec1", "vec2"])
        self.assertIn('upload_date', file_dict)
        self.assertIn('id', file_dict)
    
    def test_uploaded_file_from_dict(self):
        """Test creating UploadedFile from dictionary."""
        data = {
            'id': 'test-id',
            'filename': 'test.pdf',
            'file_type': 'recommendation',
            'upload_date': '2023-01-01T12:00:00',
            'file_size': 1024,
            'processed': True,
            'vector_ids': ['vec1']
        }
        
        file = UploadedFile.from_dict(data)
        
        self.assertEqual(file.id, 'test-id')
        self.assertEqual(file.filename, 'test.pdf')
        self.assertEqual(file.file_type, 'recommendation')
        self.assertEqual(file.file_size, 1024)
        self.assertTrue(file.processed)
        self.assertEqual(file.vector_ids, ['vec1'])
        self.assertIsInstance(file.upload_date, datetime)


class TestGeneratedPost(unittest.TestCase):
    """Test cases for GeneratedPost data model."""
    
    def test_generated_post_creation(self):
        """Test creating a GeneratedPost instance."""
        post = GeneratedPost(
            query="Test query",
            generated_content="Generated content",
            rag_sources=["source1", "source2"]
        )
        
        self.assertIsNotNone(post.id)
        self.assertEqual(post.query, "Test query")
        self.assertEqual(post.generated_content, "Generated content")
        self.assertEqual(post.rag_sources, ["source1", "source2"])
        self.assertEqual(post.status, "draft")
        self.assertIsNone(post.edited_content)
        self.assertIsInstance(post.creation_date, datetime)
    
    def test_generated_post_invalid_status(self):
        """Test that invalid status raises ValueError."""
        with self.assertRaises(ValueError):
            GeneratedPost(
                query="Test query",
                generated_content="Generated content",
                status="invalid_status"
            )
    
    def test_generated_post_get_final_content(self):
        """Test getting final content (edited vs generated)."""
        post = GeneratedPost(
            query="Test query",
            generated_content="Generated content"
        )
        
        # Should return generated content when no edited content
        self.assertEqual(post.get_final_content(), "Generated content")
        
        # Should return edited content when available
        post.edited_content = "Edited content"
        self.assertEqual(post.get_final_content(), "Edited content")
    
    def test_generated_post_to_dict(self):
        """Test converting GeneratedPost to dictionary."""
        post = GeneratedPost(
            query="Test query",
            generated_content="Generated content",
            rag_sources=["source1"],
            status="edited",
            edited_content="Edited content"
        )
        
        post_dict = post.to_dict()
        
        self.assertEqual(post_dict['query'], "Test query")
        self.assertEqual(post_dict['generated_content'], "Generated content")
        self.assertEqual(post_dict['rag_sources'], ["source1"])
        self.assertEqual(post_dict['status'], "edited")
        self.assertEqual(post_dict['edited_content'], "Edited content")
        self.assertIn('creation_date', post_dict)
        self.assertIn('id', post_dict)
    
    def test_generated_post_from_dict(self):
        """Test creating GeneratedPost from dictionary."""
        data = {
            'id': 'test-id',
            'query': 'Test query',
            'generated_content': 'Generated content',
            'rag_sources': ['source1'],
            'creation_date': '2023-01-01T12:00:00',
            'edited_content': 'Edited content',
            'status': 'published'
        }
        
        post = GeneratedPost.from_dict(data)
        
        self.assertEqual(post.id, 'test-id')
        self.assertEqual(post.query, 'Test query')
        self.assertEqual(post.generated_content, 'Generated content')
        self.assertEqual(post.rag_sources, ['source1'])
        self.assertEqual(post.edited_content, 'Edited content')
        self.assertEqual(post.status, 'published')
        self.assertIsInstance(post.creation_date, datetime)


class TestScrapedPost(unittest.TestCase):
    """Test cases for ScrapedPost data model."""
    
    def test_scraped_post_creation(self):
        """Test creating a ScrapedPost instance."""
        post = ScrapedPost(
            source_url="https://linkedin.com/post/123",
            content="Scraped content",
            author="Test Author",
            engagement_metrics={"likes": 10, "comments": 5}
        )
        
        self.assertIsNotNone(post.id)
        self.assertEqual(post.source_url, "https://linkedin.com/post/123")
        self.assertEqual(post.content, "Scraped content")
        self.assertEqual(post.author, "Test Author")
        self.assertEqual(post.engagement_metrics, {"likes": 10, "comments": 5})
        self.assertIsInstance(post.post_date, datetime)
        self.assertIsInstance(post.processed_date, datetime)
    
    def test_scraped_post_get_content_hash(self):
        """Test generating content hash for duplicate detection."""
        post1 = ScrapedPost(content="Same content")
        post2 = ScrapedPost(content="Same content")
        post3 = ScrapedPost(content="Different content")
        
        hash1 = post1.get_content_hash()
        hash2 = post2.get_content_hash()
        hash3 = post3.get_content_hash()
        
        self.assertEqual(hash1, hash2)  # Same content should have same hash
        self.assertNotEqual(hash1, hash3)  # Different content should have different hash
        self.assertEqual(len(hash1), 32)  # MD5 hash should be 32 characters
    
    def test_scraped_post_to_dict(self):
        """Test converting ScrapedPost to dictionary."""
        post = ScrapedPost(
            source_url="https://linkedin.com/post/123",
            content="Scraped content",
            author="Test Author",
            engagement_metrics={"likes": 10}
        )
        
        post_dict = post.to_dict()
        
        self.assertEqual(post_dict['source_url'], "https://linkedin.com/post/123")
        self.assertEqual(post_dict['content'], "Scraped content")
        self.assertEqual(post_dict['author'], "Test Author")
        self.assertEqual(post_dict['engagement_metrics'], {"likes": 10})
        self.assertIn('post_date', post_dict)
        self.assertIn('processed_date', post_dict)
        self.assertIn('id', post_dict)
    
    def test_scraped_post_from_dict(self):
        """Test creating ScrapedPost from dictionary."""
        data = {
            'id': 'test-id',
            'source_url': 'https://linkedin.com/post/123',
            'content': 'Scraped content',
            'author': 'Test Author',
            'post_date': '2023-01-01T12:00:00',
            'engagement_metrics': {'likes': 10},
            'processed_date': '2023-01-01T13:00:00'
        }
        
        post = ScrapedPost.from_dict(data)
        
        self.assertEqual(post.id, 'test-id')
        self.assertEqual(post.source_url, 'https://linkedin.com/post/123')
        self.assertEqual(post.content, 'Scraped content')
        self.assertEqual(post.author, 'Test Author')
        self.assertEqual(post.engagement_metrics, {'likes': 10})
        self.assertIsInstance(post.post_date, datetime)
        self.assertIsInstance(post.processed_date, datetime)


if __name__ == '__main__':
    unittest.main()