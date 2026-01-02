"""Tests for retry logic."""

import time
import pytest
from swiftload.utils.retry import RetryHandler, exponential_backoff


def test_exponential_backoff():
    """Test exponential backoff calculation."""
    assert exponential_backoff(0, base_delay=1.0) == 1.0
    assert exponential_backoff(1, base_delay=1.0) == 2.0
    assert exponential_backoff(2, base_delay=1.0) == 4.0
    assert exponential_backoff(3, base_delay=1.0) == 8.0


def test_exponential_backoff_max_delay():
    """Test exponential backoff respects max delay."""
    delay = exponential_backoff(10, base_delay=1.0, max_delay=10.0)
    assert delay == 10.0


def test_retry_success_first_attempt():
    """Test successful operation on first attempt."""
    handler = RetryHandler(max_retries=3)
    
    call_count = [0]
    
    def operation():
        call_count[0] += 1
        return "success"
    
    result = handler.execute(operation)
    
    assert result == "success"
    assert call_count[0] == 1


def test_retry_success_after_failures():
    """Test successful operation after retries."""
    handler = RetryHandler(max_retries=3, base_delay=0.1)
    
    call_count = [0]
    
    def operation():
        call_count[0] += 1
        if call_count[0] < 3:
            raise ValueError("Temporary failure")
        return "success"
    
    result = handler.execute(operation)
    
    assert result == "success"
    assert call_count[0] == 3


def test_retry_exhausted():
    """Test operation failing after all retries exhausted."""
    handler = RetryHandler(max_retries=2, base_delay=0.1)
    
    call_count = [0]
    
    def operation():
        call_count[0] += 1
        raise ValueError("Permanent failure")
    
    with pytest.raises(ValueError, match="Permanent failure"):
        handler.execute(operation)
    
    # Called 1 initial + 2 retries = 3 times
    assert call_count[0] == 3


def test_retry_with_different_exceptions():
    """Test retry with different exception types."""
    handler = RetryHandler(max_retries=2, base_delay=0.1)
    
    call_count = [0]
    
    def operation():
        call_count[0] += 1
        if call_count[0] == 1:
            raise ConnectionError("Network error")
        elif call_count[0] == 2:
            raise TimeoutError("Timeout")
        return "success"
    
    result = handler.execute(operation)
    
    assert result == "success"
    assert call_count[0] == 3


def test_retry_timing():
    """Test retry respects delay timing."""
    handler = RetryHandler(max_retries=2, base_delay=0.2)
    
    call_count = [0]
    times = []
    
    def operation():
        times.append(time.time())
        call_count[0] += 1
        if call_count[0] < 3:
            raise ValueError("Retry me")
        return "success"
    
    start = time.time()
    handler.execute(operation)
    elapsed = time.time() - start
    
    # Should have delays: 0.2s + 0.4s = 0.6s minimum
    assert elapsed >= 0.6

