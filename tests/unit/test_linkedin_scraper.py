"""
Unit tests for LinkedIn Scraper
Tests scraping logic with mock HTML responses
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
from bs4 import BeautifulSoup

from integrations.linkedin_scraper import LinkedInScraper


class TestLinkedInScraper:
    """Test cases for LinkedInScraper class"""
    
    @pytest.fixture
    def scraper(self):
        """Create scraper instance for testing"""
        return LinkedInScraper(headless=True)
    
    @pytest.fixture
    def mock_post_html(self):
        """Mock HTML for a LinkedIn post"""
        return """
        <div data-urn="urn:li:activity:123456789">
            <div class="feed-shared-actor__name">ITU Official</div>
            <div class="feed-shared-text">
                <span dir="ltr">This is a test post about telecommunications and technology. 
                #ITU #Technology #Innovation</span>
            </div>
            <time datetime="2024-01-15T10:30:00Z">2 hours ago</time>
            <div class="social-counts-reactions__count">42</div>
            <div class="social-counts-comments__count">5</div>
            <div class="social-counts-shares__count">3</div>
        </div>
        """
    
    @pytest.fixture
    def mock_page_html(self, mock_post_html):
        """Mock HTML for a LinkedIn page with multiple posts"""
        return f"""
        <html>
        <body>
            {mock_post_html}
            <div data-urn="urn:li:activity:987654321">
                <div class="feed-shared-actor__name">ITU Tech Team</div>
                <div class="feed-shared-text">
                    <span dir="ltr">Another post about digital transformation. 
                    #DigitalTransformation #ITU</span>
                </div>
                <time datetime="2024-01-15T08:15:00Z">4 hours ago</time>
                <div class="social-counts-reactions__count">28</div>
                <div class="social-counts-comments__count">2</div>
                <div class="social-counts-shares__count">1</div>
            </div>
        </body>
        </html>
        """
    
    def test_extract_post_content_success(self, scraper, mock_post_html):
        """Test successful post content extraction"""
        soup = BeautifulSoup(mock_post_html, 'html.parser')
        post_element = soup.find('div', {'data-urn': True})
        
        # Mock driver for URL access
        scraper.driver = Mock()
        scraper.driver.current_url = "https://linkedin.com/company/itu"
        
        result = scraper.extract_post_content(post_element)
        
        assert result is not None
        assert result['content'] == "This is a test post about telecommunications and technology. #ITU #Technology #Innovation"
        assert result['author'] == "ITU Official"
        assert result['engagement_metrics']['likes'] == 42
        assert result['engagement_metrics']['comments'] == 5
        assert result['engagement_metrics']['shares'] == 3
        assert 'content_hash' in result
        assert 'id' in result
    
    def test_extract_post_content_empty_content(self, scraper):
        """Test extraction with empty content"""
        html = '<div data-urn="urn:li:activity:123"><div class="feed-shared-text"></div></div>'
        soup = BeautifulSoup(html, 'html.parser')
        post_element = soup.find('div', {'data-urn': True})
        
        result = scraper.extract_post_content(post_element)
        
        assert result is None
    
    def test_extract_text_content(self, scraper, mock_post_html):
        """Test text content extraction"""
        soup = BeautifulSoup(mock_post_html, 'html.parser')
        post_element = soup.find('div', {'data-urn': True})
        
        content = scraper._extract_text_content(post_element)
        
        assert "This is a test post about telecommunications and technology" in content
        assert "#ITU #Technology #Innovation" in content
    
    def test_extract_author(self, scraper, mock_post_html):
        """Test author extraction"""
        soup = BeautifulSoup(mock_post_html, 'html.parser')
        post_element = soup.find('div', {'data-urn': True})
        
        author = scraper._extract_author(post_element)
        
        assert author == "ITU Official"
    
    def test_extract_author_fallback(self, scraper):
        """Test author extraction fallback"""
        html = '<div data-urn="urn:li:activity:123"></div>'
        soup = BeautifulSoup(html, 'html.parser')
        post_element = soup.find('div', {'data-urn': True})
        
        author = scraper._extract_author(post_element)
        
        assert author == "Unknown Author"
    
    def test_extract_date_with_datetime(self, scraper, mock_post_html):
        """Test date extraction with datetime attribute"""
        soup = BeautifulSoup(mock_post_html, 'html.parser')
        post_element = soup.find('div', {'data-urn': True})
        
        date = scraper._extract_date(post_element)
        
        assert date is not None
        assert date.year == 2024
        assert date.month == 1
        assert date.day == 15
    
    def test_extract_engagement_metrics(self, scraper, mock_post_html):
        """Test engagement metrics extraction"""
        soup = BeautifulSoup(mock_post_html, 'html.parser')
        post_element = soup.find('div', {'data-urn': True})
        
        metrics = scraper._extract_engagement_metrics(post_element)
        
        assert metrics['likes'] == 42
        assert metrics['comments'] == 5
        assert metrics['shares'] == 3
    
    def test_parse_engagement_number_basic(self, scraper):
        """Test parsing basic engagement numbers"""
        assert scraper._parse_engagement_number("42") == 42
        assert scraper._parse_engagement_number("1,234") == 1234
        assert scraper._parse_engagement_number("") == 0
        assert scraper._parse_engagement_number("invalid") == 0
    
    def test_parse_engagement_number_with_k(self, scraper):
        """Test parsing engagement numbers with K suffix"""
        assert scraper._parse_engagement_number("1.2K") == 1200
        assert scraper._parse_engagement_number("5K") == 5000
        assert scraper._parse_engagement_number("10.5k") == 10500
    
    def test_parse_engagement_number_with_m(self, scraper):
        """Test parsing engagement numbers with M suffix"""
        assert scraper._parse_engagement_number("1.5M") == 1500000
        assert scraper._parse_engagement_number("2M") == 2000000
    
    def test_parse_relative_date(self, scraper):
        """Test parsing relative date strings"""
        now = datetime.now()
        
        # Test hours ago
        result = scraper._parse_relative_date("2 hours ago")
        expected = now - timedelta(hours=2)
        assert abs((result - expected).total_seconds()) < 60  # Within 1 minute
        
        # Test days ago
        result = scraper._parse_relative_date("3 days ago")
        expected = now - timedelta(days=3)
        assert abs((result - expected).total_seconds()) < 3600  # Within 1 hour
        
        # Test invalid input
        result = scraper._parse_relative_date("invalid date")
        assert result is None
    
    def test_clean_text(self, scraper):
        """Test text cleaning functionality"""
        dirty_text = "This is a   test   with   extra   spaces and 5 likes and Follow button"
        
        clean_text = scraper._clean_text(dirty_text)
        
        assert "This is a test with extra spaces" in clean_text
        assert "5 likes" not in clean_text  # Should be removed
        assert "Follow" not in clean_text  # Should be removed
    
    def test_generate_post_id(self, scraper):
        """Test post ID generation"""
        content = "Test post content"
        author = "Test Author"
        post_date = datetime(2024, 1, 15, 10, 30, 0)
        
        post_id = scraper._generate_post_id(content, author, post_date)
        
        assert len(post_id) == 16
        assert isinstance(post_id, str)
        
        # Same inputs should generate same ID
        post_id2 = scraper._generate_post_id(content, author, post_date)
        assert post_id == post_id2
    
    def test_create_content_hash(self, scraper):
        """Test content hash creation"""
        content1 = "This is a test post"
        content2 = "This   is   a   test   post"  # Extra spaces
        content3 = "This is a different post"
        
        hash1 = scraper._create_content_hash(content1)
        hash2 = scraper._create_content_hash(content2)
        hash3 = scraper._create_content_hash(content3)
        
        assert len(hash1) == 32  # MD5 hash length
        assert hash1 == hash2  # Should be same after normalization
        assert hash1 != hash3  # Different content should have different hash
    
    def test_is_duplicate_detection(self, scraper):
        """Test duplicate detection"""
        content1 = "This is a test post"
        content2 = "This is a test post"  # Same content
        content3 = "This is a different post"
        
        # First occurrence should not be duplicate
        assert not scraper._is_duplicate(content1)
        
        # Same content should be detected as duplicate
        assert scraper._is_duplicate(content2)
        
        # Different content should not be duplicate
        assert not scraper._is_duplicate(content3)
    
    def test_validate_scraped_data_valid(self, scraper):
        """Test validation with valid data"""
        valid_data = {
            'id': 'test123',
            'content': 'This is a valid post with enough content',
            'author': 'Test Author',
            'content_hash': 'a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6'  # 32 valid hex characters
        }
        
        assert scraper.validate_scraped_data(valid_data) is True
    
    def test_validate_scraped_data_missing_fields(self, scraper):
        """Test validation with missing required fields"""
        invalid_data = {
            'id': 'test123',
            'content': 'Valid content',
            # Missing 'author' and 'content_hash'
        }
        
        assert scraper.validate_scraped_data(invalid_data) is False
    
    def test_validate_scraped_data_short_content(self, scraper):
        """Test validation with content too short"""
        invalid_data = {
            'id': 'test123',
            'content': 'Short',  # Too short
            'author': 'Test Author',
            'content_hash': 'a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6'
        }
        
        assert scraper.validate_scraped_data(invalid_data) is False
    
    def test_validate_scraped_data_invalid_hash(self, scraper):
        """Test validation with invalid content hash"""
        invalid_data = {
            'id': 'test123',
            'content': 'This is valid content',
            'author': 'Test Author',
            'content_hash': 'invalid_hash'  # Invalid format (not 32 hex chars)
        }
        
        assert scraper.validate_scraped_data(invalid_data) is False
    
    @patch('integrations.linkedin_scraper.webdriver.Chrome')
    def test_setup_driver(self, mock_chrome, scraper):
        """Test WebDriver setup"""
        mock_driver = Mock()
        mock_chrome.return_value = mock_driver
        
        scraper._setup_driver()
        
        assert scraper.driver == mock_driver
        mock_chrome.assert_called_once()
        mock_driver.execute_script.assert_called()
        mock_driver.set_window_size.assert_called_with(1366, 768)
    
    @patch('integrations.linkedin_scraper.webdriver.Chrome')
    def test_setup_driver_failure(self, mock_chrome, scraper):
        """Test WebDriver setup failure"""
        mock_chrome.side_effect = Exception("Chrome not found")
        
        with pytest.raises(Exception, match="Chrome not found"):
            scraper._setup_driver()
    
    def test_find_post_elements(self, scraper, mock_page_html):
        """Test finding post elements in HTML"""
        soup = BeautifulSoup(mock_page_html, 'html.parser')
        
        elements = scraper._find_post_elements(soup)
        
        assert len(elements) == 2  # Should find 2 posts
        assert all(elem.get('data-urn') for elem in elements)
    
    def test_find_post_elements_no_posts(self, scraper):
        """Test finding post elements when none exist"""
        html = "<html><body><div>No posts here</div></body></html>"
        soup = BeautifulSoup(html, 'html.parser')
        
        elements = scraper._find_post_elements(soup)
        
        assert len(elements) == 0
    
    @patch('integrations.linkedin_scraper.LinkedInScraper._setup_driver')
    @patch('integrations.linkedin_scraper.WebDriverWait')
    @patch('integrations.linkedin_scraper.BeautifulSoup')
    def test_scrape_company_posts_success(self, mock_bs, mock_wait, mock_setup, scraper, mock_page_html):
        """Test successful company posts scraping"""
        # Setup mocks
        mock_driver = Mock()
        scraper.driver = mock_driver
        mock_driver.page_source = mock_page_html
        mock_driver.current_url = "https://linkedin.com/company/itu"
        
        mock_soup = BeautifulSoup(mock_page_html, 'html.parser')
        mock_bs.return_value = mock_soup
        
        # Mock WebDriverWait
        mock_wait_instance = Mock()
        mock_wait.return_value = mock_wait_instance
        
        result = scraper.scrape_company_posts("https://linkedin.com/company/itu", max_posts=10)
        
        assert isinstance(result, list)
        mock_driver.get.assert_called_once()
        mock_driver.quit.assert_called_once()
    
    def test_scrape_company_posts_driver_error(self, scraper):
        """Test scraping with driver error"""
        # Set driver to None to trigger setup, then mock setup to fail
        scraper.driver = None
        
        with patch.object(scraper, '_setup_driver', side_effect=Exception("Driver setup failed")):
            result = scraper.scrape_company_posts("https://linkedin.com/company/itu")
        
        assert result == []
    
    def test_handle_rate_limiting(self, scraper):
        """Test rate limiting handler"""
        with patch('time.sleep') as mock_sleep:
            scraper.handle_rate_limiting()
            mock_sleep.assert_called_once_with(2.0)