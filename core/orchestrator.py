"""
Download orchestration and coordination.

Main coordinator that orchestrates all download components.
"""

import logging
from pathlib import Path
from typing import Optional
from swiftload.core.chunk_manager import ChunkManager, DownloadState
from swiftload.core.file_writer import ThreadSafeFileWriter
from swiftload.core.integrity import IntegrityChecker
from swiftload.core.progress import ProgressTracker
from swiftload.core.thread_pool import DownloadThreadPool
from swiftload.utils.http_client import HTTPClient, HTTPError

logger = logging.getLogger(__name__)


class DownloadOrchestrator:
    """
    Main orchestrator for download operations.
    
    Responsibilities:
    - Validate URL and get file size (HEAD request)
    - Determine optimal thread count
    - Coordinate all components
    - Handle resume from saved state
    - Verify integrity after download
    """
    
    # Thread count optimization based on file size
    THREAD_COUNT_RULES = [
        (10 * 1024 * 1024, 2),      # <10MB: 2 threads
        (100 * 1024 * 1024, 4),     # <100MB: 4 threads
        (500 * 1024 * 1024, 8),     # <500MB: 8 threads
        (float('inf'), 16)          # >500MB: 16 threads
    ]
    
    def __init__(
        self,
        url: str,
        output_path: Path,
        num_threads: Optional[int] = None,
        temp_dir: Optional[Path] = None,
        expected_checksum: Optional[str] = None,
        checksum_algorithm: str = "sha256"
    ):
        """
        Initialize download orchestrator.
        
        Args:
            url: URL to download from
            output_path: Path to save downloaded file
            num_threads: Number of threads (auto-calculated if None)
            temp_dir: Directory for temporary files
            expected_checksum: Optional checksum for verification
            checksum_algorithm: Algorithm for checksum ('md5' or 'sha256')
        """
        self.url = url
        self.output_path = Path(output_path)
        self.num_threads = num_threads
        self.expected_checksum = expected_checksum
        self.checksum_algorithm = checksum_algorithm
        
        # Set temp directory
        if temp_dir:
            self.temp_dir = Path(temp_dir)
        else:
            self.temp_dir = self.output_path.parent / ".swiftload_temp"
        
        self.http_client = HTTPClient(timeout=30)
        
        self.file_size: Optional[int] = None
        self.chunk_manager: Optional[ChunkManager] = None
        self.progress_tracker: Optional[ProgressTracker] = None
        
        logger.info(f"DownloadOrchestrator initialized: {url} -> {output_path}")
    
    def _get_file_size(self) -> int:
        """
        Get file size using HEAD request.
        
        Returns:
            File size in bytes
            
        Raises:
            HTTPError: If request fails
            ValueError: If Content-Length not available
        """
        logger.info(f"Getting file size for {self.url}")
        
        try:
            response = self.http_client.head(self.url)
            
            content_length = response.headers.get('Content-Length')
            if not content_length:
                raise ValueError("Server did not provide Content-Length")
            
            file_size = int(content_length)
            logger.info(f"File size: {file_size} bytes ({file_size / (1024**2):.2f} MB)")
            
            # Check if server supports Range requests
            accept_ranges = response.headers.get('Accept-Ranges', 'none')
            if accept_ranges.lower() == 'none':
                logger.warning(
                    "Server does not support Range requests, "
                    "will use single thread"
                )
                self.num_threads = 1
            
            return file_size
            
        except HTTPError as e:
            logger.error(f"Failed to get file size: {e}")
            raise
    
    def _calculate_optimal_threads(self, file_size: int) -> int:
        """
        Calculate optimal thread count based on file size.
        
        Args:
            file_size: File size in bytes
            
        Returns:
            Optimal number of threads
        """
        for size_threshold, thread_count in self.THREAD_COUNT_RULES:
            if file_size < size_threshold:
                logger.info(
                    f"Optimal thread count for {file_size} bytes: {thread_count}"
                )
                return thread_count
        
        return 2  # Fallback
    
    def _progress_callback(self, worker_id: int, bytes_downloaded: int) -> None:
        """
        Callback for worker progress updates.
        
        Args:
            worker_id: Worker identifier
            bytes_downloaded: Bytes downloaded by this worker
        """
        if self.progress_tracker:
            self.progress_tracker.update_thread_progress(
                worker_id, bytes_downloaded
            )
    
    def download(self) -> bool:
        """
        Execute download.
        
        Returns:
            True if download successful, False otherwise
        """
        try:
            logger.info(f"Starting download: {self.url}")
            
            # Step 1: Get file size
            self.file_size = self._get_file_size()
            
            # Step 2: Calculate optimal threads
            if self.num_threads is None:
                self.num_threads = self._calculate_optimal_threads(self.file_size)
            
            logger.info(f"Using {self.num_threads} threads for download")
            
            # Step 3: Initialize chunk manager
            self.chunk_manager = ChunkManager(
                total_size=self.file_size,
                num_chunks=self.num_threads,
                temp_dir=self.temp_dir
            )
            
            # Step 4: Initialize progress tracker
            self.progress_tracker = ProgressTracker(
                total_size=self.file_size,
                num_threads=self.num_threads
            )
            self.progress_tracker.start()
            
            # Register threads in progress tracker
            for chunk in self.chunk_manager.chunks:
                self.progress_tracker.register_thread(chunk.id, chunk.size)
            
            # Step 5: Create thread pool and download
            thread_pool = DownloadThreadPool(
                url=self.url,
                chunk_manager=self.chunk_manager,
                num_workers=self.num_threads,
                progress_callback=self._progress_callback,
                max_retries=3
            )
            
            success = thread_pool.download_all_chunks()
            
            if not success:
                logger.error("Download failed: some chunks could not be downloaded")
                return False
            
            # Step 6: Merge chunks
            logger.info("Merging chunks into final file")
            self.chunk_manager.merge_chunks(self.output_path)
            
            # Step 7: Verify integrity
            if not self._verify_download():
                logger.error("Download verification failed")
                return False
            
            # Step 8: Cleanup
            logger.info("Cleaning up temporary files")
            self.chunk_manager.cleanup_temp_files()
            
            logger.info(f"Download completed successfully: {self.output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Download failed with exception: {e}", exc_info=True)
            return False
    
    def _verify_download(self) -> bool:
        """
        Verify downloaded file integrity.
        
        Returns:
            True if verification passes, False otherwise
        """
        logger.info("Verifying download integrity")
        
        if not self.output_path.exists():
            logger.error(f"Output file does not exist: {self.output_path}")
            return False
        
        # Verify file size
        if self.file_size is not None:
            if not IntegrityChecker.verify_file_size(
                self.output_path, self.file_size
            ):
                return False
        
        # Verify checksum if provided
        if self.expected_checksum:
            if not IntegrityChecker.verify_checksum(
                self.output_path,
                self.expected_checksum,
                self.checksum_algorithm
            ):
                return False
        
        logger.info("Download verification successful")
        return True
    
    def save_state(self, state_file: Path) -> None:
        """
        Save download state for resume support.
        
        Args:
            state_file: Path to save state file
        """
        if self.chunk_manager is None:
            raise ValueError("Chunk manager not initialized")
        
        state = self.chunk_manager.create_state(self.url, self.output_path)
        state.save(state_file)
        logger.info(f"Saved download state to {state_file}")
    
    @classmethod
    def resume_from_state(cls, state_file: Path) -> 'DownloadOrchestrator':
        """
        Resume download from saved state.
        
        Args:
            state_file: Path to state file
            
        Returns:
            DownloadOrchestrator configured to resume
        """
        logger.info(f"Resuming download from state: {state_file}")
        
        state = DownloadState.load(state_file)
        
        orchestrator = cls(
            url=state.url,
            output_path=state.output_path,
            num_threads=state.num_chunks
        )
        
        # Restore chunk manager from state
        orchestrator.chunk_manager = ChunkManager.from_state(
            state, orchestrator.temp_dir
        )
        orchestrator.file_size = state.total_size
        
        # Reset failed chunks to pending for retry
        orchestrator.chunk_manager.reset_failed_chunks()
        
        logger.info(f"Resumed download: {state.url}")
        return orchestrator

