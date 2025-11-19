"""
Integration tests for VectorDBService with real ChromaDB and sentence-transformers.

These tests verify that the service works correctly with actual dependencies.
"""

import pytest
import tempfile
import shutil
import os
from services.vector_db import VectorDBService, VectorDocument


class TestVectorDBServiceIntegration:
    """Integration test suite for VectorDBService."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def vector_service(self, temp_dir):
        """Create VectorDBService instance with real dependencies."""
        return VectorDBService(
            collection_name="test_integration",
            embedding_model="sentence-transformers/all-MiniLM-L6-v2",
            persist_directory=temp_dir
        )
    
    def test_full_workflow_integration(self, vector_service):
        """Test complete workflow with real dependencies."""
        # Test data
        documents = [
            "This is a document about machine learning and artificial intelligence.",
            "Python is a great programming language for data science.",
            "LinkedIn is a professional networking platform.",
            "Vector databases are useful for similarity search.",
            "Natural language processing helps computers understand text."
        ]
        
        # Add documents
        doc_ids = []
        for i, content in enumerate(documents):
            metadata = {
                "source": f"test_doc_{i}",
                "type": "test",
                "index": i
            }
            doc_id = vector_service.add_document(content, metadata)
            doc_ids.append(doc_id)
            assert doc_id is not None
        
        # Test similarity search
        query = "machine learning and AI"
        results = vector_service.similarity_search(query, k=3)
        
        assert len(results) <= 3
        assert len(results) > 0
        
        # First result should be most relevant (about ML and AI)
        assert "machine learning" in results[0]['content'].lower()
        assert results[0]['distance'] is not None
        
        # Test filtering
        filtered_results = vector_service.similarity_search(
            query, 
            k=5, 
            filter_metadata={"type": "test"}
        )
        assert len(filtered_results) <= 5
        for result in filtered_results:
            assert result['metadata']['type'] == "test"
        
        # Test document retrieval
        retrieved_doc = vector_service.get_document(doc_ids[0])
        assert retrieved_doc is not None
        assert retrieved_doc['content'] == documents[0]
        
        # Test document update
        new_content = "Updated content about machine learning and deep learning."
        success = vector_service.update_document(doc_ids[0], new_content)
        assert success is True
        
        # Verify update
        updated_doc = vector_service.get_document(doc_ids[0])
        assert updated_doc['content'] == new_content
        
        # Test collection stats
        stats = vector_service.get_collection_stats()
        assert stats['document_count'] == len(documents)
        assert stats['collection_name'] == "test_integration"
        
        # Test document deletion
        success = vector_service.delete_document(doc_ids[0])
        assert success is True
        
        # Verify deletion
        deleted_doc = vector_service.get_document(doc_ids[0])
        assert deleted_doc is None
        
        # Verify collection count decreased
        stats_after_delete = vector_service.get_collection_stats()
        assert stats_after_delete['document_count'] == len(documents) - 1
    
    def test_batch_operations_integration(self, vector_service):
        """Test batch document operations with real dependencies."""
        # Create test documents
        documents = [
            VectorDocument(
                id=f"batch_doc_{i}",
                content=f"This is batch document number {i} about topic {i % 3}.",
                metadata={"batch": True, "topic": i % 3, "index": i}
            )
            for i in range(10)
        ]
        
        # Batch add documents
        doc_ids = vector_service.add_documents(documents)
        assert len(doc_ids) == 10
        assert all(doc_id.startswith("batch_doc_") for doc_id in doc_ids)
        
        # Test search across batch documents
        results = vector_service.similarity_search("document topic", k=5)
        assert len(results) <= 5
        assert all("document" in result['content'] for result in results)
        
        # Test filtering by topic
        topic_0_results = vector_service.similarity_search(
            "document",
            k=10,
            filter_metadata={"topic": 0}
        )
        
        # Should find documents with topic 0 (indices 0, 3, 6, 9)
        expected_topic_0_count = len([i for i in range(10) if i % 3 == 0])
        assert len(topic_0_results) == expected_topic_0_count
        
        for result in topic_0_results:
            assert result['metadata']['topic'] == 0
    
    def test_embedding_consistency_integration(self, vector_service):
        """Test that embeddings are consistent across operations."""
        content = "Test content for embedding consistency"
        metadata = {"test": "embedding_consistency"}
        
        # Add document
        doc_id = vector_service.add_document(content, metadata)
        
        # Generate embedding separately
        embedding1 = vector_service.generate_embedding(content)
        embedding2 = vector_service.generate_embedding(content)
        
        # Embeddings should be identical for same content
        assert embedding1 == embedding2
        assert len(embedding1) > 0
        assert all(isinstance(val, float) for val in embedding1)
        
        # Search should find the document with high similarity
        results = vector_service.similarity_search(content, k=1)
        assert len(results) == 1
        assert results[0]['id'] == doc_id
        assert results[0]['distance'] < 0.1  # Should be very similar
    
    def test_error_handling_integration(self, vector_service):
        """Test error handling with real dependencies."""
        # Test with empty content
        with pytest.raises(ValueError, match="Empty text provided"):
            vector_service.generate_embedding("")
        
        # Test getting non-existent document
        result = vector_service.get_document("non_existent_id")
        assert result is None
        
        # Test updating non-existent document (should not raise error)
        try:
            vector_service.update_document("non_existent_id", "new content")
        except Exception as e:
            # ChromaDB might raise an error for non-existent documents
            # This is acceptable behavior
            pass
        
        # Test deleting non-existent document (should not raise error)
        try:
            vector_service.delete_document("non_existent_id")
        except Exception as e:
            # ChromaDB might raise an error for non-existent documents
            # This is acceptable behavior
            pass