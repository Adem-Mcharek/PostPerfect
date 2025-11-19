"""
Scraping Service
Manages LinkedIn post scraping and integration with vector database
"""

import logging
import schedule
import time
import threading
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import json
import os

from integrations.linkedin_scraper import LinkedInScraper
from services.vector_db import VectorDBService
from utils.error_handler import error_handler, ErrorCategory
from models.data_models import ScrapedPost
from utils.database import DatabaseConnection, ScrapedPostRepository
from config import get_config


class ScrapingService:
    """Service for managing LinkedIn post scraping operations"""
    
    def __init__(self, vector_db_service: VectorDBService, itu_linkedin_url: str, 
                 monitoring_file: str = "scraping_monitor.json", db_path: str = "linkedin_generator.db"):
        """
        Initialize scraping service
        
        Args:
            vector_db_service: Vector database service instance
            itu_linkedin_url: ITU LinkedIn page URL to scrape
            monitoring_file: File path for storing scraping monitoring data
            db_path: Path to SQLite database file
        """
        self.vector_db = vector_db_service
        self.itu_url = itu_linkedin_url
        self.scraper = LinkedInScraper(headless=True)
        self.logger = logging.getLogger(__name__)
        self.monitoring_file = monitoring_file
        self.scheduler_thread = None
        self.scheduler_running = False
        self.max_retries = 3
        self.retry_delay = 300  # 5 minutes
        
        # Initialize database connection and repository
        self.db_connection = DatabaseConnection(db_path)
        self.scraped_post_repo = ScrapedPostRepository(self.db_connection)
        
        # Load configuration for LinkedIn credentials
        self.config = get_config()
        
        # Initialize monitoring data
        self._init_monitoring()
        
    def scrape_posts_from_url(self, page_url: str, max_posts: int = 50) -> List[Dict]:
        """
        Scrape posts from any LinkedIn page URL
        
        Args:
            page_url: LinkedIn page URL to scrape
            max_posts: Maximum number of posts to scrape
            
        Returns:
            List of scraped post dictionaries
        """
        try:
            # Validate inputs
            if max_posts <= 0 or max_posts > 200:
                max_posts = 50  # Fallback to default
            
            if not page_url:
                error_response = error_handler.handle_validation_error(
                    ValueError("Page URL not provided"),
                    context={'operation': 'scrape_posts_from_url'}
                )
                self.logger.error(f"Validation error: {error_response}")
                return []
            
            # Use environment credentials (no need to pass explicitly)
            self.logger.info(f"Starting post scraping from: {page_url}")
            
            # Scrape posts using LinkedInScraper with session management
            # Environment credentials are handled automatically by the scraper
            posts = []
            try:
                env_username = getattr(self.config, 'LINKEDIN_EMAIL', None)
                env_password = getattr(self.config, 'LINKEDIN_PASSWORD', None)
                posts = self.scraper.scrape_company_posts(page_url, max_posts, env_username, env_password)
            except Exception as scraper_error:
                error_response = error_handler.handle_scraping_error(
                    scraper_error,
                    context={'operation': 'scrape_company_posts', 'url': page_url, 'max_posts': max_posts}
                )
                self.logger.error(f"Scraping error: {error_response}")
                return []
            
            if not posts:
                self.logger.info("No posts were scraped from the page")
                return []
            
            self.logger.info(f"Successfully scraped {len(posts)} posts from {page_url}")
            return posts
            
        except Exception as e:
            error_response = error_handler.handle_scraping_error(
                e,
                context={'operation': 'scrape_posts_from_url', 'url': page_url}
            )
            self.logger.error(f"Error in scrape_posts_from_url: {error_response}")
            return []

    def scrape_itu_posts(self, max_posts: int = 50, username: str = None, password: str = None) -> List[Dict]:
        """
        Scrape posts from ITU LinkedIn page with authentication
        
        Args:
            max_posts: Maximum number of posts to scrape
            username: LinkedIn username/email for authentication (optional, uses env vars if not provided)
            password: LinkedIn password for authentication (optional, uses env vars if not provided)
            
        Returns:
            List of scraped post dictionaries
        """
        try:
            # Validate inputs
            if max_posts <= 0 or max_posts > 200:
                max_posts = 50  # Fallback to default
            
            if not self.itu_url:
                error_response = error_handler.handle_validation_error(
                    ValueError("ITU LinkedIn URL not configured"),
                    context={'operation': 'scrape_itu_posts'}
                )
                self.logger.error(f"Configuration error: {error_response}")
                return []
            
            # Use environment credentials if not provided
            if not username or not password:
                env_username = getattr(self.config, 'LINKEDIN_EMAIL', None)
                env_password = getattr(self.config, 'LINKEDIN_PASSWORD', None)
                
                if env_username and env_password:
                    username = env_username
                    password = env_password
                    self.logger.info("Using LinkedIn credentials from environment variables")
                elif username or password:
                    self.logger.warning("Only partial credentials provided - both username and password are required")
                    username = None
                    password = None
                else:
                    self.logger.info("No LinkedIn credentials provided - using public access (limited results)")
            
            self.logger.info(f"Starting ITU post scraping from: {self.itu_url}")
            
            # Scrape posts using LinkedInScraper with authentication and error handling
            posts = []
            try:
                posts = self.scraper.scrape_company_posts(self.itu_url, max_posts, username, password)
            except Exception as scraper_error:
                error_response = error_handler.handle_scraping_error(
                    scraper_error,
                    context={'operation': 'scrape_company_posts', 'url': self.itu_url, 'max_posts': max_posts}
                )
                self.logger.error(f"Scraper error: {error_response}")
                # Return empty list as fallback
                return []
            
            if not posts:
                self.logger.warning("No posts were scraped - this may indicate a scraping issue")
                return []
            
            self.logger.info(f"Successfully scraped {len(posts)} posts from ITU")
            return posts
            
        except Exception as e:
            error_response = error_handler.handle_scraping_error(
                e,
                context={'operation': 'scrape_itu_posts', 'max_posts': max_posts}
            )
            self.logger.error(f"Error scraping ITU posts: {error_response}")
            # Fallback: return empty list to prevent crashes
            return []
    
    def process_scraped_content(self, posts: List[Dict]) -> bool:
        """
        Process scraped posts and save them to database and vector DB
        
        Args:
            posts: List of scraped post dictionaries
            
        Returns:
            True if processing successful, False otherwise
        """
        if not posts:
            self.logger.warning("No posts to process")
            return False
            
        successful_count = 0
        failed_count = 0
        duplicate_count = 0
        db_saved_count = 0
        vector_saved_count = 0
        
        for i, post in enumerate(posts):
            try:
                # Validate post data
                if not self._validate_post_data(post):
                    self.logger.warning(f"Invalid post data, skipping post {i+1}: {post.get('id', 'unknown')}")
                    failed_count += 1
                    continue
                
                # Check for duplicates in database first
                content_hash = post.get('content_hash', '')
                if self._check_database_duplicate(content_hash):
                    self.logger.debug(f"Duplicate post detected in database, skipping: {post.get('id', 'unknown')}")
                    duplicate_count += 1
                    continue
                
                # Create ScrapedPost object with unique ID
                try:
                    # Generate a truly unique ID by combining content hash, timestamp, and index
                    import uuid
                    unique_id = f"scraped_{content_hash}_{int(datetime.now().timestamp())}_{i}_{str(uuid.uuid4())[:8]}"
                    
                    scraped_post = ScrapedPost(
                        id=unique_id,
                        source_url=post.get('source_url', ''),
                        content=post.get('content', ''),
                        author=post.get('author', 'Unknown'),
                        post_date=post.get('post_date', datetime.now()),
                        engagement_metrics=post.get('engagement_metrics', {}),
                        processed_date=datetime.now()
                    )
                except Exception as model_error:
                    self.logger.error(f"Failed to create ScrapedPost model for post {i+1}: {model_error}")
                    failed_count += 1
                    continue
                
                # Save to database
                try:
                    post_id = self.scraped_post_repo.create(scraped_post)
                    if post_id:
                        db_saved_count += 1
                        self.logger.debug(f"Saved post to database: {post_id}")
                    else:
                        self.logger.warning(f"Failed to save post to database: {scraped_post.id}")
                        failed_count += 1
                        continue
                        
                except Exception as db_error:
                    error_response = error_handler.handle_database_error(
                        db_error,
                        context={'operation': 'save_to_database', 'post_id': scraped_post.id}
                    )
                    self.logger.error(f"Database save error: {error_response}")
                    failed_count += 1
                    continue
                
                # Prepare metadata for vector database (flatten engagement_metrics)
                try:
                    # ChromaDB only accepts primitive types, so flatten the engagement metrics
                    engagement = scraped_post.engagement_metrics or {}
                    metadata = {
                        'source': 'linkedin_itu',
                        'author': scraped_post.author,
                        'post_date': scraped_post.post_date.isoformat() if scraped_post.post_date else None,
                        'likes': engagement.get('likes', 0),
                        'comments': engagement.get('comments', 0),
                        'shares': engagement.get('shares', 0),
                        'source_url': scraped_post.source_url,
                        'content_hash': content_hash,
                        'scraped_at': scraped_post.processed_date.isoformat(),
                        'database_id': scraped_post.id,
                        'post_index': i,
                        'repost_info': post.get('repost_info', 'Original'),
                        'hashtags': ', '.join(post.get('hashtags', [])) if post.get('hashtags') else '',
                        'mentions': ', '.join(post.get('mentions', [])) if post.get('mentions') else ''
                    }
                except Exception as metadata_error:
                    self.logger.warning(f"Metadata preparation error: {metadata_error}")
                    # Use minimal metadata as fallback
                    metadata = {
                        'source': 'linkedin_itu',
                        'scraped_at': datetime.now().isoformat(),
                        'database_id': scraped_post.id,
                        'post_index': i
                    }
                
                # Add to vector database
                try:
                    doc_id = self.vector_db.add_document(scraped_post.content, metadata)
                    
                    if doc_id:
                        vector_saved_count += 1
                        successful_count += 1
                        self.logger.debug(f"Added post to vector DB: {doc_id}")
                    else:
                        self.logger.warning(f"Failed to add post to vector DB: {scraped_post.id}")
                        # Don't increment failed_count since we saved to database successfully
                        
                except Exception as vector_error:
                    error_response = error_handler.handle_database_error(
                        vector_error,
                        context={'operation': 'add_to_vector_db', 'post_id': scraped_post.id}
                    )
                    self.logger.error(f"Vector database error: {error_response}")
                    # Don't increment failed_count since we saved to database successfully
                    
            except Exception as e:
                error_response = error_handler.handle_general_error(
                    e,
                    context={'operation': 'process_single_post', 'post_index': i, 'post_id': post.get('id')}
                )
                self.logger.error(f"Error processing post {post.get('id', f'post_{i}')}: {error_response}")
                failed_count += 1
                continue
        
        # Log comprehensive results
        total_posts = len(posts)
        self.logger.info(f"Post processing complete: {successful_count} total successful, {db_saved_count} saved to database, {vector_saved_count} saved to vector DB, {failed_count} failed, {duplicate_count} duplicates out of {total_posts} total posts")
        
        # Consider successful if at least some posts were processed
        return successful_count > 0
    
    def _validate_post_data(self, post: Dict) -> bool:
        """Validate scraped post data"""
        required_fields = ['content', 'author']
        
        # Check required fields
        for field in required_fields:
            if field not in post or not post[field]:
                self.logger.warning(f"Missing or empty required field: {field}")
                return False
        
        # Validate content length
        if len(post['content'].strip()) < 10:
            self.logger.warning("Content too short")
            return False
            
        return True
    
    def _check_database_duplicate(self, content_hash: str) -> bool:
        """Check if a post with the same content hash exists in database"""
        try:
            # For now, use a simple approach - get all posts and check content hashes
            # This is not the most efficient but works for moderate amounts of data
            all_posts = self.scraped_post_repo.get_all()
            for post in all_posts:
                # Create hash from existing post content
                import hashlib
                existing_hash = hashlib.md5(post.content.encode()).hexdigest()[:8]
                if existing_hash == content_hash:
                    return True
            return False
        except Exception as e:
            self.logger.warning(f"Error checking for duplicates in database: {e}")
            return False
    
    def get_scraped_posts(self, limit: int = None) -> List[ScrapedPost]:
        """Get scraped posts from database"""
        try:
            all_posts = self.scraped_post_repo.get_all()
            if limit:
                return all_posts[:limit]
            return all_posts
        except Exception as e:
            self.logger.error(f"Error retrieving scraped posts: {e}")
            return []
    
    def get_scraped_post_by_id(self, post_id: str) -> Optional[ScrapedPost]:
        """Get a specific scraped post by ID"""
        try:
            return self.scraped_post_repo.get_by_id(post_id)
        except Exception as e:
            self.logger.error(f"Error retrieving scraped post {post_id}: {e}")
            return None
    
    def delete_scraped_post(self, post_id: str) -> bool:
        """Delete a scraped post from database"""
        try:
            return self.scraped_post_repo.delete(post_id)
        except Exception as e:
            self.logger.error(f"Error deleting scraped post {post_id}: {e}")
            return False
    
    def detect_duplicates(self, post_content: str) -> bool:
        """
        Detect if post content already exists in vector database
        
        Args:
            post_content: Post content to check
            
        Returns:
            True if duplicate found, False otherwise
        """
        try:
            # Validate input
            if not post_content or not post_content.strip():
                return False
            
            # Use first 200 chars for similarity check (or full content if shorter)
            search_content = post_content[:200] if len(post_content) > 200 else post_content
            
            # Search for similar content in vector database with error handling
            similar_docs = []
            try:
                similar_docs = self.vector_db.similarity_search(
                    query=search_content,
                    k=1,
                    threshold=0.95  # High threshold for duplicate detection
                )
            except Exception as search_error:
                error_response = error_handler.handle_database_error(
                    search_error,
                    context={'operation': 'similarity_search_for_duplicates'}
                )
                self.logger.warning(f"Similarity search failed during duplicate detection: {error_response}")
                # Return False to avoid losing content due to search errors
                return False
            
            if similar_docs and len(similar_docs) > 0:
                # Check if the most similar document is very similar (likely duplicate)
                top_result = similar_docs[0]
                similarity_score = top_result.get('similarity', 0)
                
                if similarity_score > 0.95:
                    self.logger.debug(f"Duplicate content detected via similarity search (score: {similarity_score:.3f})")
                    return True
            
            return False
            
        except Exception as e:
            error_response = error_handler.handle_database_error(
                e,
                context={'operation': 'detect_duplicates', 'content_length': len(post_content) if post_content else 0}
            )
            self.logger.error(f"Error in duplicate detection: {error_response}")
            # If error, assume not duplicate to avoid losing content
            return False
    
    def _init_monitoring(self) -> None:
        """Initialize monitoring data file"""
        try:
            if not os.path.exists(self.monitoring_file):
                initial_data = {
                    'total_runs': 0,
                    'successful_runs': 0,
                    'failed_runs': 0,
                    'last_run': None,
                    'last_success': None,
                    'last_error': None,
                    'total_posts_scraped': 0,
                    'total_posts_processed': 0,
                    'average_posts_per_run': 0,
                    'run_history': []
                }
                self._save_monitoring_data(initial_data)
        except Exception as e:
            error_response = error_handler.handle_database_error(
                e,
                context={'operation': 'init_monitoring', 'monitoring_file': self.monitoring_file}
            )
            self.logger.error(f"Failed to initialize monitoring: {error_response}")
    
    def health_check(self) -> bool:
        """Check if scraping service is healthy"""
        try:
            # Check if scraper is available
            if not self.scraper:
                return False
            
            # Check if vector database is available
            if not self.vector_db:
                return False
            
            # Check if monitoring file is accessible
            try:
                self._load_monitoring_data()
            except Exception:
                return False
            
            # Check if ITU URL is configured
            if not self.itu_url:
                return False
            
            return True
            
        except Exception as e:
            error_response = error_handler.handle_general_error(
                e,
                context={'operation': 'scraping_service_health_check'}
            )
            self.logger.error(f"Scraping service health check failed: {error_response}")
            return False
    
    def _load_monitoring_data(self) -> Dict:
        """Load monitoring data from file"""
        try:
            if not os.path.exists(self.monitoring_file):
                self._init_monitoring()
            
            with open(self.monitoring_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError, PermissionError) as e:
            error_response = error_handler.handle_database_error(
                e,
                context={'operation': 'load_monitoring_data', 'file': self.monitoring_file}
            )
            self.logger.error(f"Error loading monitoring data: {error_response}")
            # Return default structure as fallback
            return {
                'total_runs': 0,
                'successful_runs': 0,
                'failed_runs': 0,
                'last_run': None,
                'last_success': None,
                'last_error': str(e),
                'total_posts_scraped': 0,
                'total_posts_processed': 0,
                'average_posts_per_run': 0,
                'run_history': []
            }
        except Exception as e:
            error_response = error_handler.handle_general_error(
                e,
                context={'operation': 'load_monitoring_data'}
            )
            self.logger.error(f"Unexpected error loading monitoring data: {error_response}")
            return {}
    
    def _save_monitoring_data(self, data: Dict) -> None:
        """Save monitoring data to file"""
        try:
            # Create backup before saving
            backup_file = f"{self.monitoring_file}.backup"
            if os.path.exists(self.monitoring_file):
                try:
                    import shutil
                    shutil.copy2(self.monitoring_file, backup_file)
                except Exception as backup_error:
                    self.logger.warning(f"Failed to create monitoring backup: {backup_error}")
            
            # Save new data
            with open(self.monitoring_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            # Remove backup on success
            if os.path.exists(backup_file):
                try:
                    os.remove(backup_file)
                except Exception:
                    pass  # Ignore backup cleanup errors
                    
        except (PermissionError, OSError) as e:
            error_response = error_handler.handle_database_error(
                e,
                context={'operation': 'save_monitoring_data', 'file': self.monitoring_file}
            )
            self.logger.error(f"Error saving monitoring data: {error_response}")
            
            # Try to restore backup if save failed
            backup_file = f"{self.monitoring_file}.backup"
            if os.path.exists(backup_file):
                try:
                    import shutil
                    shutil.move(backup_file, self.monitoring_file)
                    self.logger.info("Restored monitoring data from backup")
                except Exception as restore_error:
                    self.logger.error(f"Failed to restore backup: {restore_error}")
                    
        except Exception as e:
            error_response = error_handler.handle_general_error(
                e,
                context={'operation': 'save_monitoring_data'}
            )
            self.logger.error(f"Unexpected error saving monitoring data: {error_response}")
    
    def _update_monitoring_data(self, run_result: Dict) -> None:
        """Update monitoring data with run results"""
        try:
            data = self._load_monitoring_data()
            
            # Update counters
            data['total_runs'] = data.get('total_runs', 0) + 1
            if run_result['success']:
                data['successful_runs'] = data.get('successful_runs', 0) + 1
                data['last_success'] = run_result['end_time']
            else:
                data['failed_runs'] = data.get('failed_runs', 0) + 1
                data['last_error'] = run_result.get('error', 'Unknown error')
            
            # Update statistics
            data['last_run'] = run_result['end_time']
            data['total_posts_scraped'] = data.get('total_posts_scraped', 0) + run_result['posts_scraped']
            data['total_posts_processed'] = data.get('total_posts_processed', 0) + run_result['posts_processed']
            
            # Calculate average
            if data['total_runs'] > 0:
                data['average_posts_per_run'] = data['total_posts_scraped'] / data['total_runs']
            
            # Add to history (keep last 50 runs)
            history = data.get('run_history', [])
            history.append(run_result)
            data['run_history'] = history[-50:]  # Keep only last 50 runs
            
            self._save_monitoring_data(data)
            
        except Exception as e:
            self.logger.error(f"Error updating monitoring data: {e}")
    
    def get_monitoring_stats(self) -> Dict:
        """Get current monitoring statistics"""
        return self._load_monitoring_data()
    
    def schedule_scraping_job(self, interval_hours: int = 24) -> None:
        """
        Schedule automatic scraping job with retry logic
        
        Args:
            interval_hours: Interval between scraping runs in hours
        """
        self.logger.info(f"Scheduling scraping job every {interval_hours} hours")
        
        def scraping_job_with_retry():
            """Job function for scheduled scraping with retry logic"""
            retry_count = 0
            
            while retry_count <= self.max_retries:
                try:
                    self.logger.info(f"Starting scheduled scraping job (attempt {retry_count + 1})")
                    
                    # Execute scraping with monitoring
                    result = self.manual_scrape_and_process()
                    
                    # Update monitoring data
                    self._update_monitoring_data(result)
                    
                    if result['success']:
                        self.logger.info("Scheduled scraping job completed successfully")
                        return  # Success, exit retry loop
                    else:
                        raise Exception(result.get('error', 'Unknown error'))
                        
                except Exception as e:
                    retry_count += 1
                    error_msg = f"Error in scheduled scraping job (attempt {retry_count}): {e}"
                    self.logger.error(error_msg)
                    
                    if retry_count <= self.max_retries:
                        self.logger.info(f"Retrying in {self.retry_delay} seconds...")
                        time.sleep(self.retry_delay)
                    else:
                        # Final failure - update monitoring
                        failed_result = {
                            'success': False,
                            'error': str(e),
                            'posts_scraped': 0,
                            'posts_processed': 0,
                            'duration_seconds': 0,
                            'start_time': datetime.now().isoformat(),
                            'end_time': datetime.now().isoformat(),
                            'retry_count': retry_count - 1
                        }
                        self._update_monitoring_data(failed_result)
                        self.logger.error(f"Scheduled scraping job failed after {self.max_retries} retries")
        
        # Clear existing jobs for this function
        schedule.clear()
        
        # Schedule the job
        schedule.every(interval_hours).hours.do(scraping_job_with_retry)
        
        self.logger.info("Scraping job scheduled with retry logic. Call start_background_scheduler() to start.")
    
    def start_background_scheduler(self) -> bool:
        """
        Start the background scheduler in a separate thread
        
        Returns:
            True if scheduler started successfully, False otherwise
        """
        if self.scheduler_running:
            self.logger.warning("Scheduler is already running")
            return False
        
        try:
            self.scheduler_running = True
            self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
            self.scheduler_thread.start()
            
            # Give the thread a moment to start
            time.sleep(0.1)
            
            self.logger.info("Background scraping scheduler started successfully")
            return True
        except Exception as e:
            self.scheduler_running = False
            self.logger.error(f"Error starting background scheduler: {e}")
            return False
    
    def stop_background_scheduler(self) -> bool:
        """
        Stop the background scheduler
        
        Returns:
            True if scheduler stopped successfully, False otherwise
        """
        if not self.scheduler_running:
            self.logger.warning("Scheduler is not running")
            return False
        
        try:
            self.scheduler_running = False
            schedule.clear()
            
            if self.scheduler_thread and self.scheduler_thread.is_alive():
                # Give the thread time to finish current operation
                self.scheduler_thread.join(timeout=10)
            
            self.logger.info("Background scraping scheduler stopped successfully")
            return True
        except Exception as e:
            self.logger.error(f"Error stopping background scheduler: {e}")
            return False
    
    def _run_scheduler(self) -> None:
        """
        Internal method to run the scheduled scraping jobs
        This runs in a separate thread
        """
        self.logger.info("Starting background scraping scheduler thread")
        
        while self.scheduler_running:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except Exception as e:
                self.logger.error(f"Error in scraping scheduler thread: {e}")
                time.sleep(300)  # Wait 5 minutes before retrying
        
        self.logger.info("Background scraping scheduler thread stopped")
    
    def is_scheduler_running(self) -> bool:
        """Check if the background scheduler is running"""
        return (self.scheduler_running and 
                self.scheduler_thread is not None and 
                self.scheduler_thread.is_alive())
    
    def manual_scrape_and_process(self, max_posts: int = 50, update_monitoring: bool = True, 
                                 page_url: str = None) -> Dict:
        """
        Manually trigger scraping and processing for specific page URL
        
        Args:
            max_posts: Maximum number of posts to scrape
            update_monitoring: Whether to update monitoring data
            page_url: LinkedIn page URL to scrape (uses ITU URL if not provided)
            
        Returns:
            Dictionary with scraping results
        """
        start_time = datetime.now()
        
        try:
            # Use provided URL or fall back to ITU URL
            target_url = page_url or self.itu_url
            if not target_url:
                return {
                    'success': False,
                    'error': 'No page URL provided and no default ITU URL configured',
                    'posts_scraped': 0,
                    'posts_processed': 0,
                    'execution_time': 0
                }
            
            # Scrape posts from specified URL (will use env credentials automatically)
            posts = self.scrape_posts_from_url(target_url, max_posts)
            
            # Process posts
            success = self.process_scraped_content(posts) if posts else True  # Empty list is still success
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            result = {
                'success': success,
                'posts_scraped': len(posts),
                'posts_processed': len([p for p in posts if self._validate_post_data(p)]),
                'duration_seconds': duration,
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat(),
                'retry_count': 0
            }
            
            # Update monitoring data if requested
            if update_monitoring:
                self._update_monitoring_data(result)
            
            self.logger.info(f"Manual scraping completed: {result}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error in manual scraping: {e}")
            end_time = datetime.now()
            result = {
                'success': False,
                'error': str(e),
                'posts_scraped': 0,
                'posts_processed': 0,
                'duration_seconds': (end_time - start_time).total_seconds(),
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat(),
                'retry_count': 0
            }
            
            # Update monitoring data if requested
            if update_monitoring:
                self._update_monitoring_data(result)
            
            return result