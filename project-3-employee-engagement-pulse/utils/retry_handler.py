"""
Retry handler for API calls with exponential backoff
"""
import time
import logging
from functools import wraps
from typing import Callable, Any, Optional, Tuple
import random
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

logger = logging.getLogger(__name__)


class APIRetryHandler:
    """Handles retries for API calls with exponential backoff"""
    
    def __init__(self, max_retries: int = 3, base_delay: float = 1.0, max_delay: float = 60.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
    
    def with_retry(self, func: Callable) -> Callable:
        """Decorator to add retry logic to a function"""
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(self.max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    
                    # Check if this is a retryable error
                    if not self._is_retryable(e):
                        logger.error(f"Non-retryable error: {str(e)}")
                        raise
                    
                    # Calculate delay with exponential backoff and jitter
                    delay = min(
                        self.base_delay * (2 ** attempt) + random.uniform(0, 1),
                        self.max_delay
                    )
                    
                    logger.warning(f"API call failed (attempt {attempt + 1}/{self.max_retries}): {str(e)}")
                    logger.info(f"Retrying in {delay:.1f} seconds...")
                    
                    # Update UI if callback provided
                    if 'retry_callback' in kwargs:
                        callback = kwargs['retry_callback']
                        callback(attempt + 1, self.max_retries, delay)
                    
                    time.sleep(delay)
            
            # All retries exhausted
            logger.error(f"All {self.max_retries} retry attempts failed")
            raise last_exception
        
        return wrapper
    
    def _is_retryable(self, exception: Exception) -> bool:
        """Determine if an exception is retryable"""
        # Network errors
        if isinstance(exception, (ConnectionError, TimeoutError)):
            return True
        
        # API rate limits
        error_message = str(exception).lower()
        if any(term in error_message for term in ['rate limit', 'too many requests', '429']):
            return True
        
        # Temporary server errors
        if any(term in error_message for term in ['500', '502', '503', '504', 'server error']):
            return True
        
        # OpenAI specific errors
        if 'openai' in error_message and any(term in error_message for term in ['timeout', 'connection']):
            return True
        
        # Anthropic specific errors
        if 'anthropic' in error_message and any(term in error_message for term in ['overloaded', 'timeout']):
            return True
        
        # Slack API errors
        if 'slack' in error_message and any(term in error_message for term in ['ratelimited', 'timeout']):
            return True
        
        return False


# Tenacity-based retry decorator for more complex scenarios
def create_retry_decorator(
    max_attempts: int = 3,
    min_wait: float = 1.0,
    max_wait: float = 60.0,
    retry_on: Optional[Tuple[type, ...]] = None
):
    """Create a customized retry decorator using tenacity"""
    
    if retry_on is None:
        retry_on = (ConnectionError, TimeoutError, Exception)
    
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=min_wait, max=max_wait),
        retry=retry_if_exception_type(retry_on),
        before_sleep=lambda retry_state: logger.info(
            f"Retrying {retry_state.fn.__name__} "
            f"(attempt {retry_state.attempt_number})"
        )
    )


class CircuitBreaker:
    """Circuit breaker pattern for API calls"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: float = 60.0):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = 'closed'  # closed, open, half-open
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        
        # Check if circuit should be reset
        if self.state == 'open':
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = 'half-open'
                logger.info("Circuit breaker entering half-open state")
            else:
                raise Exception("Circuit breaker is open - service unavailable")
        
        try:
            result = func(*args, **kwargs)
            
            # Success - reset failure count
            if self.state == 'half-open':
                self.state = 'closed'
                logger.info("Circuit breaker closed - service recovered")
            self.failure_count = 0
            
            return result
            
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.failure_threshold:
                self.state = 'open'
                logger.error(f"Circuit breaker opened after {self.failure_count} failures")
            
            raise


# Global instances for reuse
default_retry_handler = APIRetryHandler()
slack_circuit_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=60)
llm_circuit_breaker = CircuitBreaker(failure_threshold=3, recovery_timeout=30)