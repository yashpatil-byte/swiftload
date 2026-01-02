"""Tests for ProgressTracker."""

import time
from swiftload.core.progress import ProgressTracker


def test_progress_initialization():
    """Test progress tracker initialization."""
    tracker = ProgressTracker(total_size=1000, num_threads=4)
    
    assert tracker.total_size == 1000
    assert tracker.num_threads == 4
    assert tracker.get_total_downloaded() == 0


def test_register_thread():
    """Test registering threads."""
    tracker = ProgressTracker(total_size=1000, num_threads=2)
    tracker.start()
    
    tracker.register_thread(0, 500)
    tracker.register_thread(1, 500)
    
    stats = tracker.get_thread_stats()
    assert len(stats) == 2
    assert stats[0].chunk_size == 500


def test_update_thread_progress():
    """Test updating thread progress."""
    tracker = ProgressTracker(total_size=1000, num_threads=2)
    tracker.start()
    
    tracker.register_thread(0, 500)
    tracker.register_thread(1, 500)
    
    tracker.update_thread_progress(0, 250)
    tracker.update_thread_progress(1, 300)
    
    assert tracker.get_total_downloaded() == 550


def test_progress_percent():
    """Test progress percentage calculation."""
    tracker = ProgressTracker(total_size=1000, num_threads=2)
    tracker.start()
    
    tracker.register_thread(0, 500)
    tracker.register_thread(1, 500)
    
    tracker.update_thread_progress(0, 500)
    tracker.update_thread_progress(1, 250)
    
    assert tracker.get_progress_percent() == 75.0


def test_speed_calculation():
    """Test speed calculation."""
    tracker = ProgressTracker(total_size=10000, num_threads=1)
    tracker.start()
    
    tracker.register_thread(0, 10000)
    
    # Simulate progress over time
    tracker.update_thread_progress(0, 1000)
    time.sleep(0.6)  # Wait for speed update threshold
    tracker.update_thread_progress(0, 3000)
    
    speed = tracker.get_speed_bps()
    assert speed >= 0  # Speed should be non-negative


def test_eta_calculation():
    """Test ETA calculation."""
    tracker = ProgressTracker(total_size=10000, num_threads=1)
    tracker.start()
    
    tracker.register_thread(0, 10000)
    
    tracker.update_thread_progress(0, 1000)
    time.sleep(0.6)
    tracker.update_thread_progress(0, 3000)
    
    eta = tracker.get_eta_seconds()
    # ETA should be None or positive
    assert eta is None or eta >= 0


def test_mark_thread_complete():
    """Test marking thread as complete."""
    tracker = ProgressTracker(total_size=1000, num_threads=2)
    tracker.start()
    
    tracker.register_thread(0, 500)
    tracker.register_thread(1, 500)
    
    tracker.mark_thread_complete(0)
    
    stats = tracker.get_thread_stats()
    assert stats[0].status == "complete"


def test_is_complete():
    """Test checking if all threads complete."""
    tracker = ProgressTracker(total_size=1000, num_threads=2)
    tracker.start()
    
    tracker.register_thread(0, 500)
    tracker.register_thread(1, 500)
    
    assert not tracker.is_complete()
    
    tracker.mark_thread_complete(0)
    assert not tracker.is_complete()
    
    tracker.mark_thread_complete(1)
    assert tracker.is_complete()


def test_format_size():
    """Test size formatting."""
    tracker = ProgressTracker(total_size=1000, num_threads=1)
    
    assert tracker.format_size(500) == "500.0 B"
    assert tracker.format_size(1024) == "1.0 KB"
    assert tracker.format_size(1024 * 1024) == "1.0 MB"
    assert tracker.format_size(1024 * 1024 * 1024) == "1.0 GB"


def test_format_time():
    """Test time formatting."""
    tracker = ProgressTracker(total_size=1000, num_threads=1)
    
    assert "s" in tracker.format_time(30)
    assert "m" in tracker.format_time(90)
    assert "h" in tracker.format_time(3700)


def test_get_summary():
    """Test getting progress summary."""
    tracker = ProgressTracker(total_size=1000, num_threads=2)
    tracker.start()
    
    tracker.register_thread(0, 500)
    tracker.register_thread(1, 500)
    
    tracker.update_thread_progress(0, 500)
    tracker.mark_thread_complete(0)
    
    summary = tracker.get_summary()
    
    assert summary['total_size'] == 1000
    assert summary['downloaded'] == 500
    assert summary['num_threads'] == 2
    assert summary['complete_threads'] == 1
    assert summary['active_threads'] >= 0

