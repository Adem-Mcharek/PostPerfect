"""
Database connection utilities and base repository patterns.
"""

import sqlite3
import json
import os
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Type, TypeVar
from contextlib import contextmanager
from datetime import datetime

from models.data_models import UploadedFile, GeneratedPost, ScrapedPost


T = TypeVar('T')


class DatabaseError(Exception):
    """Custom exception for database operations."""
    pass


class DatabaseConnection:
    """
    Utility class for managing SQLite database connections.
    """
    
    def __init__(self, db_path: str = "linkedin_generator.db"):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to the SQLite database file
        """
        self.db_path = db_path
        self._ensure_database_exists()
    
    def _ensure_database_exists(self):
        """Create database file and tables if they don't exist."""
        self._create_tables()
    
    def _create_tables(self):
        """Create the necessary tables for the application."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Create uploaded_files table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS uploaded_files (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    upload_date TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    processed BOOLEAN NOT NULL DEFAULT 0,
                    vector_ids TEXT NOT NULL DEFAULT '[]'
                )
            ''')
            
            # Create generated_posts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS generated_posts (
                    id TEXT PRIMARY KEY,
                    query TEXT NOT NULL,
                    generated_content TEXT NOT NULL,
                    rag_sources TEXT NOT NULL DEFAULT '[]',
                    creation_date TEXT NOT NULL,
                    edited_content TEXT,
                    status TEXT NOT NULL DEFAULT 'draft'
                )
            ''')
            
            # Create scraped_posts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS scraped_posts (
                    id TEXT PRIMARY KEY,
                    source_url TEXT NOT NULL,
                    content TEXT NOT NULL,
                    author TEXT NOT NULL,
                    post_date TEXT NOT NULL,
                    engagement_metrics TEXT NOT NULL DEFAULT '{}',
                    processed_date TEXT NOT NULL
                )
            ''')
            
            conn.commit()
    
    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections.
        
        Yields:
            sqlite3.Connection: Database connection
        """
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # Enable column access by name
            yield conn
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise DatabaseError(f"Database error: {str(e)}")
        finally:
            if conn:
                conn.close()


class BaseRepository(ABC):
    """
    Abstract base class for repository patterns.
    """
    
    def __init__(self, db_connection: DatabaseConnection):
        """
        Initialize repository with database connection.
        
        Args:
            db_connection: Database connection instance
        """
        self.db = db_connection
    
    @abstractmethod
    def create(self, entity: T) -> str:
        """Create a new entity in the database."""
        pass
    
    @abstractmethod
    def get_by_id(self, entity_id: str) -> Optional[T]:
        """Retrieve an entity by its ID."""
        pass
    
    @abstractmethod
    def get_all(self) -> List[T]:
        """Retrieve all entities."""
        pass
    
    @abstractmethod
    def update(self, entity: T) -> bool:
        """Update an existing entity."""
        pass
    
    @abstractmethod
    def delete(self, entity_id: str) -> bool:
        """Delete an entity by its ID."""
        pass


class UploadedFileRepository(BaseRepository):
    """
    Repository for managing UploadedFile entities.
    """
    
    def create(self, entity: UploadedFile) -> str:
        """Create a new uploaded file record."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO uploaded_files 
                (id, filename, file_type, upload_date, file_size, processed, vector_ids)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                entity.id,
                entity.filename,
                entity.file_type,
                entity.upload_date.isoformat(),
                entity.file_size,
                entity.processed,
                json.dumps(entity.vector_ids)
            ))
            conn.commit()
            return entity.id
    
    def get_by_id(self, entity_id: str) -> Optional[UploadedFile]:
        """Retrieve an uploaded file by ID."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM uploaded_files WHERE id = ?', (entity_id,))
            row = cursor.fetchone()
            
            if row:
                return self._row_to_entity(row)
            return None
    
    def get_all(self) -> List[UploadedFile]:
        """Retrieve all uploaded files."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM uploaded_files ORDER BY upload_date DESC')
            rows = cursor.fetchall()
            
            return [self._row_to_entity(row) for row in rows]
    
    def get_by_type(self, file_type: str) -> List[UploadedFile]:
        """Retrieve uploaded files by type."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM uploaded_files WHERE file_type = ? ORDER BY upload_date DESC', (file_type,))
            rows = cursor.fetchall()
            
            return [self._row_to_entity(row) for row in rows]
    
    def update(self, entity: UploadedFile) -> bool:
        """Update an uploaded file record."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE uploaded_files 
                SET filename = ?, file_type = ?, upload_date = ?, file_size = ?, processed = ?, vector_ids = ?
                WHERE id = ?
            ''', (
                entity.filename,
                entity.file_type,
                entity.upload_date.isoformat(),
                entity.file_size,
                entity.processed,
                json.dumps(entity.vector_ids),
                entity.id
            ))
            conn.commit()
            return cursor.rowcount > 0
    
    def delete(self, entity_id: str) -> bool:
        """Delete an uploaded file record."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM uploaded_files WHERE id = ?', (entity_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def _row_to_entity(self, row: sqlite3.Row) -> UploadedFile:
        """Convert database row to UploadedFile entity."""
        return UploadedFile(
            id=row['id'],
            filename=row['filename'],
            file_type=row['file_type'],
            upload_date=datetime.fromisoformat(row['upload_date']),
            file_size=row['file_size'],
            processed=bool(row['processed']),
            vector_ids=json.loads(row['vector_ids'])
        )


class GeneratedPostRepository(BaseRepository):
    """
    Repository for managing GeneratedPost entities.
    """
    
    def create(self, entity: GeneratedPost) -> str:
        """Create a new generated post record."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO generated_posts 
                (id, query, generated_content, rag_sources, creation_date, edited_content, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                entity.id,
                entity.query,
                entity.generated_content,
                json.dumps(entity.rag_sources),
                entity.creation_date.isoformat(),
                entity.edited_content,
                entity.status
            ))
            conn.commit()
            return entity.id
    
    def get_by_id(self, entity_id: str) -> Optional[GeneratedPost]:
        """Retrieve a generated post by ID."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM generated_posts WHERE id = ?', (entity_id,))
            row = cursor.fetchone()
            
            if row:
                return self._row_to_entity(row)
            return None
    
    def get_all(self) -> List[GeneratedPost]:
        """Retrieve all generated posts."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM generated_posts ORDER BY creation_date DESC')
            rows = cursor.fetchall()
            
            return [self._row_to_entity(row) for row in rows]
    
    def update(self, entity: GeneratedPost) -> bool:
        """Update a generated post record."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE generated_posts 
                SET query = ?, generated_content = ?, rag_sources = ?, creation_date = ?, edited_content = ?, status = ?
                WHERE id = ?
            ''', (
                entity.query,
                entity.generated_content,
                json.dumps(entity.rag_sources),
                entity.creation_date.isoformat(),
                entity.edited_content,
                entity.status,
                entity.id
            ))
            conn.commit()
            return cursor.rowcount > 0
    
    def delete(self, entity_id: str) -> bool:
        """Delete a generated post record."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM generated_posts WHERE id = ?', (entity_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def _row_to_entity(self, row: sqlite3.Row) -> GeneratedPost:
        """Convert database row to GeneratedPost entity."""
        return GeneratedPost(
            id=row['id'],
            query=row['query'],
            generated_content=row['generated_content'],
            rag_sources=json.loads(row['rag_sources']),
            creation_date=datetime.fromisoformat(row['creation_date']),
            edited_content=row['edited_content'],
            status=row['status']
        )


class ScrapedPostRepository(BaseRepository):
    """
    Repository for managing ScrapedPost entities.
    """
    
    def create(self, entity: ScrapedPost) -> str:
        """Create a new scraped post record."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO scraped_posts 
                (id, source_url, content, author, post_date, engagement_metrics, processed_date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                entity.id,
                entity.source_url,
                entity.content,
                entity.author,
                entity.post_date.isoformat(),
                json.dumps(entity.engagement_metrics),
                entity.processed_date.isoformat()
            ))
            conn.commit()
            return entity.id
    
    def get_by_id(self, entity_id: str) -> Optional[ScrapedPost]:
        """Retrieve a scraped post by ID."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM scraped_posts WHERE id = ?', (entity_id,))
            row = cursor.fetchone()
            
            if row:
                return self._row_to_entity(row)
            return None
    
    def get_all(self) -> List[ScrapedPost]:
        """Retrieve all scraped posts."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM scraped_posts ORDER BY post_date DESC')
            rows = cursor.fetchall()
            
            return [self._row_to_entity(row) for row in rows]
    
    def get_by_content_hash(self, content_hash: str) -> Optional[ScrapedPost]:
        """Check if a post with the same content hash exists (for duplicate detection)."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            # We'll store a hash of the content for duplicate detection
            cursor.execute('SELECT * FROM scraped_posts WHERE id = ?', (content_hash,))
            row = cursor.fetchone()
            
            if row:
                return self._row_to_entity(row)
            return None
    
    def update(self, entity: ScrapedPost) -> bool:
        """Update a scraped post record."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE scraped_posts 
                SET source_url = ?, content = ?, author = ?, post_date = ?, engagement_metrics = ?, processed_date = ?
                WHERE id = ?
            ''', (
                entity.source_url,
                entity.content,
                entity.author,
                entity.post_date.isoformat(),
                json.dumps(entity.engagement_metrics),
                entity.processed_date.isoformat(),
                entity.id
            ))
            conn.commit()
            return cursor.rowcount > 0
    
    def delete(self, entity_id: str) -> bool:
        """Delete a scraped post record."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM scraped_posts WHERE id = ?', (entity_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def _row_to_entity(self, row: sqlite3.Row) -> ScrapedPost:
        """Convert database row to ScrapedPost entity."""
        return ScrapedPost(
            id=row['id'],
            source_url=row['source_url'],
            content=row['content'],
            author=row['author'],
            post_date=datetime.fromisoformat(row['post_date']),
            engagement_metrics=json.loads(row['engagement_metrics']),
            processed_date=datetime.fromisoformat(row['processed_date'])
        )