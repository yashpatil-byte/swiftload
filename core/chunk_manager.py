"""
Chunk management for parallel downloads.

Handles splitting files into chunks, tracking download progress,
and merging chunks back together.
"""

import json
import logging
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
from threading import Lock
from typing import List, Optional, Dict

logger = logging.getLogger(__name__)


class ChunkStatus(str, Enum):
    """Status of a download chunk."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETE = "complete"
    FAILED = "failed"


@dataclass
class ChunkInfo:
    """Information about a download chunk."""
    id: int
    start: int
    end: int
    status: ChunkStatus = ChunkStatus.PENDING
    bytes_downloaded: int = 0
    temp_file: Optional[Path] = None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        result = asdict(self)
        result['status'] = self.status.value
        if self.temp_file:
            result['temp_file'] = str(self.temp_file)
        return result
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'ChunkInfo':
        """Create from dictionary."""
        data['status'] = ChunkStatus(data['status'])
        if data.get('temp_file'):
            data['temp_file'] = Path(data['temp_file'])
        return cls(**data)
    
    @property
    def size(self) -> int:
        """Total size of this chunk in bytes."""
        return self.end - self.start + 1
    
    @property
    def progress_percent(self) -> float:
        """Download progress as percentage."""
        if self.size == 0:
            return 100.0
        return (self.bytes_downloaded / self.size) * 100.0


@dataclass
class DownloadState:
    """Complete state of a download for resume support."""
    url: str
    output_path: Path
    total_size: int
    num_chunks: int
    chunks: List[ChunkInfo]
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            'url': self.url,
            'output_path': str(self.output_path),
            'total_size': self.total_size,
            'num_chunks': self.num_chunks,
            'chunks': [chunk.to_dict() for chunk in self.chunks]
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'DownloadState':
        """Create from dictionary."""
        data['output_path'] = Path(data['output_path'])
        data['chunks'] = [ChunkInfo.from_dict(c) for c in data['chunks']]
        return cls(**data)
    
    def save(self, state_file: Path) -> None:
        """Save state to file."""
        with open(state_file, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
        logger.debug(f"Saved download state to {state_file}")
    
    @classmethod
    def load(cls, state_file: Path) -> 'DownloadState':
        """Load state from file."""
        with open(state_file, 'r') as f:
            data = json.load(f)
        logger.debug(f"Loaded download state from {state_file}")
        return cls.from_dict(data)


class ChunkManager:
    """
    Manages file chunking for parallel downloads.
    
    Responsibilities:
    - Split files into optimal chunks
    - Track chunk download progress
    - Merge chunks into final file
    - Persist state for resume support
    """
    
    def __init__(self, total_size: int, num_chunks: int, temp_dir: Path):
        """
        Initialize chunk manager.
        
        Args:
            total_size: Total file size in bytes
            num_chunks: Number of chunks to create
            temp_dir: Directory for temporary chunk files
        """
        self.total_size = total_size
        self.num_chunks = num_chunks
        self.temp_dir = Path(temp_dir)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        self.chunks: List[ChunkInfo] = []
        self._lock = Lock()  # Single lock for all chunk operations
        
        self._create_chunks()
        
        logger.info(
            f"ChunkManager initialized: {total_size} bytes, "
            f"{num_chunks} chunks"
        )
    
    def _create_chunks(self) -> None:
        """Create chunk information for parallel download."""
        chunk_size = self.total_size // self.num_chunks
        
        for i in range(self.num_chunks):
            start = i * chunk_size
            # Last chunk gets any remaining bytes
            if i == self.num_chunks - 1:
                end = self.total_size - 1
            else:
                end = start + chunk_size - 1
            
            temp_file = self.temp_dir / f"swiftload_chunk_{i}"
            
            chunk = ChunkInfo(
                id=i,
                start=start,
                end=end,
                temp_file=temp_file
            )
            self.chunks.append(chunk)
        
        logger.debug(f"Created {len(self.chunks)} chunks")
    
    def get_next_chunk(self) -> Optional[ChunkInfo]:
        """
        Get next pending chunk for download.
        
        Returns:
            Next chunk to download, or None if all complete/in-progress
        """
        with self._lock:
            for chunk in self.chunks:
                if chunk.status == ChunkStatus.PENDING:
                    chunk.status = ChunkStatus.IN_PROGRESS
                    logger.debug(f"Assigned chunk {chunk.id} for download")
                    return chunk
        return None
    
    def update_chunk_progress(self, chunk_id: int, bytes_downloaded: int) -> None:
        """
        Update progress for a chunk.
        
        Args:
            chunk_id: ID of the chunk
            bytes_downloaded: Number of bytes downloaded so far
        """
        with self._lock:
            self.chunks[chunk_id].bytes_downloaded = bytes_downloaded
    
    def mark_chunk_complete(self, chunk_id: int) -> None:
        """
        Mark a chunk as successfully downloaded.
        
        Args:
            chunk_id: ID of the chunk
        """
        with self._lock:
            self.chunks[chunk_id].status = ChunkStatus.COMPLETE
            logger.info(f"Chunk {chunk_id} marked complete")
    
    def mark_chunk_failed(self, chunk_id: int) -> None:
        """
        Mark a chunk as failed (for retry).
        
        Args:
            chunk_id: ID of the chunk
        """
        with self._lock:
            self.chunks[chunk_id].status = ChunkStatus.FAILED
            self.chunks[chunk_id].bytes_downloaded = 0
            logger.warning(f"Chunk {chunk_id} marked failed")
    
    def reset_failed_chunks(self) -> None:
        """Reset all failed chunks to pending for retry."""
        with self._lock:
            for chunk in self.chunks:
                if chunk.status == ChunkStatus.FAILED:
                    chunk.status = ChunkStatus.PENDING
                    chunk.bytes_downloaded = 0
            logger.debug("Reset failed chunks to pending")
    
    def all_chunks_complete(self) -> bool:
        """Check if all chunks are downloaded."""
        with self._lock:
            return all(c.status == ChunkStatus.COMPLETE for c in self.chunks)
    
    def get_total_downloaded(self) -> int:
        """Get total bytes downloaded across all chunks."""
        with self._lock:
            return sum(c.bytes_downloaded for c in self.chunks)
    
    def get_progress_percent(self) -> float:
        """Get overall download progress as percentage."""
        if self.total_size == 0:
            return 100.0
        return (self.get_total_downloaded() / self.total_size) * 100.0
    
    def merge_chunks(self, output_file: Path, buffer_size: int = 1024 * 1024) -> None:
        """
        Merge all chunk files into final output file.
        
        Uses streaming merge for memory efficiency - reads and writes in buffers
        rather than loading entire chunks into memory.
        
        Args:
            output_file: Path to final output file
            buffer_size: Size of buffer for streaming (default 1MB)
        """
        logger.info(f"Merging {len(self.chunks)} chunks into {output_file}")
        
        with open(output_file, 'wb') as outfile:
            for chunk in sorted(self.chunks, key=lambda c: c.id):
                if chunk.status != ChunkStatus.COMPLETE:
                    raise ValueError(
                        f"Cannot merge: chunk {chunk.id} not complete"
                    )
                
                if not chunk.temp_file or not chunk.temp_file.exists():
                    raise ValueError(
                        f"Cannot merge: chunk {chunk.id} temp file missing"
                    )
                
                # Stream chunk data to output file
                with open(chunk.temp_file, 'rb') as infile:
                    while True:
                        buffer = infile.read(buffer_size)
                        if not buffer:
                            break
                        outfile.write(buffer)
                
                logger.debug(f"Merged chunk {chunk.id}")
        
        logger.info(f"Successfully merged all chunks to {output_file}")
    
    def cleanup_temp_files(self) -> None:
        """Delete all temporary chunk files."""
        for chunk in self.chunks:
            if chunk.temp_file and chunk.temp_file.exists():
                try:
                    chunk.temp_file.unlink()
                    logger.debug(f"Deleted temp file: {chunk.temp_file}")
                except Exception as e:
                    logger.warning(f"Failed to delete {chunk.temp_file}: {e}")
        
        # Try to remove temp directory if empty
        try:
            self.temp_dir.rmdir()
            logger.debug(f"Deleted temp directory: {self.temp_dir}")
        except OSError:
            pass  # Directory not empty or doesn't exist
    
    def create_state(self, url: str, output_path: Path) -> DownloadState:
        """
        Create download state for persistence.
        
        Args:
            url: Download URL
            output_path: Output file path
            
        Returns:
            DownloadState object
        """
        with self._lock:
            return DownloadState(
                url=url,
                output_path=output_path,
                total_size=self.total_size,
                num_chunks=self.num_chunks,
                chunks=self.chunks.copy()
            )
    
    @classmethod
    def from_state(cls, state: DownloadState, temp_dir: Path) -> 'ChunkManager':
        """
        Restore ChunkManager from saved state.
        
        Args:
            state: DownloadState to restore from
            temp_dir: Directory for temporary files
            
        Returns:
            Restored ChunkManager
        """
        manager = cls.__new__(cls)
        manager.total_size = state.total_size
        manager.num_chunks = state.num_chunks
        manager.temp_dir = Path(temp_dir)
        manager.chunks = state.chunks
        manager._lock = Lock()
        
        logger.info(f"Restored ChunkManager from state: {state.num_chunks} chunks")
        return manager

