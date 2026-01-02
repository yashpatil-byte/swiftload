"""
Resume download example for SwiftLoad.

Demonstrates how to save and resume interrupted downloads.
"""

import logging
from pathlib import Path
import signal
import sys
from swiftload.core.orchestrator import DownloadOrchestrator


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)


# Global state for signal handling
orchestrator = None
state_file = Path("./download_state.json")


def signal_handler(sig, frame):
    """Handle interrupt signal and save state."""
    print("\n\n⚠️  Download interrupted! Saving state...")
    
    if orchestrator and orchestrator.chunk_manager:
        try:
            orchestrator.save_state(state_file)
            print(f"✓ State saved to: {state_file}")
            print("\nTo resume, run:")
            print(f"  python resume_download.py --resume {state_file}")
        except Exception as e:
            print(f"✗ Failed to save state: {e}")
    
    sys.exit(1)


def start_new_download():
    """Start a new download."""
    global orchestrator
    
    url = "https://speed.hetzner.de/100MB.bin"
    output_path = Path("./downloads/resume_test.bin")
    
    print(f"Starting download: {url}")
    print(f"Output: {output_path}")
    print("Press Ctrl+C to interrupt and test resume\n")
    
    orchestrator = DownloadOrchestrator(
        url=url,
        output_path=output_path,
        num_threads=4
    )
    
    success = orchestrator.download()
    
    if success:
        print(f"\n✓ Download completed successfully!")
        # Clean up state file if it exists
        if state_file.exists():
            state_file.unlink()
    else:
        print("\n✗ Download failed")
        if orchestrator.chunk_manager:
            orchestrator.save_state(state_file)
            print(f"State saved to: {state_file}")
    
    return 0 if success else 1


def resume_download(resume_state_file: Path):
    """Resume download from saved state."""
    global orchestrator
    
    if not resume_state_file.exists():
        print(f"✗ State file not found: {resume_state_file}")
        return 1
    
    print(f"Resuming download from: {resume_state_file}\n")
    
    try:
        orchestrator = DownloadOrchestrator.resume_from_state(resume_state_file)
    except Exception as e:
        print(f"✗ Failed to load state: {e}")
        return 1
    
    success = orchestrator.download()
    
    if success:
        print(f"\n✓ Download completed successfully!")
        # Clean up state file
        resume_state_file.unlink()
    else:
        print("\n✗ Download failed")
        if orchestrator.chunk_manager:
            orchestrator.save_state(resume_state_file)
            print(f"State saved to: {resume_state_file}")
    
    return 0 if success else 1


def main():
    """Main entry point."""
    # Register signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    
    # Check if resuming or starting new
    if len(sys.argv) > 2 and sys.argv[1] == '--resume':
        resume_state = Path(sys.argv[2])
        return resume_download(resume_state)
    else:
        return start_new_download()


if __name__ == '__main__':
    exit(main())

