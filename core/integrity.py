"""
Integrity verification for downloaded files.

Provides checksum calculation and verification to ensure file integrity.
"""

import hashlib
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class IntegrityChecker:
    """
    Calculates and verifies file checksums.
    
    Supports MD5, SHA256, and file size verification to detect corruption.
    """
    
    BUFFER_SIZE = 1024 * 1024  # 1MB buffer for reading
    
    @staticmethod
    def calculate_md5(file_path: Path) -> str:
        """
        Calculate MD5 checksum of a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            MD5 checksum as hex string
        """
        md5_hash = hashlib.md5()
        
        with open(file_path, 'rb') as f:
            while chunk := f.read(IntegrityChecker.BUFFER_SIZE):
                md5_hash.update(chunk)
        
        checksum = md5_hash.hexdigest()
        logger.debug(f"Calculated MD5 for {file_path}: {checksum}")
        return checksum
    
    @staticmethod
    def calculate_sha256(file_path: Path) -> str:
        """
        Calculate SHA256 checksum of a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            SHA256 checksum as hex string
        """
        sha256_hash = hashlib.sha256()
        
        with open(file_path, 'rb') as f:
            while chunk := f.read(IntegrityChecker.BUFFER_SIZE):
                sha256_hash.update(chunk)
        
        checksum = sha256_hash.hexdigest()
        logger.debug(f"Calculated SHA256 for {file_path}: {checksum}")
        return checksum
    
    @staticmethod
    def verify_checksum(
        file_path: Path,
        expected_checksum: str,
        algorithm: str = "sha256"
    ) -> bool:
        """
        Verify file checksum against expected value.
        
        Args:
            file_path: Path to the file
            expected_checksum: Expected checksum value
            algorithm: Hash algorithm ('md5' or 'sha256')
            
        Returns:
            True if checksums match, False otherwise
        """
        if algorithm.lower() == "md5":
            actual = IntegrityChecker.calculate_md5(file_path)
        elif algorithm.lower() == "sha256":
            actual = IntegrityChecker.calculate_sha256(file_path)
        else:
            raise ValueError(f"Unsupported algorithm: {algorithm}")
        
        match = actual.lower() == expected_checksum.lower()
        
        if match:
            logger.info(f"Checksum verification passed for {file_path}")
        else:
            logger.error(
                f"Checksum mismatch for {file_path}: "
                f"expected {expected_checksum}, got {actual}"
            )
        
        return match
    
    @staticmethod
    def verify_file_size(file_path: Path, expected_size: int) -> bool:
        """
        Verify file size matches expected value.
        
        Args:
            file_path: Path to the file
            expected_size: Expected file size in bytes
            
        Returns:
            True if sizes match, False otherwise
        """
        actual_size = file_path.stat().st_size
        match = actual_size == expected_size
        
        if match:
            logger.info(f"File size verification passed for {file_path}")
        else:
            logger.error(
                f"File size mismatch for {file_path}: "
                f"expected {expected_size} bytes, got {actual_size} bytes"
            )
        
        return match
    
    @staticmethod
    def verify_download(
        file_path: Path,
        expected_size: int,
        expected_checksum: Optional[str] = None,
        algorithm: str = "sha256"
    ) -> bool:
        """
        Comprehensive verification of downloaded file.
        
        Args:
            file_path: Path to the downloaded file
            expected_size: Expected file size in bytes
            expected_checksum: Optional expected checksum
            algorithm: Hash algorithm for checksum verification
            
        Returns:
            True if all verifications pass, False otherwise
        """
        logger.info(f"Verifying download: {file_path}")
        
        # Check file exists
        if not file_path.exists():
            logger.error(f"File does not exist: {file_path}")
            return False
        
        # Verify size
        if not IntegrityChecker.verify_file_size(file_path, expected_size):
            return False
        
        # Verify checksum if provided
        if expected_checksum:
            if not IntegrityChecker.verify_checksum(
                file_path, expected_checksum, algorithm
            ):
                return False
        
        logger.info(f"Download verification successful: {file_path}")
        return True

