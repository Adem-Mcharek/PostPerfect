"""
Core data models for the LinkedIn Post Generator application.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
import uuid


@dataclass
class UploadedFile:
    """
    Data model for uploaded files (recommendations and speeches).
    
    Attributes:
        id: Unique identifier for the file
        filename: Original filename
        file_type: Type of file ('recommendation' or 'speech')
        upload_date: When the file was uploaded
        file_size: Size of the file in bytes
        processed: Whether the file has been processed for RAG
        vector_ids: List of vector database document IDs for this file
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    filename: str = ""
    file_type: str = ""  # 'recommendation' or 'speech'
    upload_date: datetime = field(default_factory=datetime.now)
    file_size: int = 0
    processed: bool = False
    vector_ids: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Validate file_type after initialization."""
        if self.file_type not in ['recommendation', 'speech']:
            raise ValueError(f"Invalid file_type: {self.file_type}. Must be 'recommendation' or 'speech'")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the dataclass to a dictionary."""
        return {
            'id': self.id,
            'filename': self.filename,
            'file_type': self.file_type,
            'upload_date': self.upload_date.isoformat(),
            'file_size': self.file_size,
            'processed': self.processed,
            'vector_ids': self.vector_ids
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'UploadedFile':
        """Create an UploadedFile instance from a dictionary."""
        data = data.copy()
        if 'upload_date' in data and isinstance(data['upload_date'], str):
            data['upload_date'] = datetime.fromisoformat(data['upload_date'])
        return cls(**data)


@dataclass
class GeneratedPost:
    """
    Data model for generated LinkedIn posts.
    
    Attributes:
        id: Unique identifier for the post
        query: Original query/topic used for generation
        generated_content: AI-generated post content
        rag_sources: List of source document IDs used for RAG
        creation_date: When the post was generated
        edited_content: User-edited version of the post (optional)
        status: Current status of the post ('draft', 'edited', 'published')
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    query: str = ""
    generated_content: str = ""
    rag_sources: List[str] = field(default_factory=list)
    creation_date: datetime = field(default_factory=datetime.now)
    edited_content: Optional[str] = None
    status: str = "draft"  # 'draft', 'edited', 'published'
    
    def __post_init__(self):
        """Validate status after initialization."""
        valid_statuses = ['draft', 'edited', 'published']
        if self.status not in valid_statuses:
            raise ValueError(f"Invalid status: {self.status}. Must be one of {valid_statuses}")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the dataclass to a dictionary."""
        return {
            'id': self.id,
            'query': self.query,
            'generated_content': self.generated_content,
            'rag_sources': self.rag_sources,
            'creation_date': self.creation_date.isoformat(),
            'edited_content': self.edited_content,
            'status': self.status
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'GeneratedPost':
        """Create a GeneratedPost instance from a dictionary."""
        data = data.copy()
        if 'creation_date' in data and isinstance(data['creation_date'], str):
            data['creation_date'] = datetime.fromisoformat(data['creation_date'])
        return cls(**data)
    
    def get_final_content(self) -> str:
        """Get the final content (edited if available, otherwise generated)."""
        return self.edited_content if self.edited_content else self.generated_content


@dataclass
class ScrapedPost:
    """
    Data model for scraped LinkedIn posts from ITU.
    
    Attributes:
        id: Unique identifier for the scraped post
        source_url: URL of the original post
        content: Text content of the post
        author: Author of the post
        post_date: When the post was originally published
        engagement_metrics: Dictionary of engagement data (likes, comments, etc.)
        processed_date: When the post was scraped and processed
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source_url: str = ""
    content: str = ""
    author: str = ""
    post_date: datetime = field(default_factory=datetime.now)
    engagement_metrics: Dict[str, Any] = field(default_factory=dict)
    processed_date: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the dataclass to a dictionary."""
        return {
            'id': self.id,
            'source_url': self.source_url,
            'content': self.content,
            'author': self.author,
            'post_date': self.post_date.isoformat(),
            'engagement_metrics': self.engagement_metrics,
            'processed_date': self.processed_date.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ScrapedPost':
        """Create a ScrapedPost instance from a dictionary."""
        data = data.copy()
        if 'post_date' in data and isinstance(data['post_date'], str):
            data['post_date'] = datetime.fromisoformat(data['post_date'])
        if 'processed_date' in data and isinstance(data['processed_date'], str):
            data['processed_date'] = datetime.fromisoformat(data['processed_date'])
        return cls(**data)
    
    def get_content_hash(self) -> str:
        """Generate a hash of the content for duplicate detection."""
        import hashlib
        return hashlib.md5(self.content.encode('utf-8')).hexdigest()