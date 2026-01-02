"""Tests for ThreadSafeFileWriter."""

import tempfile
from pathlib import Path
import threading
import pytest
from swiftload.core.file_writer import ThreadSafeFileWriter


def test_file_writer_basic_write():
    """Test basic file write."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        temp_file = Path(f.name)
    
    try:
        writer = ThreadSafeFileWriter(temp_file)
        writer.open()
        
        data = b"Hello, World!"
        bytes_written = writer.write_at_offset(data, 0)
        
        writer.close()
        
        assert bytes_written == len(data)
        assert temp_file.read_bytes() == data
    finally:
        temp_file.unlink()


def test_file_writer_multiple_writes():
    """Test multiple writes at different offsets."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        temp_file = Path(f.name)
    
    try:
        writer = ThreadSafeFileWriter(temp_file)
        writer.open()
        
        writer.write_at_offset(b"AAA", 0)
        writer.write_at_offset(b"BBB", 3)
        writer.write_at_offset(b"CCC", 6)
        
        writer.close()
        
        assert temp_file.read_bytes() == b"AAABBBCCC"
    finally:
        temp_file.unlink()


def test_file_writer_context_manager():
    """Test using file writer as context manager."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        temp_file = Path(f.name)
    
    try:
        with ThreadSafeFileWriter(temp_file) as writer:
            writer.write_at_offset(b"Test", 0)
        
        assert temp_file.read_bytes() == b"Test"
    finally:
        temp_file.unlink()


def test_file_writer_concurrent_writes():
    """Test concurrent writes from multiple threads."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        temp_file = Path(f.name)
    
    try:
        writer = ThreadSafeFileWriter(temp_file)
        writer.open()
        
        num_threads = 10
        chunk_size = 100
        
        def write_chunk(thread_id):
            offset = thread_id * chunk_size
            data = bytes([thread_id] * chunk_size)
            writer.write_at_offset(data, offset)
        
        threads = []
        for i in range(num_threads):
            thread = threading.Thread(target=write_chunk, args=(i,))
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        writer.close()
        
        # Verify file size
        assert temp_file.stat().st_size == num_threads * chunk_size
        
        # Verify each chunk
        data = temp_file.read_bytes()
        for i in range(num_threads):
            offset = i * chunk_size
            chunk = data[offset:offset + chunk_size]
            assert chunk == bytes([i] * chunk_size)
    finally:
        temp_file.unlink()


def test_file_writer_flush():
    """Test flushing write buffer."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        temp_file = Path(f.name)
    
    try:
        writer = ThreadSafeFileWriter(temp_file)
        writer.open()
        
        writer.write_at_offset(b"Test data", 0)
        writer.flush()
        
        # Data should be flushed to disk
        writer.close()
        
        assert temp_file.read_bytes() == b"Test data"
    finally:
        temp_file.unlink()


def test_file_writer_write_chunk():
    """Test write_chunk method."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        temp_file = Path(f.name)
    
    try:
        writer = ThreadSafeFileWriter(temp_file)
        writer.open()
        
        writer.write_chunk(0, b"Chunk0", 0)
        writer.write_chunk(1, b"Chunk1", 6)
        
        writer.close()
        
        assert temp_file.read_bytes() == b"Chunk0Chunk1"
    finally:
        temp_file.unlink()

