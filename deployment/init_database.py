#!/usr/bin/env python3
"""
Database initialization script for LinkedIn Post Generator.
Creates necessary directories and initializes the vector database.
"""

import os
import sys
import logging
from pathlib import Path

# Add the parent directory to the path to import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.vector_db import VectorDBService
from utils.logging_config import setup_logging

def create_directories():
    """Create necessary directories for the application."""
    directories = [
        'uploads',
        'chroma_db',
        'reports',
        'output',
        'logs'
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        logging.info(f"Created directory: {directory}")

def initialize_vector_database():
    """Initialize the vector database."""
    try:
        vector_db = VectorDBService()
        
        # Test the connection by performing a simple operation
        test_doc_id = vector_db.add_document(
            content="Test document for initialization",
            metadata={"type": "initialization_test", "created_at": "startup"}
        )
        
        if test_doc_id:
            # Clean up test document
            vector_db.delete_document(test_doc_id)
            logging.info("Vector database initialized successfully")
            return True
        else:
            logging.error("Failed to initialize vector database")
            return False
            
    except Exception as e:
        logging.error(f"Error initializing vector database: {str(e)}")
        return False

def verify_environment():
    """Verify that required environment variables are set."""
    required_vars = [
        'SECRET_KEY',
        'AZURE_ENDPOINT',
        'AZURE_API_KEY',
        'AZURE_MODEL_NAME'
    ]
    
    missing_vars = []
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        logging.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        return False
    
    logging.info("All required environment variables are set")
    return True

def main():
    """Main initialization function."""
    # Setup logging
    setup_logging()
    logging.info("Starting database initialization...")
    
    # Verify environment
    if not verify_environment():
        logging.error("Environment verification failed")
        sys.exit(1)
    
    # Create directories
    create_directories()
    
    # Initialize vector database
    if not initialize_vector_database():
        logging.error("Vector database initialization failed")
        sys.exit(1)
    
    logging.info("Database initialization completed successfully")

if __name__ == "__main__":
    main()