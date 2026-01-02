"""Tests for ChunkManager."""

import tempfile
from pathlib import Path
import pytest
from swiftload.core.chunk_manager import ChunkManager, ChunkStatus, DownloadState


def test_chunk_creation():
    """Test chunk creation logic."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manager = ChunkManager(
            total_size=1000,
            num_chunks=4,
            temp_dir=Path(tmpdir)
        )
        
        assert len(manager.chunks) == 4
        assert manager.chunks[0].start == 0
        assert manager.chunks[0].end == 249
        assert manager.chunks[3].end == 999  # Last chunk gets remainder


def test_chunk_size_calculation():
    """Test chunk size calculation."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manager = ChunkManager(
            total_size=10000,
            num_chunks=3,
            temp_dir=Path(tmpdir)
        )
        
        # First two chunks should be equal
        assert manager.chunks[0].size == manager.chunks[1].size
        # Last chunk may be slightly larger
        assert manager.chunks[2].size >= manager.chunks[0].size


def test_get_next_chunk():
    """Test getting next pending chunk."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manager = ChunkManager(
            total_size=1000,
            num_chunks=3,
            temp_dir=Path(tmpdir)
        )
        
        chunk1 = manager.get_next_chunk()
        assert chunk1 is not None
        assert chunk1.id == 0
        assert chunk1.status == ChunkStatus.IN_PROGRESS
        
        chunk2 = manager.get_next_chunk()
        assert chunk2 is not None
        assert chunk2.id == 1


def test_no_more_chunks():
    """Test when no pending chunks remain."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manager = ChunkManager(
            total_size=1000,
            num_chunks=2,
            temp_dir=Path(tmpdir)
        )
        
        # Get all chunks
        manager.get_next_chunk()
        manager.get_next_chunk()
        
        # No more chunks
        assert manager.get_next_chunk() is None


def test_mark_chunk_complete():
    """Test marking chunk as complete."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manager = ChunkManager(
            total_size=1000,
            num_chunks=2,
            temp_dir=Path(tmpdir)
        )
        
        manager.mark_chunk_complete(0)
        assert manager.chunks[0].status == ChunkStatus.COMPLETE


def test_all_chunks_complete():
    """Test checking if all chunks are complete."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manager = ChunkManager(
            total_size=1000,
            num_chunks=2,
            temp_dir=Path(tmpdir)
        )
        
        assert not manager.all_chunks_complete()
        
        manager.mark_chunk_complete(0)
        assert not manager.all_chunks_complete()
        
        manager.mark_chunk_complete(1)
        assert manager.all_chunks_complete()


def test_progress_tracking():
    """Test progress tracking."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manager = ChunkManager(
            total_size=1000,
            num_chunks=2,
            temp_dir=Path(tmpdir)
        )
        
        manager.update_chunk_progress(0, 250)
        manager.update_chunk_progress(1, 500)
        
        assert manager.get_total_downloaded() == 750
        assert manager.get_progress_percent() == 75.0


def test_merge_chunks():
    """Test merging chunks into final file."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        
        manager = ChunkManager(
            total_size=300,
            num_chunks=3,
            temp_dir=tmpdir
        )
        
        # Write test data to chunk files
        for i, chunk in enumerate(manager.chunks):
            # Create data that's exactly chunk.size bytes
            data = bytes([i] * chunk.size)
            with open(chunk.temp_file, 'wb') as f:
                f.write(data)
            chunk.status = ChunkStatus.COMPLETE
        
        # Merge chunks
        output_file = tmpdir / "merged.bin"
        manager.merge_chunks(output_file)
        
        # Verify merged file exists and has correct size
        assert output_file.exists()
        assert output_file.stat().st_size == 300


def test_state_persistence():
    """Test saving and loading download state."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        
        manager = ChunkManager(
            total_size=1000,
            num_chunks=2,
            temp_dir=tmpdir
        )
        
        manager.mark_chunk_complete(0)
        manager.update_chunk_progress(1, 250)
        
        # Create and save state
        state = manager.create_state(
            "https://example.com/file",
            tmpdir / "output.bin"
        )
        state_file = tmpdir / "state.json"
        state.save(state_file)
        
        # Load state
        loaded_state = DownloadState.load(state_file)
        assert loaded_state.url == "https://example.com/file"
        assert loaded_state.total_size == 1000
        assert loaded_state.num_chunks == 2
        assert len(loaded_state.chunks) == 2


def test_reset_failed_chunks():
    """Test resetting failed chunks."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manager = ChunkManager(
            total_size=1000,
            num_chunks=3,
            temp_dir=Path(tmpdir)
        )
        
        manager.mark_chunk_failed(0)
        manager.mark_chunk_failed(1)
        
        assert manager.chunks[0].status == ChunkStatus.FAILED
        assert manager.chunks[1].status == ChunkStatus.FAILED
        
        manager.reset_failed_chunks()
        
        assert manager.chunks[0].status == ChunkStatus.PENDING
        assert manager.chunks[1].status == ChunkStatus.PENDING


def test_chunk_info_progress():
    """Test ChunkInfo progress calculation."""
    with tempfile.TemporaryDirectory() as tmpdir:
        manager = ChunkManager(
            total_size=1000,
            num_chunks=1,
            temp_dir=Path(tmpdir)
        )
        
        chunk = manager.chunks[0]
        assert chunk.progress_percent == 0.0
        
        manager.update_chunk_progress(0, 500)
        assert chunk.progress_percent == 50.0

