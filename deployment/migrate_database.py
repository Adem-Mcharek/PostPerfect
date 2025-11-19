#!/usr/bin/env python3
"""
Database migration script for LinkedIn Post Generator.
Handles version upgrades and data migrations.
"""

import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime

# Add the parent directory to the path to import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.vector_db import VectorDBService
from utils.logging_config import setup_logging

MIGRATION_VERSION_FILE = "chroma_db/migration_version.json"
CURRENT_VERSION = "1.0.0"

def get_current_migration_version():
    """Get the current migration version."""
    if os.path.exists(MIGRATION_VERSION_FILE):
        try:
            with open(MIGRATION_VERSION_FILE, 'r') as f:
                data = json.load(f)
                return data.get('version', '0.0.0')
        except Exception as e:
            logging.warning(f"Could not read migration version: {e}")
    return '0.0.0'

def set_migration_version(version):
    """Set the current migration version."""
    try:
        os.makedirs(os.path.dirname(MIGRATION_VERSION_FILE), exist_ok=True)
        with open(MIGRATION_VERSION_FILE, 'w') as f:
            json.dump({
                'version': version,
                'migrated_at': datetime.now().isoformat()
            }, f, indent=2)
        logging.info(f"Migration version set to {version}")
    except Exception as e:
        logging.error(f"Could not set migration version: {e}")

def migrate_to_1_0_0():
    """Migration to version 1.0.0 - Initial setup."""
    logging.info("Running migration to version 1.0.0...")
    
    try:
        # Ensure vector database is properly initialized
        vector_db = VectorDBService()
        
        # Add any initial data or configuration
        logging.info("Vector database migration completed")
        return True
        
    except Exception as e:
        logging.error(f"Migration to 1.0.0 failed: {e}")
        return False

def backup_database():
    """Create a backup of the current database."""
    try:
        backup_dir = f"backups/backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        os.makedirs(backup_dir, exist_ok=True)
        
        # Copy ChromaDB files
        if os.path.exists('chroma_db'):
            import shutil
            shutil.copytree('chroma_db', f"{backup_dir}/chroma_db")
            logging.info(f"Database backed up to {backup_dir}")
            return backup_dir
        else:
            logging.info("No existing database to backup")
            return None
            
    except Exception as e:
        logging.error(f"Backup failed: {e}")
        return None

def run_migrations():
    """Run all necessary migrations."""
    current_version = get_current_migration_version()
    logging.info(f"Current migration version: {current_version}")
    logging.info(f"Target migration version: {CURRENT_VERSION}")
    
    if current_version == CURRENT_VERSION:
        logging.info("Database is already up to date")
        return True
    
    # Create backup before migration
    backup_path = backup_database()
    if backup_path:
        logging.info(f"Backup created at: {backup_path}")
    
    # Run migrations based on current version
    success = True
    
    if current_version < "1.0.0":
        if not migrate_to_1_0_0():
            success = False
    
    if success:
        set_migration_version(CURRENT_VERSION)
        logging.info("All migrations completed successfully")
    else:
        logging.error("Migration failed")
        if backup_path:
            logging.info(f"Restore from backup: {backup_path}")
    
    return success

def main():
    """Main migration function."""
    # Setup logging
    setup_logging()
    logging.info("Starting database migration...")
    
    # Create necessary directories
    os.makedirs('backups', exist_ok=True)
    os.makedirs('chroma_db', exist_ok=True)
    
    # Run migrations
    if run_migrations():
        logging.info("Database migration completed successfully")
        sys.exit(0)
    else:
        logging.error("Database migration failed")
        sys.exit(1)

if __name__ == "__main__":
    main()