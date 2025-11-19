"""
Content Manager Service for the LinkedIn Post Generator application.

This service handles file uploads, validation, processing, and storage management
for recommendation files and speeches that will be used in RAG operations.
"""

import os
import json
import logging
import shutil
import uuid
import hashlib
from typing import Dict, List, Optional, Any
from datetime import datetime
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from services.vector_db import VectorDBService
from utils.error_handler import error_handler, ErrorCategory
from utils.file_processor import FileProcessor


class ContentManagerError(Exception):
    """Custom exception for content manager errors."""
    pass


class ContentManager:
    """
    Service for managing file uploads, processing, and storage.
    Handles the complete pipeline from file upload to vector database indexing.
    """
    
    def __init__(self, 
                 upload_folder: str = "uploads",
                 metadata_file: str = "file_metadata.json",
                 vector_db_service: Optional[VectorDBService] = None):
        """
        Initialize the ContentManager.
        
        Args:
            upload_folder: Directory to store uploaded files
            metadata_file: JSON file to store file metadata
            vector_db_service: Vector database service instance
        """
        self.upload_folder = upload_folder
        self.metadata_file = os.path.join(upload_folder, metadata_file)
        self.logger = logging.getLogger(__name__)
        
        # Initialize vector database service
        if vector_db_service is None:
            self.vector_db = VectorDBService()
        else:
            self.vector_db = vector_db_service
        
        # Initialize file processor
        self.file_processor = FileProcessor()
        
        # Ensure upload directory exists
        os.makedirs(self.upload_folder, exist_ok=True)
        
        # Initialize metadata file if it doesn't exist
        self._initialize_metadata_file()
        
        # Initialize file_metadata attribute
        self.file_metadata = self._load_metadata()
    
    def _initialize_metadata_file(self):
        """Initialize metadata file if it doesn't exist"""
        try:
            if not os.path.exists(self.metadata_file):
                initial_metadata = {'files': []}
                with open(self.metadata_file, 'w') as f:
                    json.dump(initial_metadata, f, indent=2)
        except Exception as e:
            self.logger.error(f"Failed to initialize metadata file: {str(e)}")
    
    def _load_metadata(self) -> Dict[str, Dict]:
        """Load file metadata from JSON file and convert to dict format."""
        try:
            if os.path.exists(self.metadata_file):
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Convert from list format to dict format for internal use
                    if 'files' in data and isinstance(data['files'], list):
                        metadata_dict = {}
                        for file_info in data['files']:
                            if isinstance(file_info, dict) and 'id' in file_info:
                                metadata_dict[file_info['id']] = file_info
                        return metadata_dict
                    return {}
            return {}
        except Exception as e:
            self.logger.error(f"Failed to load metadata: {e}")
            return {}
    
    def _save_metadata(self) -> None:
        """Save file metadata to JSON file in list format."""
        try:
            # Convert dictionary format to list format for file storage
            files_list = list(self.file_metadata.values())
            metadata = {'files': files_list}
            
            with open(self.metadata_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Failed to save metadata: {e}")
            raise ContentManagerError(f"Failed to save metadata: {e}")
    
    def _get_unique_filename(self, base_filename: str) -> str:
        """Generate unique filename to avoid conflicts"""
        filename = base_filename
        counter = 1
        
        while os.path.exists(os.path.join(self.upload_folder, filename)):
            name, ext = os.path.splitext(base_filename)
            filename = f"{name}_{counter}{ext}"
            counter += 1
        
        return filename
    
    def health_check(self) -> bool:
        """Check if content manager is healthy"""
        try:
            # Check if upload directory exists and is writable
            if not os.path.exists(self.upload_folder):
                return False
            
            # Check if metadata file is accessible
            if os.path.exists(self.metadata_file):
                with open(self.metadata_file, 'r') as f:
                    json.load(f)
            
            # Check vector database health
            return self.vector_db.health_check() if hasattr(self.vector_db, 'health_check') else True
            
        except Exception as e:
            self.logger.error(f"Content manager health check failed: {str(e)}")
            return False
    
    def get_recent_files(self, limit: int = 5) -> List[Dict]:
        """Get recent uploaded files for dashboard display"""
        try:
            # Convert file_metadata dict to list of file info
            files_list = []
            for file_id, file_info in self.file_metadata.items():
                files_list.append(file_info)
            
            if not files_list:
                return []
            
            # Sort by upload date and limit - handle string dates properly
            def get_sort_key(file_info):
                upload_date = file_info.get('upload_date', '')
                if not upload_date:
                    return ''
                # If it's already a string (ISO format), return as is for sorting
                return upload_date
            
            recent_files = sorted(files_list, key=get_sort_key, reverse=True)[:limit]
            return recent_files
        except Exception as e:
            error_response = error_handler.handle_database_error(
                e, 
                context={'operation': 'get_recent_files', 'limit': limit}
            )
            self.logger.error(f"Error getting recent files: {error_response}")
            return []
    
    def get_uploaded_files(self) -> List[Dict]:
        """Get all uploaded files as a list"""
        try:
            return list(self.file_metadata.values())
        except Exception as e:
            self.logger.error(f"Failed to get uploaded files: {e}")
            return []
    
    def get_context_sources(self) -> List[Dict]:
        """Get available context sources for generation"""
        try:
            sources = []
            for file_id, file_info in self.file_metadata.items():
                if file_info.get('processed', False):
                    sources.append({
                        'id': file_id,
                        'filename': file_info.get('filename'),
                        'type': file_info.get('file_type'),
                        'chunk_count': len(file_info.get('vector_ids', [])),
                        'title': file_info.get('filename'),
                        'upload_date': file_info.get('upload_date'),
                        'file_size': file_info.get('file_size', 0),
                        'description': file_info.get('description', ''),
                        'status': 'ready' if file_info.get('processed', False) else 'processing'
                    })
            return sources
        except Exception as e:
            error_response = error_handler.handle_database_error(
                e,
                context={'operation': 'get_context_sources'}
            )
            self.logger.error(f"Error getting context sources: {error_response}")
            return []
    
    def has_processed_files(self) -> bool:
        """Check if there are any processed files available for context"""
        try:
            for file_info in self.file_metadata.values():
                if file_info.get('processed', False):
                    return True
            return False
        except Exception as e:
            self.logger.error(f"Error checking processed files: {str(e)}")
            return False
    
    def get_context_summary(self) -> Dict:
        """Get summary of available context for generation"""
        try:
            sources = self.get_context_sources()
            
            return {
                'total_sources': len(sources),
                'recommendations': len([s for s in sources if s.get('type') == 'recommendation']),
                'speeches': len([s for s in sources if s.get('type') == 'speech']),
                'ready_for_generation': len(sources) > 0,
                'sources': sources
            }
        except Exception as e:
            self.logger.error(f"Error getting context summary: {str(e)}")
            return {
                'total_sources': 0,
                'recommendations': 0,
                'speeches': 0,
                'ready_for_generation': False,
                'sources': []
            }
    
    def get_storage_stats(self) -> Dict:
        """Get storage statistics"""
        try:
            files_list = list(self.file_metadata.values())
            
            total_files = len(files_list)
            processed_files = len([f for f in files_list if f.get('processed', False)])
            total_size = sum(f.get('file_size', 0) for f in files_list)
            
            # Count by file type
            recommendations = len([f for f in files_list if f.get('file_type') == 'recommendation'])
            speeches = len([f for f in files_list if f.get('file_type') == 'speech'])
            
            # Calculate storage usage
            storage_used_mb = total_size / (1024 * 1024) if total_size > 0 else 0
            
            return {
                'total_files': total_files,
                'processed_files': processed_files,
                'pending_files': total_files - processed_files,
                'recommendations': recommendations,
                'speeches': speeches,
                'total_size_bytes': total_size,
                'storage_used_mb': round(storage_used_mb, 2),
                'upload_folder': self.upload_folder
            }
            
        except Exception as e:
            error_response = error_handler.handle_database_error(
                e,
                context={'operation': 'get_storage_stats'}
            )
            self.logger.error(f"Error getting storage stats: {error_response}")
            return {
                'total_files': 0,
                'processed_files': 0,
                'pending_files': 0,
                'recommendations': 0,
                'speeches': 0,
                'total_size_bytes': 0,
                'storage_used_mb': 0,
                'upload_folder': self.upload_folder,
                'error': 'Failed to retrieve accurate statistics'
            }
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA-256 hash of file content for duplicate detection"""
        try:
            sha256_hash = hashlib.sha256()
            with open(file_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except Exception as e:
            self.logger.error(f"Failed to calculate file hash: {str(e)}")
            return ""
    
    def _check_duplicate_file(self, file_hash: str) -> Optional[str]:
        """Check if a file with the same hash already exists"""
        try:
            for file_id, file_info in self.file_metadata.items():
                if file_info.get('file_hash') == file_hash:
                    return file_id
            return None
        except Exception as e:
            self.logger.error(f"Error checking for duplicate files: {str(e)}")
            return None
    
    def upload_file(self, file, file_type: str, description: str = '') -> Dict:
        """Upload and process a file with duplicate detection"""
        file_path = None
        file_id = None
        
        try:
            # Validate file type
            if file_type not in ['recommendation', 'speech']:
                return {'success': False, 'error': 'Invalid file type. Must be "recommendation" or "speech"'}
            
            # Generate unique file ID
            file_id = str(uuid.uuid4())
            
            # Secure the filename and ensure uniqueness
            base_filename = secure_filename(file.filename)
            if not base_filename:
                return {'success': False, 'error': 'Invalid filename'}
            
            # Check for filename conflicts and create unique name
            filename = self._get_unique_filename(base_filename)
            file_path = os.path.join(self.upload_folder, filename)
            
            # Save the file with error handling
            try:
                file.save(file_path)
            except (OSError, PermissionError) as save_error:
                error_response = error_handler.handle_upload_error(
                    save_error,
                    context={'operation': 'save_file', 'file_path': file_path}
                )
                return {'success': False, 'error': error_response['message']}
            
            # Get file size safely
            try:
                file_size = os.path.getsize(file_path)
            except OSError:
                file_size = 0
            
            # Calculate file hash for duplicate detection
            file_hash = self._calculate_file_hash(file_path)
            if file_hash:
                # Check for duplicate file
                existing_file_id = self._check_duplicate_file(file_hash)
                if existing_file_id:
                    # Remove the uploaded file since it's a duplicate
                    try:
                        os.remove(file_path)
                    except OSError:
                        pass
                    
                    existing_file = self.file_metadata.get(existing_file_id, {})
                    return {
                        'success': False,
                        'error': f'Duplicate file detected. A file with the same content already exists: {existing_file.get("filename", "unknown")}',
                        'duplicate_file_id': existing_file_id,
                        'duplicate_filename': existing_file.get("filename", "unknown")
                    }
            
            # Process file for vector database
            vector_ids = []
            processed = False
            
            try:
                # Extract file extension
                file_extension = filename.split('.')[-1].lower() if '.' in filename else ''
                
                # Process the file to extract text
                processing_result = self.file_processor.process_file(file_path, file_extension)
                
                if processing_result['success']:
                    # Chunk the text for vector storage
                    text_chunks = self.file_processor.chunk_text(processing_result['text_content'])
                    
                    # Add chunks to vector database
                    for chunk in text_chunks:
                        chunk_metadata = {
                            'source_file': filename,
                            'file_type': file_type,
                            'chunk_index': chunk['chunk_index'],
                            'total_chunks': chunk['total_chunks'],
                            'content_length': len(chunk['content'])
                        }
                        
                        vector_id = self.vector_db.add_document(
                            content=chunk['content'],
                            metadata=chunk_metadata
                        )
                        vector_ids.append(vector_id)
                    
                    processed = True
                    self.logger.info(f"Successfully processed file {filename} into {len(vector_ids)} chunks")
                else:
                    self.logger.error(f"File processing failed for {filename}: {processing_result.get('error', 'Unknown error')}")
                    
            except Exception as processing_error:
                self.logger.error(f"Error processing file {filename}: {str(processing_error)}")
                # Log the full traceback for debugging
                import traceback
                self.logger.error(f"Full error traceback: {traceback.format_exc()}")
                # Continue without processing - file will be marked as unprocessed
            
            # Create file metadata
            file_metadata = {
                'id': file_id,
                'filename': filename,
                'file_type': file_type,
                'upload_date': datetime.now().isoformat(),
                'file_size': file_size,
                'file_hash': file_hash,
                'processed': processed,
                'vector_ids': vector_ids,
                'description': description,
                'original_filename': file.filename
            }
            
            # Add to file_metadata dictionary and save
            self.file_metadata[file_id] = file_metadata
            self._save_metadata()
            
            self.logger.info(f"Successfully uploaded file: {filename} (ID: {file_id})")
            
            return {
                'success': True,
                'file_id': file_id,
                'filename': filename,
                'processed': processed
            }
            
        except Exception as e:
            # Cleanup on unexpected error
            if file_path and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except OSError:
                    pass
            
            error_response = error_handler.handle_upload_error(
                e,
                context={'operation': 'upload_file', 'file_id': file_id}
            )
            return {'success': False, 'error': error_response['message']}
    
    def get_file(self, file_id: str) -> Dict:
        """Get file details by ID"""
        try:
            if file_id in self.file_metadata:
                return {'success': True, 'file': self.file_metadata[file_id]}
            return {'success': False, 'error': 'File not found'}
        except Exception as e:
            self.logger.error(f"Error getting file {file_id}: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def get_file_content(self, file_id: str) -> Dict:
        """Get file content for preview"""
        try:
            if file_id not in self.file_metadata:
                return {'success': False, 'error': 'File not found'}
            
            file_info = self.file_metadata[file_id]
            filename = file_info.get('filename', '')
            file_path = os.path.join(self.upload_folder, filename)
            
            if not os.path.exists(file_path):
                return {'success': False, 'error': 'Physical file not found'}
            
            # Get file extension
            file_extension = filename.split('.')[-1].lower() if '.' in filename else ''
            
            # Process the file to extract text content
            processing_result = self.file_processor.process_file(file_path, file_extension)
            
            if processing_result['success']:
                # Limit content length for preview (first 5000 characters)
                content = processing_result['text_content']
                if len(content) > 5000:
                    content = content[:5000] + "\n\n... [Content truncated for preview]"
                
                return {
                    'success': True,
                    'content': content,
                    'filename': filename
                }
            else:
                return {
                    'success': False,
                    'error': f"Failed to extract content: {processing_result.get('error', 'Unknown error')}"
                }
                
        except Exception as e:
            self.logger.error(f"Error getting file content {file_id}: {str(e)}")
            return {'success': False, 'error': f'Failed to retrieve file content: {str(e)}'}
    
    def delete_file(self, file_id: str) -> Dict:
        """Delete a file by ID"""
        try:
            if file_id not in self.file_metadata:
                return {'success': False, 'error': 'File not found'}
            
            file_info = self.file_metadata[file_id]
            
            # Delete from vector database first
            try:
                vector_ids = file_info.get('vector_ids', [])
                for vector_id in vector_ids:
                    self.vector_db.delete_document(vector_id)
            except Exception as vector_error:
                self.logger.warning(f"Failed to delete vector documents: {vector_error}")
            
            # Delete physical file
            file_path = os.path.join(self.upload_folder, file_info.get('filename', ''))
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except (OSError, PermissionError) as file_error:
                self.logger.error(f"Failed to delete physical file: {file_error}")
                return {'success': False, 'error': 'Failed to delete file from storage'}
            
            # Remove from metadata
            del self.file_metadata[file_id]
            self._save_metadata()
            
            return {'success': True}
            
        except Exception as e:
            self.logger.error(f"Error deleting file {file_id}: {e}")
            return {'success': False, 'error': 'Failed to delete file'}