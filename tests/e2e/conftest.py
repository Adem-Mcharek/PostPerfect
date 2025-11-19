"""
Configuration and fixtures for end-to-end integration tests.

Provides shared fixtures, test configuration, and utilities for comprehensive
end-to-end testing of the LinkedIn Post Generator application.
"""

import pytest
import tempfile
import shutil
import os
from unittest.mock import patch, MagicMock
from flask import Flask

from app import create_app
from config import TestingConfig


class E2ETestConfig(TestingConfig):
    """Extended test configuration for end-to-end tests."""
    TESTING = True
    WTF_CSRF_ENABLED = False
    UPLOAD_FOLDER = tempfile.mkdtemp()
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    
    # Vector DB settings for testing
    VECTOR_DB_COLLECTION = "test_collection"
    VECTOR_DB_PERSIST_DIR = tempfile.mkdtemp()
    
    # Azure settings (mocked)
    AZURE_ENDPOINT = "https://test.openai.azure.com"
    AZURE_API_KEY = "test_api_key"
    AZURE_MODEL_NAME = "test_model"
    
    # Scraping settings
    ITU_LINKEDIN_URL = "https://linkedin.com/company/itu"
    SCRAPING_INTERVAL_HOURS = 1
    ENABLE_SCHEDULED_SCRAPING = False  # Disabled for tests


@pytest.fixture(scope="session")
def test_config():
    """Provide test configuration for end-to-end tests."""
    return E2ETestConfig


@pytest.fixture(scope="function")
def app(test_config):
    """Create Flask application for testing."""
    app = create_app(test_config)
    
    # Create application context
    with app.app_context():
        yield app
    
    # Cleanup
    if os.path.exists(test_config.UPLOAD_FOLDER):
        shutil.rmtree(test_config.UPLOAD_FOLDER)
    if os.path.exists(test_config.VECTOR_DB_PERSIST_DIR):
        shutil.rmtree(test_config.VECTOR_DB_PERSIST_DIR)


@pytest.fixture(scope="function")
def client(app):
    """Create test client for Flask application."""
    return app.test_client()


@pytest.fixture(scope="function")
def temp_directory():
    """Create temporary directory for test files."""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture(scope="function")
def sample_text_files():
    """Create sample text files for testing."""
    files = {
        'recommendation': {
            'filename': 'recommendation_letter.txt',
            'content': '''Dear Hiring Manager,

I am writing to provide my highest recommendation for John Smith, who worked under my supervision as a Senior Software Engineer for three years. During his tenure, John consistently demonstrated exceptional technical skills, leadership qualities, and innovative thinking.

John's expertise in artificial intelligence and machine learning has been instrumental in driving our digital transformation initiatives. He successfully led the implementation of our RAG-based content generation system, which improved our content quality by 40% while reducing production time by 60%.

His ability to mentor junior developers and collaborate across teams makes him an invaluable asset to any organization. John's commitment to sustainable technology development and his forward-thinking approach to problem-solving align perfectly with modern industry needs.

I recommend John without reservation for any senior technical role.

Best regards,
[Manager Name]
[Title]
[Company]''',
            'type': 'recommendation'
        },
        'speech': {
            'filename': 'leadership_speech.txt',
            'content': '''Leadership in the Digital Age: Embracing Innovation and Sustainability

Good morning, everyone. Today, I want to talk about the evolving nature of leadership in our rapidly digitizing world.

As we stand at the intersection of artificial intelligence, sustainable development, and global connectivity, leaders must adapt their approach to meet unprecedented challenges. The traditional command-and-control model is giving way to collaborative, innovation-driven leadership.

Digital transformation is not just about technology—it's about people. It's about creating environments where creativity flourishes, where diverse perspectives are valued, and where sustainable practices are embedded in every decision we make.

The leaders of tomorrow will be those who can bridge the gap between human insight and artificial intelligence, who can navigate the complexities of global markets while maintaining a commitment to environmental responsibility.

We must embrace continuous learning, foster inclusive cultures, and always remember that at the heart of every technological advancement is the human element that drives meaningful change.

Thank you.''',
            'type': 'speech'
        }
    }
    return files


@pytest.fixture(scope="function")
def sample_scraped_data():
    """Create sample scraped LinkedIn post data."""
    from datetime import datetime, timedelta
    
    return [
        {
            "id": "itu_post_001",
            "content": "🌐 ITU is proud to announce the launch of our new Digital Inclusion Initiative, aimed at connecting the unconnected and bridging the digital divide globally. Through partnerships with governments and private sector, we're working to ensure that everyone has access to the transformative power of ICTs. #DigitalInclusion #Connectivity #SDGs",
            "author": "ITU Secretary-General",
            "post_date": datetime.now() - timedelta(days=1),
            "url": "https://linkedin.com/company/itu/posts/activity-001",
            "engagement": {"likes": 245, "comments": 32, "shares": 67}
        },
        {
            "id": "itu_post_002",
            "content": "🚀 The future of 5G is here! ITU's latest standards for 5G deployment in developing nations will accelerate digital transformation and enable innovative applications in healthcare, education, and smart cities. Together, we're building a more connected and sustainable world. #5G #Innovation #SmartCities",
            "author": "ITU Radiocommunication Bureau",
            "post_date": datetime.now() - timedelta(days=2),
            "url": "https://linkedin.com/company/itu/posts/activity-002",
            "engagement": {"likes": 189, "comments": 28, "shares": 45}
        },
        {
            "id": "itu_post_003",
            "content": "💡 Artificial Intelligence and sustainable development go hand in hand. ITU's AI for Good initiative continues to showcase how AI can address global challenges, from climate change to healthcare accessibility. Innovation with purpose is the key to our collective future. #AIforGood #Sustainability #Innovation",
            "author": "ITU Development Bureau",
            "post_date": datetime.now() - timedelta(days=3),
            "url": "https://linkedin.com/company/itu/posts/activity-003",
            "engagement": {"likes": 312, "comments": 54, "shares": 89}
        }
    ]


@pytest.fixture(scope="function")
def mock_services():
    """Create comprehensive mock services for testing."""
    mocks = {}
    
    # Mock Vector Database Service
    with patch('services.vector_db.VectorDBService') as mock_vdb:
        mock_vdb_instance = MagicMock()
        mock_vdb_instance.add_document.return_value = "doc_123"
        mock_vdb_instance.similarity_search.return_value = [
            {
                "id": "doc_1",
                "content": "Sample document content for RAG testing",
                "metadata": {"source": "test_file.txt", "type": "recommendation"}
            }
        ]
        mock_vdb_instance.collection_exists.return_value = True
        mock_vdb.return_value = mock_vdb_instance
        mocks['vector_db'] = mock_vdb_instance
    
    # Mock Azure AI Client
    with patch('integrations.azure_client.AzureAIClient') as mock_azure:
        mock_azure_instance = MagicMock()
        mock_azure_instance.generate_content.return_value = {
            "choices": [{
                "message": {
                    "content": "Generated LinkedIn post content using AI and RAG context."
                }
            }]
        }
        mock_azure_instance.is_healthy.return_value = True
        mock_azure.return_value = mock_azure_instance
        mocks['azure_client'] = mock_azure_instance
    
    # Mock LinkedIn Scraper
    with patch('integrations.linkedin_scraper.LinkedInScraper') as mock_scraper:
        mock_scraper_instance = MagicMock()
        mock_scraper_instance.scrape_company_posts.return_value = []
        mock_scraper_instance.is_healthy.return_value = True
        mock_scraper.return_value = mock_scraper_instance
        mocks['linkedin_scraper'] = mock_scraper_instance
    
    yield mocks


@pytest.fixture(scope="function")
def database_cleanup():
    """Ensure database cleanup after tests."""
    yield
    # Cleanup logic would go here for real database
    # For mocked tests, this is mainly a placeholder


@pytest.fixture(scope="function")
def performance_monitor():
    """Monitor performance metrics during tests."""
    import time
    import psutil
    import os
    
    process = psutil.Process(os.getpid())
    start_time = time.time()
    start_memory = process.memory_info().rss / 1024 / 1024  # MB
    
    metrics = {
        'start_time': start_time,
        'start_memory': start_memory
    }
    
    yield metrics
    
    end_time = time.time()
    end_memory = process.memory_info().rss / 1024 / 1024  # MB
    
    metrics.update({
        'end_time': end_time,
        'end_memory': end_memory,
        'duration': end_time - start_time,
        'memory_delta': end_memory - start_memory
    })


# Pytest configuration
def pytest_configure(config):
    """Configure pytest for end-to-end tests."""
    config.addinivalue_line(
        "markers", "performance: mark test as performance test"
    )
    config.addinivalue_line(
        "markers", "integration: mark test as integration test"
    )
    config.addinivalue_line(
        "markers", "e2e: mark test as end-to-end test"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers."""
    for item in items:
        # Add e2e marker to all tests in e2e directory
        if "e2e" in str(item.fspath):
            item.add_marker(pytest.mark.e2e)
        
        # Add performance marker to performance tests
        if "performance" in item.name or "test_performance" in str(item.fspath):
            item.add_marker(pytest.mark.performance)


# Custom assertions for end-to-end tests
def assert_api_response_success(response, expected_keys=None):
    """Assert API response is successful and contains expected keys."""
    assert response.status_code == 200
    
    if response.content_type and 'application/json' in response.content_type:
        import json
        data = json.loads(response.data)
        assert data.get('success') is True
        
        if expected_keys:
            for key in expected_keys:
                assert key in data


def assert_api_response_error(response, expected_status=400):
    """Assert API response contains error information."""
    assert response.status_code == expected_status
    
    if response.content_type and 'application/json' in response.content_type:
        import json
        data = json.loads(response.data)
        assert data.get('success') is False
        assert 'error' in data


def assert_performance_within_limits(duration, max_duration, memory_delta=None, max_memory_delta=None):
    """Assert performance metrics are within acceptable limits."""
    assert duration < max_duration, f"Operation took {duration:.2f}s, expected < {max_duration}s"
    
    if memory_delta is not None and max_memory_delta is not None:
        assert memory_delta < max_memory_delta, f"Memory increased by {memory_delta:.2f}MB, expected < {max_memory_delta}MB"


# Make custom assertions available to test modules
pytest.assert_api_response_success = assert_api_response_success
pytest.assert_api_response_error = assert_api_response_error
pytest.assert_performance_within_limits = assert_performance_within_limits