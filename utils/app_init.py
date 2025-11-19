"""
Application initialization utilities.
"""
import os
from config import get_config, Config
from utils.logging_config import setup_logging
from utils.error_handler import ErrorHandler


def initialize_app(config_name: str = None) -> tuple[Config, ErrorHandler]:
    """
    Initialize application with configuration and logging.
    
    Args:
        config_name: Configuration environment name
        
    Returns:
        Tuple of (config_class, error_handler)
    """
    # Get configuration
    config_class = get_config(config_name)
    
    # Validate required settings
    missing_settings = config_class.validate_required_settings()
    if missing_settings:
        print(f"Warning: Missing required environment variables: {', '.join(missing_settings)}")
    
    # Ensure directories exist
    config_class.ensure_directories()
    
    # Setup logging
    logger = setup_logging(
        log_level=config_class.LOG_LEVEL,
        log_file=config_class.LOG_FILE
    )
    
    # Initialize error handler
    error_handler = ErrorHandler(logger)
    
    logger.info("Application initialized successfully")
    logger.info(f"Configuration: {config_class.__name__}")
    logger.info(f"Upload folder: {config_class.UPLOAD_FOLDER}")
    
    return config_class, error_handler