"""
Progress tracking for downloads.

Tracks download progress, calculates speed, and provides ETA estimates.
"""

import logging
import time
from dataclasses import dataclass
from threading import Lock
from typing import Dict, Optional

logger = logging.getLogger(__name__)


@dataclass
class ThreadProgress:
    """Progress information for a single download thread."""
    thread_id: int
    bytes_downloaded: int = 0
    chunk_size: int = 0
    status: str = "pending"  # pending, active, complete, failed
    
    @property
    def progress_percent(self) -> float:
        """Calculate progress percentage."""
        if self.chunk_size == 0:
            return 100.0
        return (self.bytes_downloaded / self.chunk_size) * 100.0


class ProgressTracker:
    """
    Tracks download progress across multiple threads.
    
    Provides:
    - Real-time progress updates
    - Download speed calculation
    - ETA estimation
    - Per-thread statistics
    """
    
    def __init__(self, total_size: int, num_threads: int):
        """
        Initialize progress tracker.
        
        Args:
            total_size: Total file size in bytes
            num_threads: Number of download threads
        """
        self.total_size = total_size
        self.num_threads = num_threads
        
        self._lock = Lock()  # Consolidated lock for all progress operations
        self._threads: Dict[int, ThreadProgress] = {}
        
        self._start_time: Optional[float] = None
        self._last_update_time: Optional[float] = None
        self._last_bytes_downloaded: int = 0
        self._current_speed: float = 0.0  # bytes per second
        
        logger.info(
            f"ProgressTracker initialized: {total_size} bytes, "
            f"{num_threads} threads"
        )
    
    def start(self) -> None:
        """Start tracking progress."""
        with self._lock:
            self._start_time = time.time()
            self._last_update_time = self._start_time
            logger.debug("Progress tracking started")
    
    def register_thread(
        self, thread_id: int, chunk_size: int
    ) -> None:
        """
        Register a download thread.
        
        Args:
            thread_id: Unique thread identifier
            chunk_size: Size of chunk this thread will download
        """
        with self._lock:
            self._threads[thread_id] = ThreadProgress(
                thread_id=thread_id,
                chunk_size=chunk_size
            )
            logger.debug(
                f"Registered thread {thread_id}: chunk_size={chunk_size}"
            )
    
    def update_thread_progress(
        self, thread_id: int, bytes_downloaded: int
    ) -> None:
        """
        Update progress for a specific thread.
        
        Args:
            thread_id: Thread identifier
            bytes_downloaded: Total bytes downloaded by this thread
        """
        with self._lock:
            if thread_id not in self._threads:
                logger.warning(
                    f"Update for unregistered thread {thread_id}, ignoring"
                )
                return
            
            self._threads[thread_id].bytes_downloaded = bytes_downloaded
            self._threads[thread_id].status = "active"
            
            # Update speed calculation
            self._update_speed()
    
    def mark_thread_complete(self, thread_id: int) -> None:
        """
        Mark a thread as complete.
        
        Args:
            thread_id: Thread identifier
        """
        with self._lock:
            if thread_id in self._threads:
                self._threads[thread_id].status = "complete"
                logger.debug(f"Thread {thread_id} marked complete")
    
    def mark_thread_failed(self, thread_id: int) -> None:
        """
        Mark a thread as failed.
        
        Args:
            thread_id: Thread identifier
        """
        with self._lock:
            if thread_id in self._threads:
                self._threads[thread_id].status = "failed"
                logger.debug(f"Thread {thread_id} marked failed")
    
    def _update_speed(self) -> None:
        """
        Update current download speed.
        
        Must be called with lock held.
        """
        if self._last_update_time is None:
            return
        
        current_time = time.time()
        time_elapsed = current_time - self._last_update_time
        
        if time_elapsed < 0.5:  # Update every 0.5 seconds
            return
        
        current_bytes = self.get_total_downloaded_locked()
        bytes_delta = current_bytes - self._last_bytes_downloaded
        
        if time_elapsed > 0:
            self._current_speed = bytes_delta / time_elapsed
        
        self._last_update_time = current_time
        self._last_bytes_downloaded = current_bytes
    
    def get_total_downloaded_locked(self) -> int:
        """
        Get total bytes downloaded (must be called with lock held).
        
        Returns:
            Total bytes downloaded across all threads
        """
        return sum(t.bytes_downloaded for t in self._threads.values())
    
    def get_total_downloaded(self) -> int:
        """
        Get total bytes downloaded.
        
        Returns:
            Total bytes downloaded across all threads
        """
        with self._lock:
            return self.get_total_downloaded_locked()
    
    def get_progress_percent(self) -> float:
        """
        Get overall download progress as percentage.
        
        Returns:
            Progress percentage (0-100)
        """
        if self.total_size == 0:
            return 100.0
        
        with self._lock:
            total = self.get_total_downloaded_locked()
            return (total / self.total_size) * 100.0
    
    def get_speed_mbps(self) -> float:
        """
        Get current download speed in MB/s.
        
        Returns:
            Download speed in megabytes per second
        """
        with self._lock:
            return self._current_speed / (1024 * 1024)
    
    def get_speed_bps(self) -> float:
        """
        Get current download speed in bytes/s.
        
        Returns:
            Download speed in bytes per second
        """
        with self._lock:
            return self._current_speed
    
    def get_eta_seconds(self) -> Optional[float]:
        """
        Estimate time remaining in seconds.
        
        Returns:
            Estimated seconds remaining, or None if cannot calculate
        """
        with self._lock:
            if self._current_speed <= 0:
                return None
            
            total = self.get_total_downloaded_locked()
            remaining = self.total_size - total
            
            if remaining <= 0:
                return 0.0
            
            return remaining / self._current_speed
    
    def get_elapsed_time(self) -> float:
        """
        Get elapsed time since start.
        
        Returns:
            Elapsed time in seconds
        """
        with self._lock:
            if self._start_time is None:
                return 0.0
            return time.time() - self._start_time
    
    def get_thread_stats(self) -> Dict[int, ThreadProgress]:
        """
        Get statistics for all threads.
        
        Returns:
            Dictionary mapping thread IDs to progress info
        """
        with self._lock:
            # Return copy to avoid concurrent modification
            return {
                tid: ThreadProgress(
                    thread_id=t.thread_id,
                    bytes_downloaded=t.bytes_downloaded,
                    chunk_size=t.chunk_size,
                    status=t.status
                )
                for tid, t in self._threads.items()
            }
    
    def is_complete(self) -> bool:
        """
        Check if all threads have completed.
        
        Returns:
            True if all threads are complete
        """
        with self._lock:
            if not self._threads:
                return False
            return all(
                t.status == "complete" for t in self._threads.values()
            )
    
    def format_size(self, size_bytes: int) -> str:
        """
        Format byte size as human-readable string.
        
        Args:
            size_bytes: Size in bytes
            
        Returns:
            Formatted string (e.g., "1.5 MB")
        """
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} PB"
    
    def format_time(self, seconds: float) -> str:
        """
        Format time duration as human-readable string.
        
        Args:
            seconds: Time in seconds
            
        Returns:
            Formatted string (e.g., "1m 30s")
        """
        if seconds < 60:
            return f"{seconds:.0f}s"
        elif seconds < 3600:
            minutes = seconds // 60
            secs = seconds % 60
            return f"{minutes:.0f}m {secs:.0f}s"
        else:
            hours = seconds // 3600
            minutes = (seconds % 3600) // 60
            return f"{hours:.0f}h {minutes:.0f}m"
    
    def get_summary(self) -> Dict:
        """
        Get summary of download progress.
        
        Returns:
            Dictionary with progress summary
        """
        with self._lock:
            downloaded = self.get_total_downloaded_locked()
            percent = (downloaded / self.total_size * 100) if self.total_size > 0 else 100
            
            summary = {
                'total_size': self.total_size,
                'downloaded': downloaded,
                'progress_percent': percent,
                'speed_mbps': self._current_speed / (1024 * 1024),
                'elapsed_time': self.get_elapsed_time(),
                'eta_seconds': self.get_eta_seconds(),
                'num_threads': len(self._threads),
                'active_threads': sum(
                    1 for t in self._threads.values() if t.status == "active"
                ),
                'complete_threads': sum(
                    1 for t in self._threads.values() if t.status == "complete"
                )
            }
            
            return summary

