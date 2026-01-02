"""
Retry logic with exponential backoff.

Provides resilient retry handling for network operations.
"""

import logging
import time
from typing import Callable, TypeVar, Optional

logger = logging.getLogger(__name__)

T = TypeVar('T')


def exponential_backoff(attempt: int, base_delay: float = 1.0, max_delay: float = 60.0) -> float:
    """
    Calculate exponential backoff delay.
    
    Args:
        attempt: Retry attempt number (0-indexed)
        base_delay: Base delay in seconds
        max_delay: Maximum delay in seconds
        
    Returns:
        Delay in seconds
    """
    delay = base_delay * (2 ** attempt)
    return min(delay, max_delay)


class RetryHandler:
    """
    Handles retry logic with exponential backoff.
    
    Provides resilient execution of operations that may fail transiently.
    """
    
    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0
    ):
        """
        Initialize retry handler.
        
        Args:
            max_retries: Maximum number of retry attempts
            base_delay: Base delay for exponential backoff (seconds)
            max_delay: Maximum delay between retries (seconds)
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        
        logger.debug(
            f"RetryHandler initialized: max_retries={max_retries}, "
            f"base_delay={base_delay}s, max_delay={max_delay}s"
        )
    
    def execute(
        self,
        operation: Callable[[], T],
        operation_name: Optional[str] = None
    ) -> T:
        """
        Execute operation with retry logic.
        
        Args:
            operation: Callable to execute
            operation_name: Optional name for logging
            
        Returns:
            Result of operation
            
        Raises:
            Exception: If all retries exhausted
        """
        name = operation_name or operation.__name__
        
        for attempt in range(self.max_retries + 1):
            try:
                if attempt > 0:
                    logger.info(
                        f"{name}: Retry attempt {attempt}/{self.max_retries}"
                    )
                
                result = operation()
                
                if attempt > 0:
                    logger.info(f"{name}: Retry successful on attempt {attempt}")
                
                return result
                
            except Exception as e:
                if attempt < self.max_retries:
                    delay = exponential_backoff(
                        attempt, self.base_delay, self.max_delay
                    )
                    
                    logger.warning(
                        f"{name}: Failed (attempt {attempt + 1}/{self.max_retries + 1}): {e}. "
                        f"Retrying in {delay:.1f}s..."
                    )
                    
                    time.sleep(delay)
                else:
                    logger.error(
                        f"{name}: Failed after {self.max_retries + 1} attempts: {e}"
                    )
                    raise
        
        # Should never reach here
        raise RuntimeError("Retry logic error")

