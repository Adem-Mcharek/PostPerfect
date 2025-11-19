"""
Azure AI Client for LinkedIn Post Generator
Handles authentication, API communication, rate limiting, and response processing
"""
import time
import logging
from typing import Dict, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import asyncio
import aiohttp
from openai import AzureOpenAI
from azure.identity import DefaultAzureCredential
from config import Config
from utils.error_handler import error_handler, ErrorCategory
from services.monitoring_service import azure_api_monitor, monitor_performance


@dataclass
class AzureResponse:
    """Data class for Azure API responses"""
    content: str
    usage: Dict[str, int]
    model: str
    created: datetime
    success: bool
    error_message: Optional[str] = None


class RateLimiter:
    """Rate limiter for Azure API calls"""
    
    def __init__(self, max_requests: int = 60, time_window: int = 60):
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = []
        self.lock = asyncio.Lock()
    
    async def acquire(self) -> None:
        """Acquire rate limit permission"""
        async with self.lock:
            now = datetime.now()
            # Remove old requests outside the time window
            self.requests = [req_time for req_time in self.requests 
                           if now - req_time < timedelta(seconds=self.time_window)]
            
            if len(self.requests) >= self.max_requests:
                # Calculate wait time
                oldest_request = min(self.requests)
                wait_time = self.time_window - (now - oldest_request).total_seconds()
                if wait_time > 0:
                    logging.info(f"Rate limit reached, waiting {wait_time:.2f} seconds")
                    await asyncio.sleep(wait_time)
            
            self.requests.append(now)


class AzureAIClient:
    """Azure AI client with authentication, rate limiting, and error handling"""
    
    def __init__(self, config: Optional[Config] = None):
        """Initialize Azure AI client"""
        self.config = config or Config()
        self.client: Optional[AzureOpenAI] = None
        self.rate_limiter = RateLimiter()
        self.logger = logging.getLogger(__name__)
        self._authenticated = False
        self._last_auth_check = None
        
        # Timeout settings
        self.request_timeout = 30
        self.max_retries = 3
        self.retry_delay = 1
        
    def authenticate(self) -> bool:
        """Authenticate with Azure OpenAI service"""
        try:
            # Check if we need to re-authenticate (every hour)
            if (self._authenticated and self._last_auth_check and 
                datetime.now() - self._last_auth_check < timedelta(hours=1)):
                return True
            
            # Validate configuration
            if not all([self.config.AZURE_ENDPOINT, self.config.AZURE_API_KEY, 
                       self.config.AZURE_MODEL_NAME]):
                missing = []
                if not self.config.AZURE_ENDPOINT:
                    missing.append('AZURE_ENDPOINT')
                if not self.config.AZURE_API_KEY:
                    missing.append('AZURE_API_KEY')
                if not self.config.AZURE_MODEL_NAME:
                    missing.append('AZURE_MODEL_NAME')
                
                error_msg = f"Missing Azure configuration: {', '.join(missing)}. See AZURE_SETUP_GUIDE.md for setup instructions."
                self.logger.warning(f"⚠️  Azure not configured. {error_msg}")
                self.logger.info("✅ Post generation will use fallback templates (works without Azure).")
                return False
            
            # Initialize Azure OpenAI client with error handling
            try:
                self.logger.info(f"🔗 Connecting to Azure OpenAI: {self.config.AZURE_ENDPOINT}")
                
                # Use httpx client to avoid 'proxies' parameter issue in OpenAI 1.12.0
                import httpx
                http_client = httpx.Client()
                
                self.client = AzureOpenAI(
                    api_version=getattr(self.config, 'AZURE_API_VERSION', '2024-02-01'),
                    azure_endpoint=self.config.AZURE_ENDPOINT,
                    api_key=self.config.AZURE_API_KEY,
                    timeout=self.request_timeout,
                    http_client=http_client
                )
                self.logger.info("✅ Azure OpenAI client initialized successfully")
            except Exception as client_error:
                self.logger.warning(f"⚠️ Failed to initialize Azure with httpx client: {client_error}")
                
                # Try without http_client as fallback
                try:
                    self.logger.info("Trying alternative initialization method...")
                    self.client = AzureOpenAI(
                        api_version=getattr(self.config, 'AZURE_API_VERSION', '2024-02-01'),
                        azure_endpoint=self.config.AZURE_ENDPOINT,
                        api_key=self.config.AZURE_API_KEY,
                        timeout=self.request_timeout
                    )
                    self.logger.info("✅ Azure OpenAI client initialized (alternative method)")
                except Exception as fallback_error:
                    error_response = error_handler.handle_error(
                        fallback_error,
                        ErrorCategory.AUTHENTICATION,
                        context={'operation': 'initialize_azure_client'}
                    )
                    self.logger.error(f"❌ Failed to initialize Azure client: {error_response}")
                    self.logger.warning("Falling back to template-based post generation")
                    return False
            
            # Test authentication with a minimal request
            try:
                test_response = self.client.chat.completions.create(
                    model=self.config.AZURE_MODEL_NAME,
                    messages=[{"role": "user", "content": "Test"}],
                    max_tokens=1,
                    timeout=10  # Short timeout for auth test
                )
                
                if test_response and self.validate_response(test_response):
                    self._authenticated = True
                    self._last_auth_check = datetime.now()
                    self.logger.info("Azure OpenAI authentication successful")
                    return True
                else:
                    raise ValueError("Invalid test response")
                    
            except Exception as auth_test_error:
                error_response = error_handler.handle_ai_model_error(
                    auth_test_error,
                    context={'operation': 'authentication_test'}
                )
                self.logger.error(f"Azure authentication test failed: {error_response}")
                self._authenticated = False
                return False
            
        except Exception as e:
            error_response = error_handler.handle_ai_model_error(
                e,
                context={'operation': 'authenticate'}
            )
            self.logger.error(f"Azure authentication failed: {error_response}")
            self._authenticated = False
            return False
    
    async def generate_content(self, prompt: str, context: str = "", 
                             max_tokens: int = 500, temperature: float = 0.7) -> AzureResponse:
        """Generate content using Azure OpenAI with rate limiting and error handling"""
        
        start_time = time.time()
        
        # Validate inputs
        if not prompt or not prompt.strip():
            error_response = error_handler.handle_validation_error(
                ValueError("Prompt cannot be empty"),
                context={'operation': 'generate_content'}
            )
            return AzureResponse(
                content="",
                usage={},
                model="",
                created=datetime.now(),
                success=False,
                error_message=error_response['message']
            )
        
        # Ensure authentication
        if not self._authenticated and not self.authenticate():
            return AzureResponse(
                content="",
                usage={},
                model="",
                created=datetime.now(),
                success=False,
                error_message="Authentication failed"
            )
        
        # Apply rate limiting with error handling
        try:
            await self.rate_limiter.acquire()
        except Exception as rate_limit_error:
            error_response = error_handler.handle_ai_model_error(
                rate_limit_error,
                context={'operation': 'rate_limiting'}
            )
            self.logger.error(f"Rate limiting error: {error_response}")
            return AzureResponse(
                content="",
                usage={},
                model="",
                created=datetime.now(),
                success=False,
                error_message="Rate limiting failed"
            )
        
        # Format the prompt with context
        try:
            formatted_prompt = self._format_prompt(prompt, context)
        except Exception as format_error:
            error_response = error_handler.handle_general_error(
                format_error,
                context={'operation': 'format_prompt'}
            )
            self.logger.error(f"Prompt formatting error: {error_response}")
            formatted_prompt = prompt  # Fallback to original prompt
        
        # Retry logic with comprehensive error handling
        last_error = None
        for attempt in range(self.max_retries):
            try:
                # Validate client is still available
                if not self.client:
                    if not self.authenticate():
                        raise ConnectionError("Failed to re-authenticate with Azure")
                
                response = self.client.chat.completions.create(
                    model=self.config.AZURE_MODEL_NAME,
                    messages=[
                        {"role": "system", "content": "You are a professional LinkedIn content creator."},
                        {"role": "user", "content": formatted_prompt}
                    ],
                    max_tokens=max_tokens,
                    temperature=temperature,
                    timeout=self.request_timeout
                )
                
                if self.validate_response(response):
                    # Record successful API call
                    duration = time.time() - start_time
                    azure_api_monitor.record_api_call(
                        endpoint=self.config.AZURE_ENDPOINT,
                        duration=duration,
                        success=True,
                        status_code=200
                    )
                    
                    return AzureResponse(
                        content=response.choices[0].message.content,
                        usage=response.usage.model_dump() if response.usage else {},
                        model=response.model,
                        created=datetime.now(),
                        success=True
                    )
                else:
                    raise ValueError("Invalid response format from Azure API")
                    
            except Exception as e:
                last_error = e
                
                # Categorize the error for appropriate handling
                if "rate limit" in str(e).lower() or "429" in str(e):
                    error_response = error_handler.handle_error(
                        e, ErrorCategory.AI_MODEL,
                        context={'operation': 'azure_api_call', 'attempt': attempt + 1, 'error_type': 'rate_limit'}
                    )
                    wait_time = min(60, self.retry_delay * (2 ** attempt))  # Cap at 60 seconds
                    self.logger.warning(f"Rate limit hit, waiting {wait_time}s: {error_response}")
                    await asyncio.sleep(wait_time)
                    
                elif "timeout" in str(e).lower() or "TimeoutError" in str(type(e).__name__):
                    error_response = error_handler.handle_error(
                        e, ErrorCategory.NETWORK,
                        context={'operation': 'azure_api_call', 'attempt': attempt + 1, 'error_type': 'timeout'}
                    )
                    self.logger.warning(f"Timeout error: {error_response}")
                    
                elif "authentication" in str(e).lower() or "401" in str(e):
                    error_response = error_handler.handle_error(
                        e, ErrorCategory.AUTHENTICATION,
                        context={'operation': 'azure_api_call', 'attempt': attempt + 1, 'error_type': 'auth'}
                    )
                    self.logger.warning(f"Authentication error: {error_response}")
                    # Try to re-authenticate
                    self._authenticated = False
                    if not self.authenticate():
                        break  # Don't retry if re-auth fails
                        
                else:
                    error_response = error_handler.handle_ai_model_error(
                        e,
                        context={'operation': 'azure_api_call', 'attempt': attempt + 1}
                    )
                    self.logger.warning(f"Attempt {attempt + 1} failed: {error_response}")
                
                # Don't retry on the last attempt
                if attempt < self.max_retries - 1:
                    wait_time = self.retry_delay * (2 ** attempt)
                    await asyncio.sleep(wait_time)
        
        # All retries failed - record the failure
        duration = time.time() - start_time
        status_code = 500
        if "429" in str(last_error):
            status_code = 429
        elif "401" in str(last_error):
            status_code = 401
        
        azure_api_monitor.record_api_call(
            endpoint=self.config.AZURE_ENDPOINT,
            duration=duration,
            success=False,
            status_code=status_code,
            error_message=str(last_error)
        )
        
        final_error_response = error_handler.handle_ai_model_error(
            last_error or Exception("Max retries exceeded"),
            context={'operation': 'azure_api_call', 'max_retries': self.max_retries}
        )
        
        return AzureResponse(
            content="",
            usage={},
            model="",
            created=datetime.now(),
            success=False,
            error_message=final_error_response['message']
        )
    
    def generate_content_sync(self, prompt: str, context: str = "", 
                            max_tokens: int = 500, temperature: float = 0.7) -> AzureResponse:
        """Synchronous wrapper for generate_content"""
        return asyncio.run(self.generate_content(prompt, context, max_tokens, temperature))
    
    def _format_prompt(self, prompt: str, context: str) -> str:
        """Format prompt with RAG context"""
        if not context.strip():
            return prompt
        
        formatted = f"""Context from uploaded files and scraped content:
{context}

Based on the above context, please respond to the following request:
{prompt}

Please ensure your response:
- Incorporates relevant information from the context
- Maintains a professional LinkedIn tone
- Is engaging and actionable
- Uses appropriate hashtags when relevant
"""
        return formatted
    
    def validate_response(self, response: Any) -> bool:
        """Validate Azure API response"""
        try:
            if not response or not hasattr(response, 'choices'):
                return False
            
            if not response.choices or len(response.choices) == 0:
                return False
            
            choice = response.choices[0]
            if not hasattr(choice, 'message') or not choice.message:
                return False
            
            if not hasattr(choice.message, 'content') or not choice.message.content:
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Response validation error: {str(e)}")
            return False
    
    async def handle_rate_limits(self) -> None:
        """Handle rate limiting proactively"""
        await self.rate_limiter.acquire()
    
    def format_linkedin_post(self, raw_content: str) -> str:
        """Format raw AI output into a proper LinkedIn post"""
        if not raw_content:
            return ""
        
        # Clean up the content
        lines = [line.strip() for line in raw_content.split('\n') if line.strip()]
        
        # Ensure proper formatting
        formatted_lines = []
        for line in lines:
            # Add proper spacing for paragraphs
            if line and not line.startswith('#') and not line.startswith('-'):
                formatted_lines.append(line)
            elif line.startswith('#'):
                # Handle hashtags
                formatted_lines.append(f"\n{line}")
            else:
                formatted_lines.append(line)
        
        return '\n\n'.join(formatted_lines).strip()
    
    def get_client_status(self) -> Dict[str, Any]:
        """Get current client status for monitoring"""
        return {
            'authenticated': self._authenticated,
            'last_auth_check': self._last_auth_check.isoformat() if self._last_auth_check else None,
            'endpoint': self.config.AZURE_ENDPOINT,
            'model': self.config.AZURE_MODEL_NAME,
            'rate_limiter_requests': len(self.rate_limiter.requests)
        }
    
    def health_check(self) -> bool:
        """Check if Azure client is healthy and operational"""
        try:
            # Check if configuration is present
            if not all([self.config.AZURE_ENDPOINT, self.config.AZURE_API_KEY, 
                       self.config.AZURE_MODEL_NAME]):
                return False
            
            # Check authentication status
            if not self._authenticated:
                # Try to authenticate
                if not self.authenticate():
                    return False
            
            # Check if authentication is still valid (not expired)
            if self._last_auth_check:
                time_since_auth = datetime.now() - self._last_auth_check
                if time_since_auth > timedelta(hours=2):  # Consider stale after 2 hours
                    if not self.authenticate():
                        return False
            
            return True
            
        except Exception as e:
            error_response = error_handler.handle_ai_model_error(
                e,
                context={'operation': 'health_check'}
            )
            self.logger.error(f"Azure client health check failed: {error_response}")
            return False


class AzureClientError(Exception):
    """Custom exception for Azure client errors"""
    pass


class AuthenticationError(AzureClientError):
    """Authentication-specific error"""
    pass


class RateLimitError(AzureClientError):
    """Rate limit-specific error"""
    pass


class TimeoutError(AzureClientError):
    """Timeout-specific error"""
    pass