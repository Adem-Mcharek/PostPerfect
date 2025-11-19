"""
LinkedIn Scraper Service
Implements ITU post extraction with content parsing and duplicate detection
Enhanced with working scraper logic from Workshop
"""

import hashlib
import json
import logging
import os
import re
import time
import unicodedata
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException


@dataclass
class ScrapedPost:
    """Data model for scraped LinkedIn posts"""
    id: str
    content: str
    author: str
    post_date: datetime
    engagement_metrics: Dict
    source_url: str
    content_hash: str


class LinkedInScraper:
    """LinkedIn scraper for ITU post extraction with authentication"""
    
    def __init__(self, headless: bool = True, timeout: int = 10):
        """
        Initialize LinkedIn scraper with persistent session management
        
        Args:
            headless: Run browser in headless mode
            timeout: Default timeout for web operations
        """
        self.headless = headless
        self.timeout = timeout
        self.driver = None
        self.scraped_hashes = set()  # Track content hashes for duplicate detection
        self.scraped_post_ids = set()  # Track scraped posts for duplicate prevention
        self.logger = logging.getLogger(__name__)
        self.is_authenticated = False
        
        # Persistent session management
        self.session_file = os.path.join(os.getcwd(), "linkedin_session.json")
        self.profile_dir = os.path.join(os.getcwd(), "browser_profile")
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        
        # Ensure profile directory exists
        os.makedirs(self.profile_dir, exist_ok=True)
        
    def _setup_driver(self) -> None:
        """Setup Chrome WebDriver with persistent profile and consistent options"""
        chrome_options = Options()
        
        # Use persistent user data directory for session persistence
        chrome_options.add_argument(f"--user-data-dir={self.profile_dir}")
        chrome_options.add_argument("--profile-directory=linkedin-scraper")
        
        if self.headless:
            chrome_options.add_argument("--headless")
            
        # Security and performance options for scraping
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--disable-web-security")
        chrome_options.add_argument("--allow-running-insecure-content")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Consistent user agent for session continuity
        chrome_options.add_argument(f"--user-agent={self.user_agent}")
        
        # Additional options for session persistence and stability
        chrome_options.add_argument("--disable-background-timer-throttling")
        chrome_options.add_argument("--disable-backgrounding-occluded-windows")
        chrome_options.add_argument("--disable-renderer-backgrounding")
        chrome_options.add_argument("--disable-features=TranslateUI")
        chrome_options.add_argument("--disable-ipc-flooding-protection")
        
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.driver.set_window_size(1366, 768)
            self.logger.info("WebDriver initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize WebDriver: {e}")
            raise
    
    def _check_existing_session(self) -> bool:
        """Check if we're already logged into LinkedIn"""
        try:
            if not self.driver:
                self._setup_driver()
            
            # Try to access LinkedIn feed to check if logged in
            self.driver.get("https://www.linkedin.com/feed/")
            time.sleep(3)
            
            # Check for login indicators
            current_url = self.driver.current_url.lower()
            if any(indicator in current_url for indicator in ["feed", "mynetwork", "jobs", "messaging", "notifications"]):
                self.logger.info("Existing LinkedIn session found - already logged in")
                self.is_authenticated = True
                return True
            
            # Check for logged-in UI elements
            login_indicators = [
                "nav[aria-label*='Primary Navigation']",
                ".global-nav__primary-items",
                ".feed-identity-module",
                "[aria-label*='Profile']",
                ".global-nav__me"
            ]
            
            for selector in login_indicators:
                try:
                    WebDriverWait(self.driver, 2).until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                    self.logger.info(f"Existing session validated via element: {selector}")
                    self.is_authenticated = True
                    return True
                except TimeoutException:
                    continue
            
            self.logger.info("No existing LinkedIn session found")
            return False
            
        except Exception as e:
            self.logger.warning(f"Session check failed: {e}")
            return False
    
    def _save_session_info(self, username: str) -> None:
        """Save session information for future reference"""
        try:
            session_info = {
                'username': username,
                'login_time': datetime.now().isoformat(),
                'user_agent': self.user_agent,
                'profile_dir': self.profile_dir
            }
            
            with open(self.session_file, 'w') as f:
                json.dump(session_info, f, indent=2)
                
            self.logger.info("Session information saved")
            
        except Exception as e:
            self.logger.warning(f"Failed to save session info: {e}")
    
    def _load_session_info(self) -> dict:
        """Load existing session information"""
        try:
            if os.path.exists(self.session_file):
                with open(self.session_file, 'r') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            self.logger.warning(f"Failed to load session info: {e}")
            return {}
    
    def login(self, username: str, password: str) -> bool:
        """
        Login to LinkedIn with credentials
        
        Args:
            username: LinkedIn email/username
            password: LinkedIn password
            
        Returns:
            True if login successful, False otherwise
        """
        try:
            if not self.driver:
                self._setup_driver()
            
            self.logger.info("Logging into LinkedIn...")
            
            # Navigate to login page
            self.driver.get("https://www.linkedin.com/login")
            time.sleep(3)
            
            # Find and fill username
            username_field = WebDriverWait(self.driver, self.timeout).until(
                EC.presence_of_element_located((By.ID, "username"))
            )
            username_field.send_keys(username)
            
            # Find and fill password
            password_field = self.driver.find_element(By.ID, "password")
            password_field.send_keys(password)
            
            # Click login button
            login_button = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
            login_button.click()
            
            time.sleep(5)
            
            # Check for and handle security challenges
            if "challenge" in self.driver.current_url or "security" in self.driver.current_url:
                self.logger.warning("Security challenge detected - attempting to continue")
                # Try to wait for challenge completion
                for attempt in range(3):
                    time.sleep(5)
                    if "challenge" not in self.driver.current_url and "security" not in self.driver.current_url:
                        self.logger.info("Security challenge appears to be resolved")
                        break
                    self.logger.warning(f"Challenge still present (attempt {attempt + 1}/3)")
            
            # Enhanced login detection with multiple methods
            login_success = False
            
            # Method 1: Check current URL for logged-in indicators
            current_url = self.driver.current_url.lower()
            if any(indicator in current_url for indicator in ["feed", "mynetwork", "jobs", "messaging", "notifications"]):
                login_success = True
                self.logger.info(f"Login detected via URL: {current_url}")
            
            # Method 2: Look for LinkedIn navigation elements that appear when logged in
            if not login_success:
                try:
                    # Look for elements that only appear when logged in
                    login_indicators = [
                        "nav[aria-label*='Primary Navigation']",
                        "[data-test-id='nav-primary-navigation']",
                        ".global-nav__primary-items",
                        ".feed-identity-module",
                        "[aria-label*='Profile']",
                        ".global-nav__me"
                    ]
                    
                    for selector in login_indicators:
                        try:
                            WebDriverWait(self.driver, 3).until(
                                EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                            )
                            login_success = True
                            self.logger.info(f"Login detected via element: {selector}")
                            break
                        except TimeoutException:
                            continue
                            
                except Exception as e:
                    self.logger.debug(f"Element-based login detection failed: {e}")
            
            # Method 3: Check for absence of login form
            if not login_success:
                try:
                    # If we don't see a login form, we're probably logged in
                    login_form = self.driver.find_elements(By.CSS_SELECTOR, "form[data-test-id='sign-in-form'], .login-form")
                    if not login_form:
                        # Additional check: look for any sign of being on the main LinkedIn site
                        if "linkedin.com" in self.driver.current_url and "login" not in self.driver.current_url:
                            login_success = True
                            self.logger.info("Login detected via absence of login form")
                except Exception as e:
                    self.logger.debug(f"Login form detection failed: {e}")
            
            if login_success:
                self.is_authenticated = True
                self.logger.info("Login successful - authentication confirmed")
                # Save session information for future use
                self._save_session_info(username)
                return True
            else:
                self.logger.warning("Login status uncertain - proceeding with caution")
                # Don't fail completely, but mark as not authenticated
                self.is_authenticated = False
                return False
                
        except Exception as e:
            self.logger.error(f"Login failed: {e}")
            return False
    
    def scrape_company_posts(self, company_url: str, max_posts: int = 50, username: str = None, password: str = None) -> List[Dict]:
        """
        Scrape posts from a LinkedIn company page with authentication
        
        Args:
            company_url: LinkedIn company page URL
            max_posts: Maximum number of posts to scrape
            username: LinkedIn username/email (optional but recommended)
            password: LinkedIn password (optional but recommended)
            
        Returns:
            List of scraped post dictionaries
        """
        posts = []
        
        try:
            if not self.driver:
                self._setup_driver()
            
            # Check for existing session first
            if not self.is_authenticated:
                session_exists = self._check_existing_session()
                if session_exists:
                    self.logger.info("Using existing LinkedIn session - no login required")
                elif username and password:
                    login_success = self.login(username, password)
                    if not login_success:
                        self.logger.warning("Login failed, continuing with public access (limited data)")
                else:
                    self.logger.info("No credentials provided and no existing session, using public access (limited data)")
            
            self.logger.info(f"Scraping posts from: {company_url}")
            
            # Navigate to company page
            self.driver.get(company_url)
            time.sleep(5)
            
            # Wait for page to load
            WebDriverWait(self.driver, self.timeout).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Enhanced scrolling to load more posts
            self._enhanced_scroll_and_load_posts(max_scrolls=20)
            
            # Extract posts with enhanced logic
            posts = self._extract_posts_with_multiple_selectors(max_posts)
                    
        except Exception as e:
            self.logger.error(f"Error scraping company posts: {e}")
            
        finally:
            # Ensure proper cleanup
            self._cleanup_driver()
                
        self.logger.info(f"Successfully scraped {len(posts)} unique posts")
        return posts
    
    def extract_post_content(self, post_element) -> Optional[Dict]:
        """
        Extract content and metadata from a post element
        
        Args:
            post_element: BeautifulSoup element containing post data
            
        Returns:
            Dictionary with post data or None if extraction fails
        """
        try:
            # Extract post text content
            content = self._extract_text_content(post_element)
            if not content or len(content.strip()) < 10:
                return None
                
            # Extract author information
            author = self._extract_author(post_element)
            
            # Extract post date
            post_date = self._extract_date(post_element)
            
            # Extract engagement metrics
            engagement = self._extract_engagement_metrics(post_element)
            
            # Generate unique post ID
            post_id = self._generate_post_id(content, author, post_date)
            
            # Create content hash for duplicate detection
            content_hash = self._create_content_hash(content)
            
            return {
                'id': post_id,
                'content': content.strip(),
                'author': author,
                'post_date': post_date,
                'engagement_metrics': engagement,
                'source_url': self.driver.current_url if self.driver else '',
                'content_hash': content_hash
            }
            
        except Exception as e:
            self.logger.error(f"Error extracting post content: {e}")
            return None
    
    def handle_rate_limiting(self) -> None:
        """Handle rate limiting by implementing delays"""
        delay = 2.0  # Base delay in seconds
        self.logger.info(f"Applying rate limiting delay: {delay}s")
        time.sleep(delay)
    
    def validate_scraped_data(self, data: Dict) -> bool:
        """
        Validate scraped post data
        
        Args:
            data: Post data dictionary
            
        Returns:
            True if data is valid, False otherwise
        """
        required_fields = ['id', 'content', 'author', 'content_hash']
        
        # Check required fields
        for field in required_fields:
            if field not in data or not data[field]:
                self.logger.warning(f"Missing or empty required field: {field}")
                return False
        
        # Validate content length
        if len(data['content'].strip()) < 10:
            self.logger.warning("Content too short")
            return False
            
        # Validate content hash format
        if not re.match(r'^[a-f0-9]{32}$', data['content_hash']):
            self.logger.warning("Invalid content hash format")
            return False
            
        return True
    
    def _enhanced_scroll_and_load_posts(self, max_scrolls: int = 20) -> None:
        """Enhanced scrolling to load all posts with load more button clicking"""
        self.logger.info("Starting enhanced scrolling to load posts...")
        
        scroll_pause_time = 3
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        no_change_count = 0
        consecutive_no_new_posts = 0
        last_post_count = 0
        
        for scroll in range(max_scrolls):
            # Scroll down to bottom
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(scroll_pause_time)
            
            # Try clicking various "load more" buttons
            load_more_selectors = [
                "button[aria-label*='more']",
                "button[class*='show-more']", 
                "button[class*='see-more']",
                "button[aria-label*='Show more posts']",
                "button[aria-label*='Load more']",
                ".scaffold-finite-scroll__load-button",
                "button[data-control-name*='load_more']"
            ]
            
            for selector in load_more_selectors:
                try:
                    buttons = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for button in buttons:
                        if button.is_displayed() and button.is_enabled():
                            self.logger.debug(f"Clicking load more button: {selector}")
                            self.driver.execute_script("arguments[0].click();", button)
                            time.sleep(2)
                            break
                except:
                    continue
            
            # Count current posts to track progress
            soup = BeautifulSoup(self.driver.page_source, "html.parser")
            current_post_selectors = [
                "div[data-urn*='activity']",
                "article",
                "div.feed-shared-update-v2"
            ]
            
            current_post_count = 0
            for selector in current_post_selectors:
                posts = soup.select(selector)
                if posts:
                    current_post_count = len(posts)
                    break
            
            # Check if we're getting new posts
            if current_post_count > last_post_count:
                self.logger.debug(f"Found {current_post_count} total posts (+{current_post_count - last_post_count} new)")
                last_post_count = current_post_count
                consecutive_no_new_posts = 0
            else:
                consecutive_no_new_posts += 1
                self.logger.debug(f"Found {current_post_count} total posts (no new posts)")
            
            # Calculate new scroll height and compare with last scroll height
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            
            if new_height == last_height:
                no_change_count += 1
            else:
                no_change_count = 0
                
            # Stop if no new content for several attempts
            if no_change_count >= 3 and consecutive_no_new_posts >= 3:
                self.logger.info(f"No more content to load after {scroll + 1} scrolls")
                break
                
            last_height = new_height
            
        self.logger.info(f"Finished scrolling with {last_post_count} posts detected")
    
    def _find_post_elements(self, soup: BeautifulSoup) -> List:
        """Find post elements in the page HTML"""
        # Try multiple selectors for LinkedIn post containers
        selectors = [
            'div[data-urn*="activity"]',
            'article',
            'div.feed-shared-update-v2',
            'div[class*="activity"]'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                self.logger.debug(f"Found {len(elements)} posts with selector: {selector}")
                return elements
                
        self.logger.warning("No post elements found with any selector")
        return []
    
    def _extract_text_content(self, element) -> str:
        """Extract text content from post element"""
        # Try multiple selectors for post text
        text_selectors = [
            '.feed-shared-text span[dir="ltr"]',
            '.feed-shared-update-v2__description',
            '.feed-shared-text',
            '.update-components-text span'
        ]
        
        for selector in text_selectors:
            text_element = element.select_one(selector)
            if text_element:
                text = text_element.get_text(strip=True)
                if text:
                    return self._clean_text(text)
        
        # Fallback: get all text from element
        all_text = element.get_text(separator=' ', strip=True)
        return self._clean_text(all_text) if all_text else ""
    
    def _extract_author(self, element) -> str:
        """Extract author name from post element"""
        author_selectors = [
            '.feed-shared-actor__name',
            '.update-components-actor__name',
            '.feed-shared-actor__title'
        ]
        
        for selector in author_selectors:
            author_element = element.select_one(selector)
            if author_element:
                author = author_element.get_text(strip=True)
                if author:
                    return author
                    
        return "Unknown Author"
    
    def _extract_date(self, element) -> Optional[datetime]:
        """Extract post date from element"""
        date_selectors = [
            'time[datetime]',
            'time',
            '.feed-shared-actor__sub-description time'
        ]
        
        for selector in date_selectors:
            date_element = element.select_one(selector)
            if date_element:
                # Try datetime attribute first
                datetime_attr = date_element.get('datetime')
                if datetime_attr:
                    try:
                        return datetime.fromisoformat(datetime_attr.replace('Z', '+00:00'))
                    except ValueError:
                        pass
                
                # Try parsing text content
                date_text = date_element.get_text(strip=True)
                if date_text:
                    return self._parse_relative_date(date_text)
        
        return None
    
    def _extract_engagement_metrics(self, element) -> Dict:
        """Extract engagement metrics (likes, comments, shares)"""
        metrics = {'likes': 0, 'comments': 0, 'shares': 0}
        
        # Extract likes
        likes_selectors = [
            '.social-counts-reactions__count',
            '[aria-label*="reaction"]',
            '[aria-label*="like"]'
        ]
        
        for selector in likes_selectors:
            likes_element = element.select_one(selector)
            if likes_element:
                likes_text = likes_element.get_text(strip=True)
                metrics['likes'] = self._parse_engagement_number(likes_text)
                break
        
        # Extract comments
        comments_selectors = [
            '.social-counts-comments__count',
            '[aria-label*="comment"]'
        ]
        
        for selector in comments_selectors:
            comments_element = element.select_one(selector)
            if comments_element:
                comments_text = comments_element.get_text(strip=True)
                metrics['comments'] = self._parse_engagement_number(comments_text)
                break
        
        # Extract shares
        shares_selectors = [
            '.social-counts-shares__count',
            '[aria-label*="share"]',
            '[aria-label*="repost"]'
        ]
        
        for selector in shares_selectors:
            shares_element = element.select_one(selector)
            if shares_element:
                shares_text = shares_element.get_text(strip=True)
                metrics['shares'] = self._parse_engagement_number(shares_text)
                break
        
        return metrics
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text content"""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Remove common UI elements
        ui_patterns = [
            r'\d+\s*(like|comment|share|repost)s?',
            r'View profile',
            r'Follow',
            r'Message',
            r'Connect'
        ]
        
        for pattern in ui_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
        
        return text.strip()
    
    def _parse_engagement_number(self, text: str) -> int:
        """Parse engagement number from text (e.g., '1.2K' -> 1200)"""
        if not text:
            return 0
        
        text = text.replace(',', '').strip()
        
        if 'K' in text.upper():
            try:
                return int(float(text.upper().replace('K', '')) * 1000)
            except ValueError:
                return 0
        elif 'M' in text.upper():
            try:
                return int(float(text.upper().replace('M', '')) * 1000000)
            except ValueError:
                return 0
        else:
            try:
                return int(text)
            except ValueError:
                return 0
    
    def _parse_relative_date(self, date_text: str) -> Optional[datetime]:
        """Parse relative date text (e.g., '2 hours ago')"""
        if not date_text:
            return None
        
        now = datetime.now()
        
        # Parse patterns like "2 hours ago", "1 day ago", etc.
        patterns = [
            (r'(\d+)\s*(?:hour|hr)s?\s*ago', 'hours'),
            (r'(\d+)\s*(?:minute|min)s?\s*ago', 'minutes'),
            (r'(\d+)\s*(?:day|d)s?\s*ago', 'days'),
            (r'(\d+)\s*(?:week|w)s?\s*ago', 'weeks'),
            (r'(\d+)\s*(?:month|mo)s?\s*ago', 'months'),
            (r'(\d+)\s*(?:year|yr)s?\s*ago', 'years')
        ]
        
        for pattern, unit in patterns:
            match = re.search(pattern, date_text, re.IGNORECASE)
            if match:
                value = int(match.group(1))
                if unit == 'hours':
                    return now - timedelta(hours=value)
                elif unit == 'minutes':
                    return now - timedelta(minutes=value)
                elif unit == 'days':
                    return now - timedelta(days=value)
                elif unit == 'weeks':
                    return now - timedelta(weeks=value)
                elif unit == 'months':
                    return now - timedelta(days=value * 30)  # Approximate
                elif unit == 'years':
                    return now - timedelta(days=value * 365)  # Approximate
        
        return None
    
    def _generate_post_id(self, content: str, author: str, post_date: Optional[datetime]) -> str:
        """Generate unique post ID"""
        date_str = post_date.isoformat() if post_date else "unknown"
        id_string = f"{author}_{date_str}_{content[:50]}"
        return hashlib.md5(id_string.encode()).hexdigest()[:16]
    
    def _create_content_hash(self, content: str) -> str:
        """Create hash for duplicate detection"""
        # Normalize content for hashing
        normalized = re.sub(r'\s+', ' ', content.lower().strip())
        return hashlib.md5(normalized.encode()).hexdigest()
    
    def _is_duplicate(self, content: str) -> bool:
        """Check if content is duplicate based on hash"""
        content_hash = self._create_content_hash(content)
        
        if content_hash in self.scraped_hashes:
            return True
        
        self.scraped_hashes.add(content_hash)
        return False
    
    def _extract_posts_with_multiple_selectors(self, max_posts: int) -> List[Dict]:
        """Extract posts using multiple selectors and enhanced logic from Workshop"""
        self.logger.info("Extracting posts with multiple selectors...")
        
        soup = BeautifulSoup(self.driver.page_source, "html.parser")
        posts_data = []
        
        # Try different selectors for posts (from Workshop logic)
        post_selectors = [
            "div[data-urn*='activity']",
            "article",
            "div.feed-shared-update-v2", 
            "div[class*='activity'][class*='feed']",
            "div.relative.feed-shared-update-v2",
            "div[class*='activity-']",
            "div[class*='update-v2']"
        ]
        
        containers = []
        for selector in post_selectors:
            found = soup.select(selector)
            if found:
                self.logger.debug(f"Found {len(found)} posts with selector: {selector}")
                containers.extend(found)
                break
        
        if not containers:
            self.logger.warning("No posts found with any selector")
            if not self.is_authenticated:
                self.logger.info("Try providing LinkedIn credentials for better results")
            return []
    
        # Enhanced duplicate removal with multiple criteria
        unique_containers = []
        seen_ids = set()
        seen_content_hashes = set()
        
        for container in containers:
            # Extract potential ID
            post_id = self._extract_post_id(container)
            
            # Create content hash for duplicate detection
            text_content = container.get_text(strip=True)
            content_hash = hashlib.md5(text_content.encode()).hexdigest()[:12]
            
            # Check multiple criteria for uniqueness
            unique_key = f"{post_id}_{content_hash}"
            
            if unique_key not in seen_ids and content_hash not in seen_content_hashes:
                unique_containers.append(container)
                seen_ids.add(unique_key)
                seen_content_hashes.add(content_hash)
        
        self.logger.info(f"Processing {len(unique_containers)} unique posts (removed {len(containers) - len(unique_containers)} duplicates)")
        
        successful_extractions = 0
        for i, container in enumerate(unique_containers[:max_posts]):
            try:
                post_data = self._extract_single_post_enhanced(container, i+1)
                if post_data and post_data.get("content", "").strip():
                    posts_data.append(post_data)
                    successful_extractions += 1
            except Exception as e:
                self.logger.warning(f"Error extracting post {i+1}: {e}")
                continue
        
        self.logger.info(f"Successfully extracted {successful_extractions} posts")
        return posts_data
    
    def _extract_post_id(self, container) -> str:
        """Extract unique post ID from container"""
        # Try to find data-urn or similar unique identifier
        post_id = None
        
        # Try various ID attributes
        id_attributes = ['data-urn', 'data-id', 'id', 'data-activity-urn']
        for attr in id_attributes:
            if container.get(attr):
                post_id = container.get(attr)
                break
        
        # If no direct ID found, create hash from content
        if not post_id:
            content_text = container.get_text(strip=True)[:200]  # First 200 chars
            post_id = hashlib.md5(content_text.encode()).hexdigest()[:12]
        
        return post_id
    
    def _extract_single_post_enhanced(self, container, post_num: int) -> Optional[Dict]:
        """Extract data from a single post container with enhanced Workshop logic"""
        # Extract post ID first
        post_id = self._extract_post_id(container)
        
        # Try multiple text selectors (from Workshop)
        text_selectors = [
            ".feed-shared-text span[dir='ltr']",
            ".feed-shared-update-v2__description",
            ".feed-shared-text",
            ".update-components-text span",
            "[class*='description'] span",
            ".social-activity-text span"
        ]
        
        post_text = ""
        for selector in text_selectors:
            element = container.select_one(selector)
            if element:
                post_text = element.get_text(strip=True)
                if post_text:
                    break
        
        # If no text found, try getting any text from the container
        if not post_text:
            # Get all text but filter out navigation/ui elements
            all_text = container.get_text(separator=" ", strip=True)
            # Remove common UI text patterns
            ui_patterns = [
                r'\d+\s*(like|comment|share|repost)s?',
                r'View profile',
                r'Follow',
                r'Message',
                r'Connect',
                r'See more',
                r'Show more'
            ]
            for pattern in ui_patterns:
                all_text = re.sub(pattern, '', all_text, flags=re.IGNORECASE)
            
            # Take first meaningful chunk of text
            words = all_text.split()
            if len(words) > 10:  # Only if we have substantial text
                post_text = ' '.join(words[:50])  # First 50 words
        
        # Check for duplicates
        content_hash = hashlib.md5(post_text.encode()).hexdigest()[:8]
        if self._is_duplicate_post(post_id, content_hash):
            self.logger.debug(f"Skipping duplicate post {post_num}")
            return None
        
        # Clean the post text (remove emojis, normalize)
        clean_post_text = self._clean_text_enhanced(post_text)
        
        # Extract hashtags and mentions
        hashtags = self._extract_hashtags(post_text)
        mentions = self._extract_mentions(post_text)
        
        # Remove hashtags and mentions from clean text for better readability
        final_clean_text = clean_post_text
        for hashtag in hashtags:
            final_clean_text = final_clean_text.replace(hashtag, "").strip()
        for mention in mentions:
            final_clean_text = final_clean_text.replace(mention, "").strip()
        
        # Normalize whitespace again after removals
        final_clean_text = re.sub(r'\s+', ' ', final_clean_text).strip()
        
        # Detect reposts
        repost_info = self._detect_repost(container)
        
        # Enhanced engagement extraction with multiple approaches
        engagement_text = container.get_text()
        
        # Extract engagement metrics
        likes_count, comments_count, shares_count = self._extract_engagement_enhanced(container, engagement_text)
        
        # Enhanced date extraction
        date_text, timestamp = self._extract_date_enhanced(container)
        
        # Extract author with enhanced logic
        author = self._extract_author_enhanced(container)
        
        post_data = {
            'id': post_id,
            'content': final_clean_text,
            'author': author,
            'post_date': self._parse_relative_date(date_text) if date_text else datetime.now(),
            'engagement_metrics': {
                'likes': self._convert_to_number(likes_count),
                'comments': self._convert_to_number(comments_count),
                'shares': self._convert_to_number(shares_count)
            },
            'source_url': self.driver.current_url if self.driver else '',
            'content_hash': content_hash,
            'repost_info': repost_info,
            'hashtags': hashtags,
            'mentions': mentions
        }
        
        self.logger.debug(f"Extracted post {post_num} (ID: {post_id[:8]}...): {final_clean_text[:50]}...")
        return post_data
    
    def _is_duplicate_post(self, post_id: str, content_hash: str) -> bool:
        """Check if post is duplicate based on ID and content hash"""
        unique_key = f"{post_id}_{content_hash}"
        
        if unique_key in self.scraped_post_ids:
            return True
        
        self.scraped_post_ids.add(unique_key)
        return False
    
    def _clean_text_enhanced(self, text: str) -> str:
        """Clean text by removing emojis and normalizing whitespace (from Workshop)"""
        if not text:
            return ""
        
        # Remove emojis and other unicode symbols while preserving text
        # Keep: letters, numbers, basic punctuation, spaces
        cleaned = ''.join(char for char in text if (
            char.isalnum() or 
            char.isspace() or 
            char in '.,!?@#$%^&*()_+-=[]{}|;:\'\"<>/\\`~' or
            (ord(char) < 127 and not unicodedata.category(char).startswith('S'))
        ))
        
        # Normalize whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned).strip()
        
        # Remove "hashtag#" artifacts but preserve the hashtag
        cleaned = re.sub(r'hashtag#', '#', cleaned)
        
        # Remove extra spaces around punctuation
        cleaned = re.sub(r'\s+([,.!?])', r'\1', cleaned)
        
        # Remove excessive dots/ellipsis
        cleaned = re.sub(r'\.{4,}', '...', cleaned)
        
        return cleaned
    
    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text"""
        if not text:
            return []
        
        # Find hashtags (including those with hashtag# prefix)
        hashtag_pattern = r'(?:hashtag#|#)([a-zA-Z0-9_]+)'
        hashtags = re.findall(hashtag_pattern, text, re.IGNORECASE)
        
        # Remove duplicates and return as formatted hashtags
        unique_hashtags = list(set(hashtags))
        return [f"#{tag}" for tag in unique_hashtags if tag]
    
    def _extract_mentions(self, text: str) -> List[str]:
        """Extract mentions from text - both @mentions and LinkedIn name patterns"""
        if not text:
            return []
        
        mentions = []
        
        # Find traditional @mentions
        mention_pattern = r'@([a-zA-Z0-9_.]+)'
        at_mentions = re.findall(mention_pattern, text)
        mentions.extend([f"@{mention}" for mention in at_mentions if mention])
        
        # Find LinkedIn-style name mentions (names that are likely people)
        name_patterns = [
            # Pattern: Dr./Prof./Mr./Ms. Name Name
            r'\b(?:Dr\.?|Prof\.?|Mr\.?|Ms\.?|Mrs\.?)\s+([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b',
            
            # Pattern: First Name Last Name (capitalized words, 2-3 words)
            r'\b([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b(?=\s*[,.]|\s+(?:and|&|\)|,|\.|\s*$))',
        ]
        
        for pattern in name_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                
                # Clean and validate the name
                clean_name = re.sub(r'[,\.]$', '', match.strip())
                
                # Validate it's likely a person's name
                if (len(clean_name) > 3 and 
                    len(clean_name) < 50 and
                    ' ' in clean_name and
                    not any(skip in clean_name.lower() for skip in [
                        'linkedin', 'summit', 'forum', 'conference', 'university', 
                        'international', 'global', 'association', 'foundation'
                    ])):
                    mentions.append(clean_name)
        
        # Remove duplicates and return
        unique_mentions = list(set(mentions))
        return unique_mentions
    
    def _detect_repost(self, container) -> str:
        """Detect if post is a repost and get original author"""
        text_content = container.get_text()
        
        # Check for LinkedIn's specific repost format first
        linkedin_repost_pattern = r'([A-Z][a-zA-Z\s\.,-]+)\s+reposted\s+this'
        repost_match = re.search(linkedin_repost_pattern, text_content, re.IGNORECASE)
        
        if repost_match:
            return f"Reposted by {repost_match.group(1).strip()}"
        
        # Check for other explicit repost indicators
        other_repost_patterns = [
            r'\bshared\s+this\b',
            r'\breposted\s*•',
            r'\bshared\s*•',
            r'originally\s+posted\s+by',
        ]
        
        is_other_repost = any(re.search(pattern, text_content, re.IGNORECASE) for pattern in other_repost_patterns)
        
        if is_other_repost:
            return "Reposted (Source Unknown)"
        
        # If no repost indicators found, it's original content
        return "Original"
    
    def _extract_engagement_enhanced(self, container, engagement_text: str) -> tuple:
        """Extract engagement metrics with enhanced logic"""
        # First try to find engagement elements by CSS selectors
        likes_count = "0"
        comments_count = "0" 
        shares_count = "0"
        
        # Try finding engagement elements directly
        engagement_selectors = {
            'likes': [
                ".social-counts-reactions__count",
                "[aria-label*='reaction']", 
                "[aria-label*='like']",
                ".feed-shared-social-action-bar__reaction-count",
                "button[aria-label*='like'] span",
                ".social-activity-counts__reactions",
                "[data-control-name='like_toggle'] span"
            ],
            'comments': [
                ".social-counts-comments__count",
                "[aria-label*='comment']",
                ".feed-shared-social-action-bar__comment-count", 
                "button[aria-label*='comment'] span",
                ".social-activity-counts__comments",
                "[data-control-name='comments_toggle'] span"
            ],
            'shares': [
                ".social-counts-shares__count",
                "[aria-label*='share']",
                "[aria-label*='repost']",
                ".feed-shared-social-action-bar__share-count",
                "button[aria-label*='share'] span",
                "button[aria-label*='repost'] span"
            ]
        }
        
        # Try CSS selector approach first
        for metric, selectors in engagement_selectors.items():
            for selector in selectors:
                try:
                    element = container.select_one(selector)
                    if element:
                        text = element.get_text(strip=True)
                        if text and text.isdigit():
                            if metric == 'likes':
                                likes_count = text
                            elif metric == 'comments':
                                comments_count = text
                            elif metric == 'shares':
                                shares_count = text
                            break
                except:
                    continue
        
        # Fallback to regex patterns if CSS selectors don't work
        if likes_count == "0" or comments_count == "0" or shares_count == "0":
            # More comprehensive regex patterns
            likes_patterns = [
                r'(\d+(?:,\d+)*(?:\.\d+)?[KM]?)\s*(?:like|reaction)s?',
                r'(\d+(?:,\d+)*)\s*people\s+reacted',
                r'Liked\s+by\s+(\d+(?:,\d+)*(?:\.\d+)?[KM]?)',
            ]
            comments_patterns = [
                r'(\d+(?:,\d+)*(?:\.\d+)?[KM]?)\s*comments?',
                r'(\d+(?:,\d+)*(?:\.\d+)?[KM]?)\s*replies?',
                r'View\s+all\s+(\d+(?:,\d+)*(?:\.\d+)?[KM]?)\s+comments?'
            ]
            shares_patterns = [
                r'(\d+(?:,\d+)*(?:\.\d+)?[KM]?)\s*(?:shares?|reposts?)',
                r'(\d+(?:,\d+)*(?:\.\d+)?[KM]?)\s*people\s+shared',
            ]
            
            def extract_engagement_count(patterns, text, current_count):
                if current_count != "0":
                    return current_count
                for pattern in patterns:
                    match = re.search(pattern, text, re.IGNORECASE)
                    if match:
                        return match.group(1)
                return "0"
            
            likes_count = extract_engagement_count(likes_patterns, engagement_text, likes_count)
            comments_count = extract_engagement_count(comments_patterns, engagement_text, comments_count)
            shares_count = extract_engagement_count(shares_patterns, engagement_text, shares_count)
        
        return likes_count, comments_count, shares_count
    
    def _extract_date_enhanced(self, container) -> tuple:
        """Enhanced date extraction"""
        date_text = ""
        timestamp = ""
        
        # Try multiple approaches for date extraction
        date_selectors = [
            "time[datetime]",
            "time",
            "[datetime]", 
            ".update-components-actor__sub-description time",
            ".feed-shared-actor__sub-description time",
            ".feed-shared-actor__sub-description",
            ".social-activity-details-header time",
            ".feed-shared-update-v2__description time",
            "[class*='time']",
            ".feed-shared-actor__description"
        ]
        
        for selector in date_selectors:
            element = container.select_one(selector)
            if element:
                # Try datetime attribute first (most reliable)
                datetime_attr = element.get('datetime')
                if datetime_attr:
                    date_text = datetime_attr
                    timestamp = datetime_attr
                    break
                
                # Try title attribute
                title_attr = element.get('title')
                if title_attr and ('ago' in title_attr.lower() or '20' in title_attr):
                    date_text = title_attr
                    break
                
                # Try text content
                text_content = element.get_text(strip=True)
                if text_content and ('ago' in text_content.lower() or '20' in text_content or 'hr' in text_content or 'min' in text_content):
                    date_text = text_content
                    break
        
        # If no structured date found, try regex on entire container text
        if not date_text:
            container_text = container.get_text()
            
            # Look for relative time patterns
            relative_patterns = [
                r'(\d+)\s*(?:hrs?|hours?)\s*ago',
                r'(\d+)\s*(?:mins?|minutes?)\s*ago', 
                r'(\d+)\s*(?:days?|d)\s*ago',
                r'(\d+)\s*(?:weeks?|w)\s*ago',
                r'(\d+)\s*(?:months?|mo)\s*ago',
                r'(\d+)\s*(?:years?|yr)\s*ago'
            ]
            
            for pattern in relative_patterns:
                match = re.search(pattern, container_text, re.IGNORECASE)
                if match:
                    date_text = match.group(0)
                    break
        
        return date_text, timestamp
    
    def _extract_author_enhanced(self, container) -> str:
        """Extract author name with enhanced logic"""
        author_selectors = [
            '.feed-shared-actor__name',
            '.update-components-actor__name',
            '.feed-shared-actor__title',
            '.social-activity-actor__name',
            '[class*="actor"] [class*="name"]'
        ]
        
        for selector in author_selectors:
            author_element = container.select_one(selector)
            if author_element:
                author = author_element.get_text(strip=True)
                if author and len(author) > 2:
                    return author
        
        # Fallback: look for any name-like text in the container
        text = container.get_text()
        name_pattern = r'\b([A-Z][a-z]+\s+[A-Z][a-z]+)\b'
        match = re.search(name_pattern, text)
        if match:
            return match.group(1)
                    
        return "Unknown Author"
    
    def _convert_to_number(self, text: str) -> int:
        """Convert text like '1.2K' to number"""
        if not text:
            return 0
        
        text = str(text).replace(',', '').strip()
        
        if 'K' in text.upper():
            try:
                return int(float(text.upper().replace('K', '')) * 1000)
            except:
                return 0
        elif 'M' in text.upper():
            try:
                return int(float(text.upper().replace('M', '')) * 1000000)
            except:
                return 0
        else:
            try:
                return int(text)
            except:
                return 0
    
    def _cleanup_driver(self):
        """Safely cleanup the WebDriver"""
        try:
            if self.driver:
                self.logger.debug("Cleaning up WebDriver...")
                self.driver.quit()
                self.driver = None
                self.is_authenticated = False
                self.logger.debug("WebDriver cleanup completed")
        except Exception as e:
            self.logger.warning(f"Error during driver cleanup: {e}")
            # Force cleanup
            self.driver = None
            self.is_authenticated = False