"""
Thread-safe file writing for parallel downloads.

Coordinates writes from multiple worker threads to prevent race conditions
and data corruption.
"""

import logging
from pathlib import Path
from threading import Lock
from typing import BinaryIO, Optional

logger = logging.getLogger(__name__)


class ThreadSafeFileWriter:
    """
    Thread-safe file writer for concurrent downloads.
    
    Uses locks and buffering to coordinate writes from multiple threads,
    ensuring no data corruption or race conditions.
    """
    
    def __init__(self, file_path: Path, buffer_size: int = 1024 * 1024):
        """
        Initialize thread-safe file writer.
        
        Args:
            file_path: Path to file to write
            buffer_size: Size of write buffer (default 1MB)
        """
        self.file_path = file_path
        self.buffer_size = buffer_size
        self._lock = Lock()
        self._file: Optional[BinaryIO] = None
        
        logger.debug(
            f"ThreadSafeFileWriter initialized: {file_path}, "
            f"buffer_size={buffer_size}"
        )
    
    def open(self, mode: str = 'wb') -> None:
        """
        Open file for writing.
        
        Args:
            mode: File open mode ('wb' for write, 'ab' for append)
        """
        with self._lock:
            if self._file is not None:
                logger.warning("File already open, closing first")
                self._file.close()
            
            self._file = open(self.file_path, mode, buffering=self.buffer_size)
            logger.debug(f"Opened file: {self.file_path} (mode={mode})")
    
    def write_at_offset(self, data: bytes, offset: int) -> int:
        """
        Write data at specific file offset.
        
        Thread-safe operation that seeks to offset and writes data.
        
        Args:
            data: Bytes to write
            offset: File offset to write at
            
        Returns:
            Number of bytes written
        """
        if self._file is None:
            raise ValueError("File not opened")
        
        with self._lock:
            self._file.seek(offset)
            bytes_written = self._file.write(data)
            logger.debug(
                f"Wrote {bytes_written} bytes at offset {offset}"
            )
            return bytes_written
    
    def write_chunk(self, chunk_id: int, data: bytes, offset: int) -> int:
        """
        Write chunk data to file.
        
        Args:
            chunk_id: ID of the chunk being written
            data: Chunk data
            offset: File offset to write at
            
        Returns:
            Number of bytes written
        """
        logger.debug(f"Writing chunk {chunk_id}: {len(data)} bytes at {offset}")
        return self.write_at_offset(data, offset)
    
    def flush(self) -> None:
        """Flush write buffer to disk."""
        if self._file is not None:
            with self._lock:
                self._file.flush()
                logger.debug("Flushed write buffer")
    
    def sync(self) -> None:
        """Sync file to disk (force write)."""
        if self._file is not None:
            with self._lock:
                self._file.flush()
                import os
                os.fsync(self._file.fileno())
                logger.debug("Synced file to disk")
    
    def close(self) -> None:
        """Close file and release resources."""
        with self._lock:
            if self._file is not None:
                self._file.flush()
                self._file.close()
                self._file = None
                logger.debug(f"Closed file: {self.file_path}")
    
    def __enter__(self):
        """Context manager entry."""
        self.open()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
        return False

