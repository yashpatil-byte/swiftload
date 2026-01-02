"""Tests for IntegrityChecker."""

import tempfile
from pathlib import Path
import pytest
from swiftload.core.integrity import IntegrityChecker


def test_calculate_md5():
    """Test MD5 checksum calculation."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(b"Hello, World!")
        temp_file = Path(f.name)
    
    try:
        md5 = IntegrityChecker.calculate_md5(temp_file)
        # Expected MD5 for "Hello, World!"
        assert md5 == "65a8e27d8879283831b664bd8b7f0ad4"
    finally:
        temp_file.unlink()


def test_calculate_sha256():
    """Test SHA256 checksum calculation."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(b"Hello, World!")
        temp_file = Path(f.name)
    
    try:
        sha256 = IntegrityChecker.calculate_sha256(temp_file)
        # Expected SHA256 for "Hello, World!"
        assert sha256 == "dffd6021bb2bd5b0af676290809ec3a53191dd81c7f70a4b28688a362182986f"
    finally:
        temp_file.unlink()


def test_verify_checksum_success():
    """Test successful checksum verification."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(b"Test data")
        temp_file = Path(f.name)
    
    try:
        # Calculate actual checksum
        actual = IntegrityChecker.calculate_sha256(temp_file)
        
        # Verify with same checksum
        assert IntegrityChecker.verify_checksum(temp_file, actual, "sha256")
    finally:
        temp_file.unlink()


def test_verify_checksum_failure():
    """Test failed checksum verification."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(b"Test data")
        temp_file = Path(f.name)
    
    try:
        # Verify with wrong checksum
        wrong_checksum = "0" * 64
        assert not IntegrityChecker.verify_checksum(temp_file, wrong_checksum, "sha256")
    finally:
        temp_file.unlink()


def test_verify_file_size_success():
    """Test successful file size verification."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        data = b"Test data"
        f.write(data)
        temp_file = Path(f.name)
    
    try:
        assert IntegrityChecker.verify_file_size(temp_file, len(data))
    finally:
        temp_file.unlink()


def test_verify_file_size_failure():
    """Test failed file size verification."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(b"Test data")
        temp_file = Path(f.name)
    
    try:
        assert not IntegrityChecker.verify_file_size(temp_file, 999)
    finally:
        temp_file.unlink()


def test_verify_download_complete():
    """Test complete download verification."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        data = b"Test file content"
        f.write(data)
        temp_file = Path(f.name)
    
    try:
        checksum = IntegrityChecker.calculate_sha256(temp_file)
        
        assert IntegrityChecker.verify_download(
            temp_file,
            len(data),
            checksum,
            "sha256"
        )
    finally:
        temp_file.unlink()


def test_empty_file_checksum():
    """Test checksum of empty file."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        temp_file = Path(f.name)
    
    try:
        md5 = IntegrityChecker.calculate_md5(temp_file)
        # MD5 of empty file
        assert md5 == "d41d8cd98f00b204e9800998ecf8427e"
    finally:
        temp_file.unlink()

