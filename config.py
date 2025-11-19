"""
Configuration management for LinkedIn Post Generator application.
Handles environment variable loading and application settings.
"""
import os
from typing import Optional


class Config:
    """Base configuration class with environment variable handling."""
    
    # Flask settings
    SECRET_KEY: str = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    UPLOAD_FOLDER: str = os.getenv('UPLOAD_FOLDER', 'uploads')
    MAX_CONTENT_LENGTH: int = int(os.getenv('MAX_FILE_SIZE', str(16 * 1024 * 1024)))  # 16MB default
    
    # Azure AI settings
    AZURE_ENDPOINT: Optional[str] = os.getenv('AZURE_ENDPOINT')
    AZURE_API_KEY: Optional[str] = os.getenv('AZURE_API_KEY')
    AZURE_MODEL_NAME: Optional[str] = os.getenv('AZURE_MODEL_NAME')
    AZURE_API_VERSION: str = os.getenv('AZURE_API_VERSION', '2023-12-01-preview')
    
    # Vector Database settings
    VECTOR_DB_URL: Optional[str] = os.getenv('VECTOR_DB_URL')
    EMBEDDING_MODEL: str = os.getenv('EMBEDDING_MODEL', 'sentence-transformers/all-MiniLM-L6-v2')
    VECTOR_DB_COLLECTION: str = os.getenv('VECTOR_DB_COLLECTION', 'linkedin_content')
    
    # Scraping settings
    SCRAPING_INTERVAL: int = int(os.getenv('SCRAPING_INTERVAL', '3600'))  # 1 hour default
    SCRAPING_INTERVAL_HOURS: int = int(os.getenv('SCRAPING_INTERVAL_HOURS', '24'))  # 24 hours default
    ITU_LINKEDIN_URL: Optional[str] = os.getenv('ITU_LINKEDIN_URL')
    SCRAPING_ENABLED: bool = os.getenv('SCRAPING_ENABLED', 'true').lower() == 'true'
    ENABLE_SCHEDULED_SCRAPING: bool = os.getenv('ENABLE_SCHEDULED_SCRAPING', 'true').lower() == 'true'
    SCRAPING_MAX_RETRIES: int = int(os.getenv('SCRAPING_MAX_RETRIES', '3'))
    SCRAPING_RETRY_DELAY: int = int(os.getenv('SCRAPING_RETRY_DELAY', '300'))  # 5 minutes
    
    # LinkedIn credentials (optional but recommended)
    LINKEDIN_EMAIL: Optional[str] = os.getenv('LINKEDIN_EMAIL')
    LINKEDIN_PASSWORD: Optional[str] = os.getenv('LINKEDIN_PASSWORD')
    
    # Logging settings
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE: str = os.getenv('LOG_FILE', 'app.log')
    
    # Cache settings
    CACHE_TYPE: str = os.getenv('CACHE_TYPE', 'simple')
    CACHE_DEFAULT_TIMEOUT: int = int(os.getenv('CACHE_DEFAULT_TIMEOUT', '300'))  # 5 minutes
    
    @classmethod
    def validate_required_settings(cls) -> list[str]:
        """Validate that required environment variables are set."""
        missing = []
        
        if not cls.AZURE_ENDPOINT:
            missing.append('AZURE_ENDPOINT')
        if not cls.AZURE_API_KEY:
            missing.append('AZURE_API_KEY')
        if not cls.AZURE_MODEL_NAME:
            missing.append('AZURE_MODEL_NAME')
        if not cls.ITU_LINKEDIN_URL:
            missing.append('ITU_LINKEDIN_URL')
            
        return missing
    
    @classmethod
    def get_upload_path(cls, filename: str) -> str:
        """Get full path for uploaded file."""
        return os.path.join(cls.UPLOAD_FOLDER, filename)
    
    @classmethod
    def ensure_directories(cls) -> None:
        """Ensure required directories exist."""
        os.makedirs(cls.UPLOAD_FOLDER, exist_ok=True)


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    TESTING = False


class TestingConfig(Config):
    """Testing configuration."""
    DEBUG = True
    TESTING = True
    UPLOAD_FOLDER = 'test_uploads'


# Configuration mapping
config_map = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config(config_name: Optional[str] = None) -> type[Config]:
    """Get configuration class based on environment."""
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'default')
    
    return config_map.get(config_name, DevelopmentConfig)