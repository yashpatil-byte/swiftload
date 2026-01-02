"""
Thread pool management for parallel downloads.

Creates and manages worker threads for concurrent chunk downloads.
"""

import logging
from concurrent.futures import ThreadPoolExecutor, Future
from typing import List, Callable, Optional
from swiftload.core.chunk_manager import ChunkManager
from swiftload.core.worker import DownloadWorker
from swiftload.utils.http_client import HTTPClient
from swiftload.utils.retry import RetryHandler

logger = logging.getLogger(__name__)


class DownloadThreadPool:
    """
    Manages a pool of download worker threads.
    
    Responsibilities:
    - Create and manage N worker threads
    - Distribute chunks to workers
    - Handle thread failures and retries
    - Coordinate graceful shutdown
    """
    
    def __init__(
        self,
        url: str,
        chunk_manager: ChunkManager,
        num_workers: int,
        progress_callback: Optional[Callable[[int, int], None]] = None,
        max_retries: int = 3
    ):
        """
        Initialize thread pool.
        
        Args:
            url: URL to download from
            chunk_manager: Chunk manager
            num_workers: Number of worker threads
            progress_callback: Optional progress callback (worker_id, bytes)
            max_retries: Maximum retry attempts per chunk
        """
        self.url = url
        self.chunk_manager = chunk_manager
        self.num_workers = num_workers
        self.progress_callback = progress_callback
        self.max_retries = max_retries
        
        self.executor: Optional[ThreadPoolExecutor] = None
        self.workers: List[DownloadWorker] = []
        self.futures: List[Future] = []
        
        logger.info(
            f"DownloadThreadPool initialized: {num_workers} workers, "
            f"max_retries={max_retries}"
        )
    
    def _create_worker(self, worker_id: int) -> DownloadWorker:
        """
        Create a download worker.
        
        Args:
            worker_id: Worker identifier
            
        Returns:
            Configured DownloadWorker
        """
        # Each worker gets its own HTTP client (thread-local)
        http_client = HTTPClient(timeout=30)
        retry_handler = RetryHandler(max_retries=self.max_retries)
        
        return DownloadWorker(
            worker_id=worker_id,
            url=self.url,
            http_client=http_client,
            retry_handler=retry_handler,
            progress_callback=self.progress_callback
        )
    
    def download_all_chunks(self) -> bool:
        """
        Download all chunks using thread pool.
        
        Returns:
            True if all chunks downloaded successfully, False otherwise
        """
        logger.info(
            f"Starting parallel download with {self.num_workers} workers"
        )
        
        # Create thread pool
        self.executor = ThreadPoolExecutor(max_workers=self.num_workers)
        
        try:
            # Create workers
            self.workers = [
                self._create_worker(i) for i in range(self.num_workers)
            ]
            
            # Submit all chunks to workers
            chunk_futures = []
            
            while True:
                chunk = self.chunk_manager.get_next_chunk()
                if chunk is None:
                    break
                
                # Assign to next available worker (round-robin)
                worker = self.workers[chunk.id % self.num_workers]
                
                future = self.executor.submit(worker.download_chunk, chunk)
                chunk_futures.append((chunk, future))
                
                logger.debug(
                    f"Submitted chunk {chunk.id} to worker {worker.worker_id}"
                )
            
            # Wait for all chunks to complete
            all_successful = True
            
            for chunk, future in chunk_futures:
                try:
                    success = future.result()
                    
                    if success:
                        self.chunk_manager.mark_chunk_complete(chunk.id)
                    else:
                        self.chunk_manager.mark_chunk_failed(chunk.id)
                        all_successful = False
                        
                except Exception as e:
                    logger.error(
                        f"Exception downloading chunk {chunk.id}: {e}"
                    )
                    self.chunk_manager.mark_chunk_failed(chunk.id)
                    all_successful = False
            
            if all_successful:
                logger.info("All chunks downloaded successfully")
            else:
                logger.warning("Some chunks failed to download")
            
            return all_successful
            
        finally:
            self.shutdown()
    
    def shutdown(self) -> None:
        """Shutdown thread pool and release resources."""
        if self.executor:
            logger.debug("Shutting down thread pool")
            self.executor.shutdown(wait=True)
            self.executor = None
            logger.info("Thread pool shutdown complete")

