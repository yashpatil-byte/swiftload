"""
Download worker for parallel chunk downloads.

Individual worker thread that downloads assigned chunks using HTTP Range requests.
"""

import logging
from pathlib import Path
from typing import Optional, Callable
from swiftload.core.chunk_manager import ChunkInfo
from swiftload.utils.http_client import HTTPClient
from swiftload.utils.retry import RetryHandler

logger = logging.getLogger(__name__)


class DownloadWorker:
    """
    Worker thread for downloading file chunks.
    
    Responsibilities:
    - Download assigned chunk using HTTP Range request
    - Stream response to temporary file
    - Report progress to tracker
    - Retry on failures with exponential backoff
    """
    
    def __init__(
        self,
        worker_id: int,
        url: str,
        http_client: HTTPClient,
        retry_handler: RetryHandler,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ):
        """
        Initialize download worker.
        
        Args:
            worker_id: Unique worker identifier
            url: URL to download from
            http_client: HTTP client for making requests
            retry_handler: Retry handler for failures
            progress_callback: Callback for progress updates (worker_id, bytes_downloaded)
        """
        self.worker_id = worker_id
        self.url = url
        self.http_client = http_client
        self.retry_handler = retry_handler
        self.progress_callback = progress_callback
        
        logger.debug(f"DownloadWorker {worker_id} initialized")
    
    def download_chunk(self, chunk: ChunkInfo) -> bool:
        """
        Download a chunk with retry logic.
        
        Args:
            chunk: Chunk information
            
        Returns:
            True if download successful, False otherwise
        """
        logger.info(
            f"Worker {self.worker_id}: Downloading chunk {chunk.id} "
            f"(bytes {chunk.start}-{chunk.end}, size={chunk.size})"
        )
        
        try:
            # Use retry handler for resilience
            self.retry_handler.execute(
                lambda: self._download_chunk_once(chunk)
            )
            logger.info(
                f"Worker {self.worker_id}: Successfully downloaded chunk {chunk.id}"
            )
            return True
            
        except Exception as e:
            logger.error(
                f"Worker {self.worker_id}: Failed to download chunk {chunk.id} "
                f"after retries: {e}"
            )
            return False
    
    def _download_chunk_once(self, chunk: ChunkInfo) -> None:
        """
        Attempt to download chunk once (may raise exceptions).
        
        Args:
            chunk: Chunk information
        """
        # Create Range header for this chunk
        headers = {
            'Range': f'bytes={chunk.start}-{chunk.end}'
        }
        
        logger.debug(
            f"Worker {self.worker_id}: Requesting chunk {chunk.id} "
            f"with Range: bytes={chunk.start}-{chunk.end}"
        )
        
        # Make HTTP request with Range header
        response = self.http_client.get(
            self.url,
            headers=headers,
            stream=True
        )
        
        # Verify we got partial content (206)
        if response.status_code not in (200, 206):
            raise ValueError(
                f"Unexpected status code: {response.status_code}"
            )
        
        # Stream response to temporary file
        temp_file = chunk.temp_file
        if temp_file is None:
            raise ValueError(f"Chunk {chunk.id} has no temp file")
        
        bytes_downloaded = 0
        buffer_size = 64 * 1024  # 64KB buffer
        
        with open(temp_file, 'wb') as f:
            for data in response.iter_content(chunk_size=buffer_size):
                if data:
                    f.write(data)
                    bytes_downloaded += len(data)
                    
                    # Report progress
                    if self.progress_callback:
                        self.progress_callback(self.worker_id, bytes_downloaded)
        
        # Verify downloaded size matches expected
        if bytes_downloaded != chunk.size:
            raise ValueError(
                f"Size mismatch: expected {chunk.size}, got {bytes_downloaded}"
            )
        
        logger.debug(
            f"Worker {self.worker_id}: Downloaded {bytes_downloaded} bytes "
            f"to {temp_file}"
        )

