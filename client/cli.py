"""
Command-line interface for SwiftLoad.

Provides user-friendly CLI with progress bars and colored output.
"""

import argparse
import logging
import sys
import time
from pathlib import Path
from typing import Optional
from swiftload.core.orchestrator import DownloadOrchestrator
from swiftload.core.progress import ProgressTracker


# ANSI color codes
class Colors:
    GREEN = '\033[92m'
    BLUE = '\033[94m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    END = '\033[0m'


def format_colored(text: str, color: str) -> str:
    """Format text with color."""
    return f"{color}{text}{Colors.END}"


def print_banner():
    """Print SwiftLoad banner."""
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   ███████╗██╗    ██╗██╗███████╗████████╗██╗      ██████╗      ║
║   ██╔════╝██║    ██║██║██╔════╝╚══██╔══╝██║     ██╔═══██╗     ║
║   ███████╗██║ █╗ ██║██║█████╗     ██║   ██║     ██║   ██║     ║
║   ╚════██║██║███╗██║██║██╔══╝     ██║   ██║     ██║   ██║     ║
║   ███████║╚███╔███╔╝██║██║        ██║   ███████╗╚██████╔╝     ║
║   ╚══════╝ ╚══╝╚══╝ ╚═╝╚═╝        ╚═╝   ╚══════╝ ╚═════╝      ║
║                                                               ║
║        High-Performance Multithreaded File Downloader        ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
    """
    print(format_colored(banner, Colors.BLUE))


def create_progress_bar(percent: float, width: int = 40) -> str:
    """
    Create ASCII progress bar.
    
    Args:
        percent: Progress percentage (0-100)
        width: Width of progress bar in characters
        
    Returns:
        Formatted progress bar string
    """
    filled = int(width * percent / 100)
    bar = '█' * filled + '░' * (width - filled)
    return f"[{bar}]"


def display_progress(orchestrator: DownloadOrchestrator, update_interval: float = 0.5):
    """
    Display real-time download progress.
    
    Args:
        orchestrator: DownloadOrchestrator with progress tracker
        update_interval: Update interval in seconds
    """
    tracker = orchestrator.progress_tracker
    if not tracker:
        return
    
    print(format_colored("\n📥 Download Progress:", Colors.BOLD))
    print(f"URL: {orchestrator.url}")
    print(f"Output: {orchestrator.output_path}")
    print(f"Size: {tracker.format_size(tracker.total_size)}")
    print(f"Threads: {tracker.num_threads}\n")
    
    # Clear line for updates
    def clear_lines(n):
        for _ in range(n):
            sys.stdout.write('\x1b[1A')  # Move up
            sys.stdout.write('\x1b[2K')  # Clear line
    
    first_update = True
    
    while not tracker.is_complete():
        if not first_update:
            clear_lines(4 + tracker.num_threads)
        first_update = False
        
        summary = tracker.get_summary()
        percent = summary['progress_percent']
        downloaded = summary['downloaded']
        speed_mbps = summary['speed_mbps']
        eta = summary['eta_seconds']
        
        # Overall progress bar
        bar = create_progress_bar(percent, width=50)
        print(format_colored(bar, Colors.GREEN) + f" {percent:.1f}%")
        
        # Stats
        print(
            f"Downloaded: {tracker.format_size(downloaded)} / "
            f"{tracker.format_size(tracker.total_size)}"
        )
        print(f"Speed: {format_colored(f'{speed_mbps:.2f} MB/s', Colors.YELLOW)}", end="")
        if eta is not None:
            print(f" | ETA: {format_colored(tracker.format_time(eta), Colors.YELLOW)}")
        else:
            print()
        
        print(f"Active: {summary['active_threads']}/{summary['num_threads']} threads\n")
        
        # Per-thread progress
        thread_stats = tracker.get_thread_stats()
        for tid in sorted(thread_stats.keys()):
            t = thread_stats[tid]
            thread_percent = t.progress_percent
            thread_bar = create_progress_bar(thread_percent, width=30)
            
            status_symbol = {
                'pending': '⏸',
                'active': '▶',
                'complete': '✓',
                'failed': '✗'
            }.get(t.status, '?')
            
            status_color = {
                'active': Colors.YELLOW,
                'complete': Colors.GREEN,
                'failed': Colors.RED
            }.get(t.status, '')
            
            print(
                f"Thread {tid}: {format_colored(status_symbol, status_color)} "
                f"{thread_bar} {thread_percent:.0f}% "
                f"({tracker.format_size(t.bytes_downloaded)})"
            )
        
        sys.stdout.flush()
        time.sleep(update_interval)
    
    # Final update
    if not first_update:
        clear_lines(4 + tracker.num_threads)
    
    summary = tracker.get_summary()
    print(format_colored(create_progress_bar(100, width=50), Colors.GREEN) + " 100%")
    print(
        f"Downloaded: {tracker.format_size(tracker.total_size)} / "
        f"{tracker.format_size(tracker.total_size)}"
    )
    print(
        f"Avg Speed: {format_colored(f'{summary["speed_mbps"]:.2f} MB/s', Colors.YELLOW)} | "
        f"Time: {format_colored(tracker.format_time(summary['elapsed_time']), Colors.YELLOW)}"
    )
    print(f"Threads: {summary['complete_threads']}/{summary['num_threads']} complete\n")


def download_command(args):
    """Handle download command."""
    print_banner()
    
    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # Create orchestrator
    orchestrator = DownloadOrchestrator(
        url=args.url,
        output_path=Path(args.output) if args.output else Path(Path(args.url).name),
        num_threads=args.threads,
        temp_dir=Path(args.temp_dir) if args.temp_dir else None,
        expected_checksum=args.checksum,
        checksum_algorithm=args.checksum_algo
    )
    
    # Start download in background
    import threading
    
    success = [False]
    error = [None]
    
    def download_thread():
        try:
            success[0] = orchestrator.download()
        except Exception as e:
            error[0] = e
    
    thread = threading.Thread(target=download_thread, daemon=True)
    thread.start()
    
    # Display progress
    time.sleep(0.5)  # Wait for download to initialize
    display_progress(orchestrator)
    
    # Wait for completion
    thread.join()
    
    if error[0]:
        print(format_colored(f"\n❌ Download failed: {error[0]}", Colors.RED))
        return 1
    
    if success[0]:
        print(format_colored(f"✓ Download completed successfully!", Colors.GREEN))
        print(f"File saved to: {orchestrator.output_path}")
        return 0
    else:
        print(format_colored("\n❌ Download failed", Colors.RED))
        return 1


def resume_command(args):
    """Handle resume command."""
    print_banner()
    
    # Configure logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%H:%M:%S'
    )
    
    state_file = Path(args.state_file)
    
    if not state_file.exists():
        print(format_colored(f"❌ State file not found: {state_file}", Colors.RED))
        return 1
    
    try:
        orchestrator = DownloadOrchestrator.resume_from_state(state_file)
    except Exception as e:
        print(format_colored(f"❌ Failed to load state: {e}", Colors.RED))
        return 1
    
    print(format_colored(f"📥 Resuming download from {state_file}", Colors.BLUE))
    
    # Start download
    import threading
    
    success = [False]
    error = [None]
    
    def download_thread():
        try:
            success[0] = orchestrator.download()
        except Exception as e:
            error[0] = e
    
    thread = threading.Thread(target=download_thread, daemon=True)
    thread.start()
    
    # Display progress
    time.sleep(0.5)
    display_progress(orchestrator)
    
    # Wait for completion
    thread.join()
    
    if error[0]:
        print(format_colored(f"\n❌ Download failed: {error[0]}", Colors.RED))
        return 1
    
    if success[0]:
        print(format_colored(f"✓ Download completed successfully!", Colors.GREEN))
        print(f"File saved to: {orchestrator.output_path}")
        return 0
    else:
        print(format_colored("\n❌ Download failed", Colors.RED))
        return 1


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='SwiftLoad - High-Performance Multithreaded File Downloader',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Download command
    download_parser = subparsers.add_parser(
        'download',
        help='Download a file'
    )
    download_parser.add_argument('url', help='URL to download')
    download_parser.add_argument(
        '-o', '--output',
        help='Output file path'
    )
    download_parser.add_argument(
        '-t', '--threads',
        type=int,
        help='Number of threads (auto-calculated if not specified)'
    )
    download_parser.add_argument(
        '-c', '--checksum',
        help='Expected checksum for verification'
    )
    download_parser.add_argument(
        '--checksum-algo',
        default='sha256',
        choices=['md5', 'sha256'],
        help='Checksum algorithm'
    )
    download_parser.add_argument(
        '--temp-dir',
        help='Temporary directory for chunks'
    )
    download_parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Verbose output'
    )
    
    # Resume command
    resume_parser = subparsers.add_parser(
        'resume',
        help='Resume interrupted download'
    )
    resume_parser.add_argument(
        'state_file',
        help='Path to state file'
    )
    resume_parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Verbose output'
    )
    
    args = parser.parse_args()
    
    if args.command == 'download':
        return download_command(args)
    elif args.command == 'resume':
        return resume_command(args)
    else:
        parser.print_help()
        return 1


if __name__ == '__main__':
    sys.exit(main())

