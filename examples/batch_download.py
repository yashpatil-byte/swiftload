"""
Batch download example for SwiftLoad.

Demonstrates downloading multiple files from a list.
"""

import logging
from pathlib import Path
from typing import List, Dict
from swiftload.core.orchestrator import DownloadOrchestrator
from swiftload.core.integrity import IntegrityChecker


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)


class BatchDownloader:
    """Download multiple files in batch."""
    
    def __init__(self, output_dir: Path):
        """
        Initialize batch downloader.
        
        Args:
            output_dir: Directory to save downloaded files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.results: List[Dict] = []
    
    def download_file(
        self,
        url: str,
        filename: str,
        num_threads: int = None,
        expected_checksum: str = None
    ) -> bool:
        """
        Download a single file.
        
        Args:
            url: URL to download
            filename: Output filename
            num_threads: Number of threads (auto if None)
            expected_checksum: Optional expected SHA256 checksum
            
        Returns:
            True if successful, False otherwise
        """
        print(f"\n{'=' * 70}")
        print(f"Downloading: {filename}")
        print(f"URL: {url}")
        print('=' * 70)
        
        output_path = self.output_dir / filename
        
        try:
            orchestrator = DownloadOrchestrator(
                url=url,
                output_path=output_path,
                num_threads=num_threads,
                expected_checksum=expected_checksum,
                checksum_algorithm="sha256"
            )
            
            success = orchestrator.download()
            
            result = {
                'url': url,
                'filename': filename,
                'success': success,
                'output_path': str(output_path)
            }
            
            if success:
                # Calculate checksum
                checksum = IntegrityChecker.calculate_sha256(output_path)
                result['checksum'] = checksum
                result['size_mb'] = output_path.stat().st_size / (1024 * 1024)
                
                print(f"✓ Success: {filename}")
                print(f"  Size: {result['size_mb']:.2f} MB")
                print(f"  SHA256: {checksum}")
            else:
                print(f"✗ Failed: {filename}")
                result['error'] = "Download failed"
            
            self.results.append(result)
            return success
            
        except Exception as e:
            print(f"✗ Error downloading {filename}: {e}")
            self.results.append({
                'url': url,
                'filename': filename,
                'success': False,
                'error': str(e)
            })
            return False
    
    def download_batch(self, file_list: List[Dict]) -> int:
        """
        Download batch of files.
        
        Args:
            file_list: List of dictionaries with 'url', 'filename', and optional
                      'threads' and 'checksum' keys
            
        Returns:
            Number of successful downloads
        """
        print(f"\n{'=' * 70}")
        print(f"BATCH DOWNLOAD: {len(file_list)} files")
        print('=' * 70)
        
        successful = 0
        
        for i, file_info in enumerate(file_list, 1):
            print(f"\n[{i}/{len(file_list)}]")
            
            url = file_info['url']
            filename = file_info.get('filename', Path(url).name)
            num_threads = file_info.get('threads')
            checksum = file_info.get('checksum')
            
            if self.download_file(url, filename, num_threads, checksum):
                successful += 1
        
        # Print summary
        self._print_summary(successful, len(file_list))
        
        return successful
    
    def _print_summary(self, successful: int, total: int):
        """Print batch download summary."""
        print(f"\n{'=' * 70}")
        print("BATCH DOWNLOAD SUMMARY")
        print('=' * 70)
        print(f"Total files: {total}")
        print(f"Successful: {successful}")
        print(f"Failed: {total - successful}")
        print(f"Success rate: {(successful / total * 100):.1f}%")
        print('=' * 70)
        
        # List failed downloads
        failed = [r for r in self.results if not r['success']]
        if failed:
            print("\nFailed downloads:")
            for result in failed:
                error = result.get('error', 'Unknown error')
                print(f"  ✗ {result['filename']}: {error}")
        
        print()


def main():
    """Main entry point."""
    # Example file list
    file_list = [
        {
            'url': 'https://speed.hetzner.de/10MB.bin',
            'filename': 'test_10mb.bin',
            'threads': 2
        },
        {
            'url': 'https://speed.hetzner.de/100MB.bin',
            'filename': 'test_100mb.bin',
            'threads': 4
        },
        {
            'url': 'https://speed.hetzner.de/1GB.bin',
            'filename': 'test_1gb.bin',
            'threads': 8
        }
    ]
    
    # Create batch downloader
    downloader = BatchDownloader(output_dir=Path("./downloads"))
    
    # Download batch
    successful = downloader.download_batch(file_list)
    
    return 0 if successful == len(file_list) else 1


if __name__ == '__main__':
    exit(main())

