"""
Unit tests for the VectorDBService class.

Tests cover document CRUD operations, embedding generation, similarity search,
and error handling scenarios.
"""

import pytest
import tempfile
import shutil
import os
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from typing import List, Dict, Any

from services.vector_db import VectorDBService, VectorDocument


class TestVectorDBService:
    """Test suite for VectorDBService class."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def mock_embedding_model(self):
        """Mock sentence transformer model."""
        mock_model = Mock()
        mock_model.encode.return_value = [0.1, 0.2, 0.3, 0.4, 0.5]
        mock_model.get_sentence_embedding_dimension.return_value = 5
        return mock_model
    
    @pytest.fixture
    def mock_chroma_client(self):
        """Mock ChromaDB client."""
        mock_client = Mock()
        mock_collection = Mock()
        mock_client.get_or_create_collection.return_value = mock_collection
        mock_client.create_collection.return_value = mock_collection
        mock_collection.count.return_value = 0
        return mock_client, mock_collection
    
    @pytest.fixture
    def vector_service(self, temp_dir, mock_embedding_model, mock_chroma_client):
        """Create VectorDBService instance with mocked dependencies."""
        mock_client, mock_collection = mock_chroma_client
        
        with patch('services.vector_db.SentenceTransformer', return_value=mock_embedding_model), \
             patch('services.vector_db.chromadb.PersistentClient', return_value=mock_client):
            
            service = VectorDBService(
                collection_name="test_collection",
                persist_directory=temp_dir
            )
            service.collection = mock_collection
            return service
    
    def test_initialization_success(self, temp_dir):
        """Test successful initialization of VectorDBService."""
        with patch('services.vector_db.SentenceTransformer') as mock_st, \
             patch('services.vector_db.chromadb.PersistentClient') as mock_client:
            
            mock_model = Mock()
            mock_st.return_value = mock_model
            
            mock_chroma = Mock()
            mock_collection = Mock()
            mock_chroma.get_or_create_collection.return_value = mock_collection
            mock_client.return_value = mock_chroma
            
            service = VectorDBService(persist_directory=temp_dir)
            
            assert service.collection_name == "linkedin_posts"
            assert service.persist_directory == temp_dir
            mock_st.assert_called_once()
            mock_client.assert_called_once()
    
    def test_initialization_embedding_model_failure(self, temp_dir):
        """Test initialization failure when embedding model fails to load."""
        with patch('services.vector_db.SentenceTransformer', side_effect=Exception("Model load failed")):
            with pytest.raises(Exception, match="Model load failed"):
                VectorDBService(persist_directory=temp_dir)
    
    def test_initialization_chromadb_failure(self, temp_dir):
        """Test initialization failure when ChromaDB fails to initialize."""
        with patch('services.vector_db.SentenceTransformer'), \
             patch('services.vector_db.chromadb.PersistentClient', side_effect=Exception("ChromaDB failed")):
            with pytest.raises(Exception, match="ChromaDB failed"):
                VectorDBService(persist_directory=temp_dir)
    
    def test_generate_embedding_success(self, vector_service):
        """Test successful embedding generation."""
        text = "This is a test document"
        embedding = vector_service.generate_embedding(text)
        
        assert embedding == [0.1, 0.2, 0.3, 0.4, 0.5]
        vector_service.embedding_model.encode.assert_called_once_with(text)
    
    def test_generate_embedding_empty_text(self, vector_service):
        """Test embedding generation with empty text."""
        with pytest.raises(ValueError, match="Empty text provided for embedding"):
            vector_service.generate_embedding("")
    
    def test_generate_embedding_whitespace_only(self, vector_service):
        """Test embedding generation with whitespace-only text."""
        with pytest.raises(ValueError, match="Empty text provided for embedding"):
            vector_service.generate_embedding("   \n\t   ")
    
    def test_generate_embedding_model_failure(self, vector_service):
        """Test embedding generation when model fails."""
        vector_service.embedding_model.encode.side_effect = Exception("Model error")
        
        with pytest.raises(Exception, match="Model error"):
            vector_service.generate_embedding("test text")
    
    def test_add_document_success(self, vector_service):
        """Test successful document addition."""
        content = "This is a test document"
        metadata = {"source": "test", "type": "recommendation"}
        
        doc_id = vector_service.add_document(content, metadata)
        
        assert doc_id is not None
        vector_service.collection.add.assert_called_once()
        
        # Verify the call arguments
        call_args = vector_service.collection.add.call_args
        assert call_args[1]['documents'] == [content]
        assert call_args[1]['embeddings'] == [[0.1, 0.2, 0.3, 0.4, 0.5]]
        assert len(call_args[1]['ids']) == 1
        assert call_args[1]['metadatas'][0]['source'] == "test"
        assert call_args[1]['metadatas'][0]['type'] == "recommendation"
        assert 'added_at' in call_args[1]['metadatas'][0]
        assert call_args[1]['metadatas'][0]['content_length'] == len(content)
    
    def test_add_document_with_custom_id(self, vector_service):
        """Test document addition with custom ID."""
        content = "Test content"
        metadata = {"id": "custom_id_123", "source": "test"}
        
        doc_id = vector_service.add_document(content, metadata)
        
        assert doc_id == "custom_id_123"
        call_args = vector_service.collection.add.call_args
        assert call_args[1]['ids'] == ["custom_id_123"]
    
    def test_add_document_collection_failure(self, vector_service):
        """Test document addition when collection add fails."""
        vector_service.collection.add.side_effect = Exception("Collection error")
        
        with pytest.raises(Exception, match="Collection error"):
            vector_service.add_document("test content", {"source": "test"})
    
    def test_add_documents_batch_success(self, vector_service):
        """Test successful batch document addition."""
        documents = [
            VectorDocument(
                id="doc1",
                content="First document",
                metadata={"source": "test1"}
            ),
            VectorDocument(
                id="doc2", 
                content="Second document",
                metadata={"source": "test2"}
            )
        ]
        
        doc_ids = vector_service.add_documents(documents)
        
        assert doc_ids == ["doc1", "doc2"]
        vector_service.collection.add.assert_called_once()
        
        call_args = vector_service.collection.add.call_args
        assert len(call_args[1]['documents']) == 2
        assert len(call_args[1]['embeddings']) == 2
        assert call_args[1]['ids'] == ["doc1", "doc2"]
    
    def test_add_documents_empty_list(self, vector_service):
        """Test batch addition with empty document list."""
        doc_ids = vector_service.add_documents([])
        
        assert doc_ids == []
        vector_service.collection.add.assert_not_called()
    
    def test_add_documents_with_existing_embeddings(self, vector_service):
        """Test batch addition with pre-computed embeddings."""
        documents = [
            VectorDocument(
                id="doc1",
                content="Test content",
                metadata={"source": "test"},
                embedding=[0.9, 0.8, 0.7, 0.6, 0.5]
            )
        ]
        
        vector_service.add_documents(documents)
        
        call_args = vector_service.collection.add.call_args
        assert call_args[1]['embeddings'] == [[0.9, 0.8, 0.7, 0.6, 0.5]]
        # Should not call embedding model since embedding was provided
        vector_service.embedding_model.encode.assert_not_called()
    
    def test_similarity_search_success(self, vector_service):
        """Test successful similarity search."""
        # Mock search results
        vector_service.collection.query.return_value = {
            'ids': [['doc1', 'doc2']],
            'documents': [['First document', 'Second document']],
            'metadatas': [[{'source': 'test1'}, {'source': 'test2'}]],
            'distances': [[0.1, 0.3]]
        }
        
        results = vector_service.similarity_search("test query", k=2)
        
        assert len(results) == 2
        assert results[0]['id'] == 'doc1'
        assert results[0]['content'] == 'First document'
        assert results[0]['metadata']['source'] == 'test1'
        assert results[0]['distance'] == 0.1
        
        vector_service.collection.query.assert_called_once()
        call_args = vector_service.collection.query.call_args
        assert call_args[1]['n_results'] == 2
        assert call_args[1]['query_embeddings'] == [[0.1, 0.2, 0.3, 0.4, 0.5]]
    
    def test_similarity_search_with_filter(self, vector_service):
        """Test similarity search with metadata filter."""
        vector_service.collection.query.return_value = {
            'ids': [['doc1']],
            'documents': [['Filtered document']],
            'metadatas': [[{'source': 'test', 'type': 'recommendation'}]],
            'distances': [[0.1]]
        }
        
        filter_metadata = {"type": "recommendation"}
        results = vector_service.similarity_search("test query", k=5, filter_metadata=filter_metadata)
        
        assert len(results) == 1
        call_args = vector_service.collection.query.call_args
        assert call_args[1]['where'] == filter_metadata
    
    def test_similarity_search_no_results(self, vector_service):
        """Test similarity search with no results."""
        vector_service.collection.query.return_value = {
            'ids': [[]],
            'documents': [[]],
            'metadatas': [[]],
            'distances': [[]]
        }
        
        results = vector_service.similarity_search("test query")
        
        assert results == []
    
    def test_similarity_search_query_failure(self, vector_service):
        """Test similarity search when query fails."""
        vector_service.collection.query.side_effect = Exception("Query failed")
        
        with pytest.raises(Exception, match="Query failed"):
            vector_service.similarity_search("test query")
    
    def test_update_document_success(self, vector_service):
        """Test successful document update."""
        doc_id = "test_doc_id"
        new_content = "Updated content"
        new_metadata = {"source": "updated_test"}
        
        result = vector_service.update_document(doc_id, new_content, new_metadata)
        
        assert result is True
        vector_service.collection.update.assert_called_once()
        
        call_args = vector_service.collection.update.call_args
        assert call_args[1]['ids'] == [doc_id]
        assert call_args[1]['documents'] == [new_content]
        assert call_args[1]['embeddings'] == [[0.1, 0.2, 0.3, 0.4, 0.5]]
        assert call_args[1]['metadatas'][0]['source'] == "updated_test"
        assert 'updated_at' in call_args[1]['metadatas'][0]
    
    def test_update_document_no_metadata(self, vector_service):
        """Test document update without providing metadata."""
        doc_id = "test_doc_id"
        new_content = "Updated content"
        
        result = vector_service.update_document(doc_id, new_content)
        
        assert result is True
        call_args = vector_service.collection.update.call_args
        assert 'updated_at' in call_args[1]['metadatas'][0]
        assert call_args[1]['metadatas'][0]['content_length'] == len(new_content)
    
    def test_update_document_failure(self, vector_service):
        """Test document update when collection update fails."""
        vector_service.collection.update.side_effect = Exception("Update failed")
        
        with pytest.raises(Exception, match="Update failed"):
            vector_service.update_document("doc_id", "content")
    
    def test_delete_document_success(self, vector_service):
        """Test successful document deletion."""
        doc_id = "test_doc_id"
        
        result = vector_service.delete_document(doc_id)
        
        assert result is True
        vector_service.collection.delete.assert_called_once_with(ids=[doc_id])
    
    def test_delete_document_failure(self, vector_service):
        """Test document deletion when collection delete fails."""
        vector_service.collection.delete.side_effect = Exception("Delete failed")
        
        with pytest.raises(Exception, match="Delete failed"):
            vector_service.delete_document("doc_id")
    
    def test_get_document_success(self, vector_service):
        """Test successful document retrieval."""
        doc_id = "test_doc_id"
        vector_service.collection.get.return_value = {
            'documents': ['Test document content'],
            'metadatas': [{'source': 'test', 'type': 'recommendation'}]
        }
        
        result = vector_service.get_document(doc_id)
        
        assert result is not None
        assert result['id'] == doc_id
        assert result['content'] == 'Test document content'
        assert result['metadata']['source'] == 'test'
        
        vector_service.collection.get.assert_called_once_with(
            ids=[doc_id],
            include=['documents', 'metadatas']
        )
    
    def test_get_document_not_found(self, vector_service):
        """Test document retrieval when document doesn't exist."""
        vector_service.collection.get.return_value = {
            'documents': [],
            'metadatas': []
        }
        
        result = vector_service.get_document("nonexistent_id")
        
        assert result is None
    
    def test_get_document_failure(self, vector_service):
        """Test document retrieval when collection get fails."""
        vector_service.collection.get.side_effect = Exception("Get failed")
        
        with pytest.raises(Exception, match="Get failed"):
            vector_service.get_document("doc_id")
    
    def test_get_collection_stats_success(self, vector_service):
        """Test successful collection statistics retrieval."""
        vector_service.collection.count.return_value = 42
        
        stats = vector_service.get_collection_stats()
        
        assert stats['collection_name'] == "test_collection"
        assert stats['document_count'] == 42
        assert stats['embedding_model'] == 5  # mocked dimension
        assert 'persist_directory' in stats
    
    def test_get_collection_stats_failure(self, vector_service):
        """Test collection statistics when count fails."""
        vector_service.collection.count.side_effect = Exception("Count failed")
        
        stats = vector_service.get_collection_stats()
        
        assert 'error' in stats
        assert stats['error'] == "Count failed"
    
    def test_reset_collection_success(self, vector_service, mock_chroma_client):
        """Test successful collection reset."""
        mock_client, mock_collection = mock_chroma_client
        vector_service.client = mock_client
        
        result = vector_service.reset_collection()
        
        assert result is True
        mock_client.delete_collection.assert_called_once_with("test_collection")
        mock_client.create_collection.assert_called_once()
    
    def test_reset_collection_failure(self, vector_service, mock_chroma_client):
        """Test collection reset when delete fails."""
        mock_client, mock_collection = mock_chroma_client
        vector_service.client = mock_client
        mock_client.delete_collection.side_effect = Exception("Reset failed")
        
        with pytest.raises(Exception, match="Reset failed"):
            vector_service.reset_collection()


class TestVectorDocument:
    """Test suite for VectorDocument dataclass."""
    
    def test_vector_document_creation(self):
        """Test VectorDocument creation with all fields."""
        doc = VectorDocument(
            id="test_id",
            content="Test content",
            metadata={"source": "test"},
            embedding=[0.1, 0.2, 0.3]
        )
        
        assert doc.id == "test_id"
        assert doc.content == "Test content"
        assert doc.metadata == {"source": "test"}
        assert doc.embedding == [0.1, 0.2, 0.3]
    
    def test_vector_document_without_embedding(self):
        """Test VectorDocument creation without embedding."""
        doc = VectorDocument(
            id="test_id",
            content="Test content",
            metadata={"source": "test"}
        )
        
        assert doc.embedding is None