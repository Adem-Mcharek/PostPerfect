"""
Vector Database Service for the LinkedIn Post Generator application.

This service handles document storage, embedding generation, and similarity search
using ChromaDB and sentence-transformers for RAG operations.
"""

# Import telemetry suppression FIRST
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
import suppress_telemetry

import logging
import warnings
from typing import List, Dict, Any, Optional
from datetime import datetime

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import numpy as np
from dataclasses import dataclass
from .cache_service import vector_search_cache


@dataclass
class VectorDocument:
    """
    Data model for vector database documents.
    
    Attributes:
        id: Unique identifier for the document
        content: Text content of the document
        metadata: Additional metadata (source, type, etc.)
        embedding: Vector embedding (optional, generated automatically)
    """
    id: str
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[List[float]] = None


class VectorDBService:
    """
    Service for managing vector database operations including document CRUD,
    embedding generation, and similarity search.
    """
    
    def __init__(self, 
                 collection_name: str = "linkedin_posts",
                 embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
                 persist_directory: str = "./chroma_db"):
        """
        Initialize the VectorDBService.
        
        Args:
            collection_name: Name of the ChromaDB collection
            embedding_model: Name of the sentence transformer model
            persist_directory: Directory to persist the database
        """
        self.collection_name = collection_name
        self.persist_directory = persist_directory
        self.logger = logging.getLogger(__name__)
        
        # Initialize embedding model
        try:
            self.embedding_model = SentenceTransformer(embedding_model)
            self.logger.info(f"Loaded embedding model: {embedding_model}")
        except Exception as e:
            self.logger.error(f"Failed to load embedding model: {e}")
            raise
        
        # Initialize ChromaDB client with better error handling
        try:
            # Disable telemetry completely to avoid capture errors
            import os
            os.environ['ANONYMIZED_TELEMETRY'] = 'False'
            
            self.client = chromadb.PersistentClient(
                path=persist_directory,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True,
                    chroma_server_host=None,
                    chroma_server_http_port=None
                )
            )
            
            # Get or create collection with schema compatibility handling
            try:
                self.collection = self.client.get_or_create_collection(
                    name=collection_name,
                    metadata={"description": "LinkedIn post generation RAG collection"}
                )
                self.logger.info(f"Initialized ChromaDB collection: {collection_name}")
            except Exception as collection_error:
                self.logger.warning(f"Collection creation failed, attempting reset: {collection_error}")
                # If there's a schema issue, reset and recreate
                try:
                    self.client.reset()
                    self.collection = self.client.create_collection(
                        name=collection_name,
                        metadata={"description": "LinkedIn post generation RAG collection"}
                    )
                    self.logger.info(f"Reset and created ChromaDB collection: {collection_name}")
                except Exception as reset_error:
                    self.logger.error(f"Failed to reset ChromaDB: {reset_error}")
                    # Fall back to in-memory client
                    self.logger.warning("Falling back to in-memory ChromaDB client")
                    self.client = chromadb.Client()
                    self.collection = self.client.create_collection(
                        name=collection_name,
                        metadata={"description": "LinkedIn post generation RAG collection (in-memory)"}
                    )
            
        except Exception as e:
            self.logger.error(f"Failed to initialize ChromaDB: {e}")
            # Final fallback - create a mock collection for development
            self.logger.warning("Creating mock vector database for development")
            self.client = None
            self.collection = None
    
    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for the given text with improved error handling.
        
        Args:
            text: Text to generate embedding for
            
        Returns:
            List of floats representing the embedding
            
        Raises:
            Exception: If embedding generation fails
        """
        try:
            # Clean and preprocess text
            cleaned_text = text.strip()
            if not cleaned_text:
                raise ValueError("Empty text provided for embedding")
            
            # Check text length (some models have limits)
            if len(cleaned_text) > 5000:  # Reasonable limit for most models
                self.logger.warning(f"Text too long ({len(cleaned_text)} chars), truncating to 5000 characters")
                cleaned_text = cleaned_text[:5000] + "..."
            
            # Generate embedding with retry logic
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    embedding = self.embedding_model.encode(cleaned_text, show_progress_bar=False)
                    break
                except Exception as retry_error:
                    if attempt == max_retries - 1:
                        raise retry_error
                    self.logger.warning(f"Embedding generation attempt {attempt + 1} failed: {str(retry_error)}")
                    import time
                    time.sleep(0.5)  # Brief delay before retry
            
            # Convert to list if numpy array
            if isinstance(embedding, np.ndarray):
                embedding = embedding.tolist()
            
            # Validate embedding dimensions
            expected_dim = self.embedding_model.get_sentence_embedding_dimension()
            if len(embedding) != expected_dim:
                raise ValueError(f"Generated embedding has wrong dimensions: {len(embedding)} vs expected {expected_dim}")
            
            # Validate embedding values (should not be all zeros or contain NaN/inf)
            if all(x == 0 for x in embedding):
                raise ValueError("Generated embedding contains all zeros - this indicates a problem")
            
            if any(not isinstance(x, (int, float)) or np.isnan(x) or np.isinf(x) for x in embedding):
                raise ValueError("Generated embedding contains invalid values (NaN or Inf)")
            
            self.logger.debug(f"Generated embedding of dimension {len(embedding)}")
            return embedding
            
        except Exception as e:
            self.logger.error(f"Failed to generate embedding for text (length: {len(text)}): {e}")
            raise
    
    def add_document(self, content: str, metadata: Dict[str, Any]) -> str:
        """
        Add a document to the vector database.
        
        Args:
            content: Text content of the document
            metadata: Additional metadata for the document
            
        Returns:
            Document ID of the added document
            
        Raises:
            Exception: If document addition fails
        """
        try:
            # Check if collection is available
            if self.collection is None:
                self.logger.warning("Vector database not available, skipping document addition")
                return f"mock_doc_{datetime.now().timestamp()}"
            
            # Generate unique ID if not provided
            doc_id = metadata.get('id', f"doc_{datetime.now().timestamp()}")
            
            # Generate embedding
            embedding = self.generate_embedding(content)
            
            # Prepare metadata with timestamp
            doc_metadata = {
                **metadata,
                'added_at': datetime.now().isoformat(),
                'content_length': len(content)
            }
            
            # Add to collection
            self.collection.add(
                documents=[content],
                embeddings=[embedding],
                metadatas=[doc_metadata],
                ids=[doc_id]
            )
            
            # Invalidate cache since new content affects search results
            vector_search_cache.invalidate_by_content_update()
            
            self.logger.info(f"Added document {doc_id} to vector database")
            return doc_id
            
        except Exception as e:
            self.logger.error(f"Failed to add document: {e}")
            raise
    
    def add_documents(self, documents: List[VectorDocument]) -> List[str]:
        """
        Add multiple documents to the vector database in batch.
        
        Args:
            documents: List of VectorDocument objects
            
        Returns:
            List of document IDs
            
        Raises:
            Exception: If batch addition fails
        """
        try:
            if not documents:
                return []
            
            doc_ids = []
            contents = []
            embeddings = []
            metadatas = []
            
            for doc in documents:
                # Generate embedding if not provided
                if doc.embedding is None:
                    embedding = self.generate_embedding(doc.content)
                else:
                    embedding = doc.embedding
                
                # Prepare metadata
                doc_metadata = {
                    **doc.metadata,
                    'added_at': datetime.now().isoformat(),
                    'content_length': len(doc.content)
                }
                
                doc_ids.append(doc.id)
                contents.append(doc.content)
                embeddings.append(embedding)
                metadatas.append(doc_metadata)
            
            # Batch add to collection
            self.collection.add(
                documents=contents,
                embeddings=embeddings,
                metadatas=metadatas,
                ids=doc_ids
            )
            
            # Invalidate cache since new content affects search results
            vector_search_cache.invalidate_by_content_update()
            
            self.logger.info(f"Added {len(documents)} documents to vector database")
            return doc_ids
            
        except Exception as e:
            self.logger.error(f"Failed to add documents in batch: {e}")
            raise
    
    def similarity_search(self, 
                         query: str, 
                         k: int = 5, 
                         filter_metadata: Optional[Dict[str, Any]] = None,
                         use_cache: bool = True) -> List[Dict[str, Any]]:
        """
        Perform similarity search to find relevant documents.
        
        Args:
            query: Search query text
            k: Number of results to return
            filter_metadata: Optional metadata filters
            use_cache: Whether to use cached results
            
        Returns:
            List of dictionaries containing document content, metadata, and similarity scores
            
        Raises:
            Exception: If similarity search fails
        """
        try:
            # Check if collection is available
            if self.collection is None:
                self.logger.warning("Vector database not available, returning empty results")
                return []
            
            # Check cache first if enabled
            if use_cache:
                cache_params = {'filter_metadata': filter_metadata} if filter_metadata else {}
                cached_results = vector_search_cache.get_search_results(query, k, 0.0)
                if cached_results is not None:
                    self.logger.debug(f"Returning cached results for query: {query[:50]}...")
                    return cached_results
            
            # Generate query embedding
            query_embedding = self.generate_embedding(query)
            
            # Perform search
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=k,
                where=filter_metadata
            )
            
            # Format results
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i in range(len(results['documents'][0])):
                    result = {
                        'id': results['ids'][0][i],
                        'content': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i],
                        'distance': results['distances'][0][i] if results['distances'] else None
                    }
                    formatted_results.append(result)
            
            # Cache results if enabled
            if use_cache and formatted_results:
                vector_search_cache.cache_search_results(query, formatted_results, k, 0.0)
            
            self.logger.info(f"Found {len(formatted_results)} similar documents for query")
            return formatted_results
            
        except Exception as e:
            self.logger.error(f"Failed to perform similarity search: {e}")
            raise
    
    def update_document(self, doc_id: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Update an existing document in the vector database.
        
        Args:
            doc_id: ID of the document to update
            content: New content for the document
            metadata: Optional new metadata
            
        Returns:
            True if update was successful
            
        Raises:
            Exception: If document update fails
        """
        try:
            # Generate new embedding
            embedding = self.generate_embedding(content)
            
            # Prepare metadata
            if metadata is None:
                metadata = {}
            
            update_metadata = {
                **metadata,
                'updated_at': datetime.now().isoformat(),
                'content_length': len(content)
            }
            
            # Update in collection
            self.collection.update(
                ids=[doc_id],
                documents=[content],
                embeddings=[embedding],
                metadatas=[update_metadata]
            )
            
            self.logger.info(f"Updated document {doc_id} in vector database")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update document {doc_id}: {e}")
            raise
    
    def delete_document(self, doc_id: str) -> bool:
        """
        Delete a document from the vector database.
        
        Args:
            doc_id: ID of the document to delete
            
        Returns:
            True if deletion was successful
            
        Raises:
            Exception: If document deletion fails
        """
        try:
            self.collection.delete(ids=[doc_id])
            self.logger.info(f"Deleted document {doc_id} from vector database")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to delete document {doc_id}: {e}")
            raise
    
    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a specific document by ID.
        
        Args:
            doc_id: ID of the document to retrieve
            
        Returns:
            Dictionary containing document data or None if not found
            
        Raises:
            Exception: If document retrieval fails
        """
        try:
            results = self.collection.get(
                ids=[doc_id],
                include=['documents', 'metadatas']
            )
            
            if results['documents'] and results['documents'][0]:
                return {
                    'id': doc_id,
                    'content': results['documents'][0],
                    'metadata': results['metadatas'][0] if results['metadatas'] else {}
                }
            
            return None
            
        except Exception as e:
            self.logger.error(f"Failed to get document {doc_id}: {e}")
            raise
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector database collection.
        
        Returns:
            Dictionary containing collection statistics
        """
        try:
            if self.collection is None:
                return {
                    'collection_name': self.collection_name,
                    'document_count': 0,
                    'embedding_model': self.embedding_model.get_sentence_embedding_dimension(),
                    'persist_directory': self.persist_directory,
                    'status': 'unavailable'
                }
            
            count = self.collection.count()
            
            return {
                'collection_name': self.collection_name,
                'document_count': count,
                'embedding_model': self.embedding_model.get_sentence_embedding_dimension(),
                'persist_directory': self.persist_directory,
                'status': 'available'
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get collection stats: {e}")
            return {'error': str(e)}
    
    def health_check(self) -> bool:
        """
        Check if the vector database service is healthy.
        
        Returns:
            True if healthy, False otherwise
        """
        try:
            # Test embedding generation
            test_embedding = self.generate_embedding("test text for health check")
            if not test_embedding or len(test_embedding) == 0:
                return False
            
            # Check if collection is available
            if self.collection is None:
                self.logger.warning("Vector database collection not available")
                return False
            
            # Test collection access
            stats = self.get_collection_stats()
            if 'error' in stats:
                return False
            
            # Test basic database operations
            self.collection.count()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Vector database health check failed: {e}")
            return False
    
    def reset_collection(self) -> bool:
        """
        Reset the collection (delete all documents).
        WARNING: This will delete all data in the collection.
        
        Returns:
            True if reset was successful
        """
        try:
            self.client.delete_collection(self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "LinkedIn post generation RAG collection"}
            )
            self.logger.warning(f"Reset collection {self.collection_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to reset collection: {e}")
            raise