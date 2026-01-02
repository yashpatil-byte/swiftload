"""
Basic download example for SwiftLoad.

Demonstrates simple file download with automatic thread optimization.
"""

import logging
from pathlib import Path
from swiftload.core.orchestrator import DownloadOrchestrator


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)


def main():
    """Download a file using SwiftLoad."""
    # Example: Download a sample file
    url = "https://speed.hetzner.de/100MB.bin"  # 100MB test file
    output_path = Path("./downloads/sample.bin")
    
    print(f"Downloading: {url}")
    print(f"Output: {output_path}\n")
    
    # Create orchestrator (threads auto-calculated based on file size)
    orchestrator = DownloadOrchestrator(
        url=url,
        output_path=output_path
    )
    
    # Execute download
    success = orchestrator.download()
    
    if success:
        print(f"\n✓ Download successful!")
        print(f"File saved to: {output_path}")
        print(f"Size: {output_path.stat().st_size / (1024 * 1024):.2f} MB")
    else:
        print("\n✗ Download failed")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())

