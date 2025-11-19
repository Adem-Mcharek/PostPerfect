#!/usr/bin/env python3
"""
Deployment verification script for LinkedIn Post Generator.
Runs comprehensive tests to verify the deployment is working correctly.
"""

import os
import sys
import time
import json
import logging
import requests
from pathlib import Path

# Add the parent directory to the path to import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.logging_config import setup_logging

class DeploymentVerifier:
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.timeout = 30
        
    def test_health_endpoint(self):
        """Test the health check endpoint."""
        try:
            response = self.session.get(f"{self.base_url}/health")
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'healthy':
                    logging.info("✓ Health endpoint is working")
                    return True
                else:
                    logging.error(f"✗ Health endpoint returned unhealthy status: {data}")
                    return False
            else:
                logging.error(f"✗ Health endpoint returned status {response.status_code}")
                return False
        except Exception as e:
            logging.error(f"✗ Health endpoint test failed: {e}")
            return False
    
    def test_main_page(self):
        """Test the main application page."""
        try:
            response = self.session.get(self.base_url)
            if response.status_code == 200:
                if "LinkedIn Post Generator" in response.text:
                    logging.info("✓ Main page is accessible")
                    return True
                else:
                    logging.error("✗ Main page content is incorrect")
                    return False
            else:
                logging.error(f"✗ Main page returned status {response.status_code}")
                return False
        except Exception as e:
            logging.error(f"✗ Main page test failed: {e}")
            return False
    
    def test_upload_page(self):
        """Test the upload page."""
        try:
            response = self.session.get(f"{self.base_url}/upload")
            if response.status_code == 200:
                if "upload" in response.text.lower():
                    logging.info("✓ Upload page is accessible")
                    return True
                else:
                    logging.error("✗ Upload page content is incorrect")
                    return False
            else:
                logging.error(f"✗ Upload page returned status {response.status_code}")
                return False
        except Exception as e:
            logging.error(f"✗ Upload page test failed: {e}")
            return False
    
    def test_generate_page(self):
        """Test the generate page."""
        try:
            response = self.session.get(f"{self.base_url}/generate")
            if response.status_code == 200:
                if "generate" in response.text.lower():
                    logging.info("✓ Generate page is accessible")
                    return True
                else:
                    logging.error("✗ Generate page content is incorrect")
                    return False
            else:
                logging.error(f"✗ Generate page returned status {response.status_code}")
                return False
        except Exception as e:
            logging.error(f"✗ Generate page test failed: {e}")
            return False
    
    def test_api_endpoints(self):
        """Test API endpoints."""
        try:
            # Test files endpoint
            response = self.session.get(f"{self.base_url}/api/files")
            if response.status_code == 200:
                logging.info("✓ Files API endpoint is working")
                api_success = True
            else:
                logging.error(f"✗ Files API endpoint returned status {response.status_code}")
                api_success = False
            
            return api_success
        except Exception as e:
            logging.error(f"✗ API endpoints test failed: {e}")
            return False
    
    def test_static_files(self):
        """Test static file serving."""
        try:
            # Test CSS file
            response = self.session.get(f"{self.base_url}/static/css/style.css")
            if response.status_code == 200:
                logging.info("✓ Static CSS files are served correctly")
                css_success = True
            else:
                logging.error(f"✗ CSS file returned status {response.status_code}")
                css_success = False
            
            # Test JS file
            response = self.session.get(f"{self.base_url}/static/js/main.js")
            if response.status_code == 200:
                logging.info("✓ Static JS files are served correctly")
                js_success = True
            else:
                logging.error(f"✗ JS file returned status {response.status_code}")
                js_success = False
            
            return css_success and js_success
        except Exception as e:
            logging.error(f"✗ Static files test failed: {e}")
            return False
    
    def test_directories_exist(self):
        """Test that required directories exist."""
        required_dirs = ['uploads', 'chroma_db', 'reports', 'output', 'logs']
        all_exist = True
        
        for directory in required_dirs:
            if os.path.exists(directory):
                logging.info(f"✓ Directory {directory} exists")
            else:
                logging.error(f"✗ Directory {directory} is missing")
                all_exist = False
        
        return all_exist
    
    def test_environment_variables(self):
        """Test that required environment variables are set."""
        required_vars = [
            'SECRET_KEY',
            'AZURE_ENDPOINT',
            'AZURE_API_KEY',
            'AZURE_MODEL_NAME'
        ]
        
        all_set = True
        for var in required_vars:
            if os.getenv(var):
                logging.info(f"✓ Environment variable {var} is set")
            else:
                logging.error(f"✗ Environment variable {var} is missing")
                all_set = False
        
        return all_set
    
    def wait_for_service(self, max_wait=60):
        """Wait for the service to be ready."""
        logging.info(f"Waiting for service to be ready (max {max_wait}s)...")
        
        for i in range(max_wait):
            try:
                response = self.session.get(f"{self.base_url}/health")
                if response.status_code == 200:
                    logging.info(f"Service is ready after {i+1}s")
                    return True
            except:
                pass
            
            time.sleep(1)
        
        logging.error(f"Service did not become ready within {max_wait}s")
        return False
    
    def run_all_tests(self):
        """Run all deployment verification tests."""
        logging.info("Starting deployment verification...")
        
        tests = [
            ("Environment Variables", self.test_environment_variables),
            ("Required Directories", self.test_directories_exist),
            ("Service Readiness", lambda: self.wait_for_service()),
            ("Health Endpoint", self.test_health_endpoint),
            ("Main Page", self.test_main_page),
            ("Upload Page", self.test_upload_page),
            ("Generate Page", self.test_generate_page),
            ("API Endpoints", self.test_api_endpoints),
            ("Static Files", self.test_static_files),
        ]
        
        results = {}
        for test_name, test_func in tests:
            logging.info(f"\nRunning test: {test_name}")
            try:
                results[test_name] = test_func()
            except Exception as e:
                logging.error(f"Test {test_name} failed with exception: {e}")
                results[test_name] = False
        
        # Summary
        logging.info("\n" + "="*50)
        logging.info("DEPLOYMENT VERIFICATION SUMMARY")
        logging.info("="*50)
        
        passed = 0
        total = len(results)
        
        for test_name, result in results.items():
            status = "PASS" if result else "FAIL"
            logging.info(f"{test_name}: {status}")
            if result:
                passed += 1
        
        logging.info(f"\nTests passed: {passed}/{total}")
        
        if passed == total:
            logging.info("🎉 All deployment verification tests passed!")
            return True
        else:
            logging.error("❌ Some deployment verification tests failed!")
            return False

def main():
    """Main verification function."""
    setup_logging()
    
    # Get base URL from environment or use default
    base_url = os.getenv('VERIFICATION_URL', 'http://localhost:5000')
    
    verifier = DeploymentVerifier(base_url)
    
    if verifier.run_all_tests():
        logging.info("Deployment verification completed successfully")
        sys.exit(0)
    else:
        logging.error("Deployment verification failed")
        sys.exit(1)

if __name__ == "__main__":
    main()