"""
Scheduler Manager
Manages background scheduling for the LinkedIn Post Generator application
"""

import logging
import atexit
import time
from typing import Optional
from services.scraping_service import ScrapingService
from services.vector_db import VectorDBService
from config import get_config


class SchedulerManager:
    """Manages background scheduling services for the application"""
    
    def __init__(self):
        """Initialize the scheduler manager"""
        self.logger = logging.getLogger(__name__)
        self.scraping_service: Optional[ScrapingService] = None
        self.config = get_config()
        
        # Register cleanup on application exit
        atexit.register(self.cleanup)
    
    def initialize_scraping_service(self) -> bool:
        """
        Initialize the scraping service with proper configuration
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            # Initialize vector database service
            vector_db = VectorDBService()
            
            # Get ITU LinkedIn URL from config
            itu_url = getattr(self.config, 'ITU_LINKEDIN_URL', 
                             'https://www.linkedin.com/company/international-telecommunication-union/')
            
            # Initialize scraping service with configuration
            self.scraping_service = ScrapingService(
                vector_db_service=vector_db,
                itu_linkedin_url=itu_url,
                monitoring_file='scraping_monitor.json'
            )
            
            # Apply configuration settings
            self.scraping_service.max_retries = getattr(self.config, 'SCRAPING_MAX_RETRIES', 3)
            self.scraping_service.retry_delay = getattr(self.config, 'SCRAPING_RETRY_DELAY', 300)
            
            self.logger.info("Scraping service initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error initializing scraping service: {e}")
            return False
    
    def start_scheduled_scraping(self, interval_hours: int = 24) -> bool:
        """
        Start scheduled scraping with specified interval
        
        Args:
            interval_hours: Hours between scraping runs
            
        Returns:
            True if scheduling started successfully, False otherwise
        """
        if not self.scraping_service:
            if not self.initialize_scraping_service():
                return False
        
        try:
            # Check if scheduler is already running
            if self.scraping_service.is_scheduler_running():
                self.logger.info("Scheduler is already running - stopping and restarting with new interval")
                self.scraping_service.stop_background_scheduler()
                # Give it a moment to stop
                time.sleep(1)
            
            # Schedule the scraping job
            self.scraping_service.schedule_scraping_job(interval_hours)
            
            # Start the background scheduler
            success = self.scraping_service.start_background_scheduler()
            
            if success:
                self.logger.info(f"Scheduled scraping started with {interval_hours} hour interval")
            else:
                self.logger.error("Failed to start background scheduler")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error starting scheduled scraping: {e}")
            return False
    
    def stop_scheduled_scraping(self) -> bool:
        """
        Stop scheduled scraping
        
        Returns:
            True if stopped successfully, False otherwise
        """
        if not self.scraping_service:
            self.logger.warning("No scraping service to stop")
            return True
        
        try:
            success = self.scraping_service.stop_background_scheduler()
            
            if success:
                self.logger.info("Scheduled scraping stopped successfully")
            else:
                self.logger.error("Failed to stop scheduled scraping")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error stopping scheduled scraping: {e}")
            return False
    
    def is_scraping_active(self) -> bool:
        """
        Check if scheduled scraping is currently active
        
        Returns:
            True if scraping is active, False otherwise
        """
        if not self.scraping_service:
            return False
        
        return self.scraping_service.is_scheduler_running()
    
    def get_scraping_stats(self) -> dict:
        """
        Get current scraping statistics
        
        Returns:
            Dictionary with scraping statistics
        """
        if not self.scraping_service:
            return {
                'active': False,
                'error': 'Scraping service not initialized'
            }
        
        try:
            stats = self.scraping_service.get_monitoring_stats()
            stats['active'] = self.scraping_service.is_scheduler_running()
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting scraping stats: {e}")
            return {
                'active': False,
                'error': str(e)
            }
    
    def trigger_manual_scraping(self, max_posts: int = 50, page_url: str = None) -> dict:
        """
        Trigger manual scraping operation for specific page URL
        
        Args:
            max_posts: Maximum number of posts to scrape
            page_url: LinkedIn page URL to scrape
            
        Returns:
            Dictionary with scraping results
        """
        if not self.scraping_service:
            if not self.initialize_scraping_service():
                return {
                    'success': False,
                    'error': 'Failed to initialize scraping service'
                }
        
        try:
            result = self.scraping_service.manual_scrape_and_process(max_posts, True, page_url)
            self.logger.info(f"Manual scraping triggered: {result}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error in manual scraping: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_scraped_posts(self, limit: int = None):
        """Get scraped posts from database"""
        if not self.scraping_service:
            if not self.initialize_scraping_service():
                return []
        
        try:
            return self.scraping_service.get_scraped_posts(limit)
        except Exception as e:
            self.logger.error(f"Error getting scraped posts: {e}")
            return []
    
    def get_scraped_post_by_id(self, post_id: str):
        """Get a specific scraped post by ID"""
        if not self.scraping_service:
            if not self.initialize_scraping_service():
                return None
        
        try:
            return self.scraping_service.get_scraped_post_by_id(post_id)
        except Exception as e:
            self.logger.error(f"Error getting scraped post {post_id}: {e}")
            return None
    
    def delete_scraped_post(self, post_id: str) -> bool:
        """Delete a scraped post from database"""
        if not self.scraping_service:
            if not self.initialize_scraping_service():
                return False
        
        try:
            return self.scraping_service.delete_scraped_post(post_id)
        except Exception as e:
            self.logger.error(f"Error deleting scraped post {post_id}: {e}")
            return False
    
    def cleanup(self) -> None:
        """Cleanup resources on application shutdown"""
        try:
            if self.scraping_service and self.scraping_service.is_scheduler_running():
                self.logger.info("Cleaning up scheduler on application shutdown")
                self.scraping_service.stop_background_scheduler()
        except Exception as e:
            self.logger.error(f"Error during scheduler cleanup: {e}")


# Global scheduler manager instance
scheduler_manager = SchedulerManager()