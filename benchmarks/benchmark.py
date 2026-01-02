"""
Benchmarking framework for SwiftLoad.

Compares multithreaded download performance against sequential baseline.
"""

import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import Dict, List
import requests
from swiftload.core.orchestrator import DownloadOrchestrator
from swiftload.core.integrity import IntegrityChecker


logging.basicConfig(
    level=logging.WARNING,  # Suppress info logs during benchmarking
    format='%(message)s'
)


class DownloadBenchmark:
    """Benchmark download performance."""
    
    def __init__(self, url: str, output_dir: Path):
        """
        Initialize benchmark.
        
        Args:
            url: URL to download
            output_dir: Directory for test files
        """
        self.url = url
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def benchmark_sequential(self) -> Dict:
        """
        Benchmark sequential download (baseline).
        
        Returns:
            Dictionary with benchmark results
        """
        print("🔄 Running sequential baseline...")
        
        output_file = self.output_dir / "sequential.bin"
        
        start_time = time.time()
        
        try:
            # Download sequentially (single thread)
            response = requests.get(self.url, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('Content-Length', 0))
            downloaded = 0
            
            with open(output_file, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
            
            elapsed = time.time() - start_time
            
            # Calculate checksum
            checksum = IntegrityChecker.calculate_sha256(output_file)
            
            result = {
                'method': 'sequential',
                'success': True,
                'total_size': total_size,
                'elapsed_time': elapsed,
                'speed_mbps': (total_size / (1024 * 1024)) / elapsed if elapsed > 0 else 0,
                'checksum': checksum
            }
            
            print(f"✓ Sequential: {elapsed:.2f}s, {result['speed_mbps']:.2f} MB/s")
            
            return result
            
        except Exception as e:
            print(f"✗ Sequential failed: {e}")
            return {
                'method': 'sequential',
                'success': False,
                'error': str(e)
            }
    
    def benchmark_parallel(self, num_threads: int) -> Dict:
        """
        Benchmark parallel download with SwiftLoad.
        
        Args:
            num_threads: Number of threads to use
            
        Returns:
            Dictionary with benchmark results
        """
        print(f"🔄 Running parallel ({num_threads} threads)...")
        
        output_file = self.output_dir / f"parallel_{num_threads}.bin"
        temp_dir = self.output_dir / f"temp_{num_threads}"
        
        start_time = time.time()
        
        try:
            orchestrator = DownloadOrchestrator(
                url=self.url,
                output_path=output_file,
                num_threads=num_threads,
                temp_dir=temp_dir
            )
            
            success = orchestrator.download()
            
            elapsed = time.time() - start_time
            
            if not success:
                raise RuntimeError("Download failed")
            
            # Calculate checksum
            checksum = IntegrityChecker.calculate_sha256(output_file)
            total_size = output_file.stat().st_size
            
            result = {
                'method': f'parallel_{num_threads}',
                'num_threads': num_threads,
                'success': True,
                'total_size': total_size,
                'elapsed_time': elapsed,
                'speed_mbps': (total_size / (1024 * 1024)) / elapsed if elapsed > 0 else 0,
                'checksum': checksum
            }
            
            print(f"✓ Parallel ({num_threads} threads): {elapsed:.2f}s, {result['speed_mbps']:.2f} MB/s")
            
            return result
            
        except Exception as e:
            print(f"✗ Parallel ({num_threads} threads) failed: {e}")
            return {
                'method': f'parallel_{num_threads}',
                'num_threads': num_threads,
                'success': False,
                'error': str(e)
            }
    
    def run_benchmark_suite(self, thread_counts: List[int]) -> Dict:
        """
        Run complete benchmark suite.
        
        Args:
            thread_counts: List of thread counts to test
            
        Returns:
            Dictionary with all benchmark results
        """
        print("\n" + "=" * 70)
        print("SwiftLoad Performance Benchmark")
        print("=" * 70)
        print(f"URL: {self.url}")
        print("=" * 70 + "\n")
        
        results = {
            'url': self.url,
            'benchmarks': []
        }
        
        # Run sequential baseline
        sequential_result = self.benchmark_sequential()
        results['benchmarks'].append(sequential_result)
        
        sequential_time = sequential_result.get('elapsed_time', 0)
        
        # Run parallel benchmarks
        for num_threads in thread_counts:
            parallel_result = self.benchmark_parallel(num_threads)
            results['benchmarks'].append(parallel_result)
            
            # Calculate improvement
            if sequential_time > 0 and parallel_result.get('success'):
                parallel_time = parallel_result.get('elapsed_time', 0)
                if parallel_time > 0:
                    speedup = sequential_time / parallel_time
                    improvement = ((sequential_time - parallel_time) / sequential_time) * 100
                    parallel_result['speedup'] = speedup
                    parallel_result['improvement_percent'] = improvement
        
        # Print summary
        self._print_summary(results)
        
        return results
    
    def _print_summary(self, results: Dict):
        """Print benchmark summary."""
        print("\n" + "=" * 70)
        print("BENCHMARK SUMMARY")
        print("=" * 70)
        
        benchmarks = results['benchmarks']
        
        if not benchmarks:
            print("No benchmark results")
            return
        
        # Find sequential baseline
        sequential = next((b for b in benchmarks if b['method'] == 'sequential'), None)
        
        if not sequential or not sequential.get('success'):
            print("Sequential baseline failed, cannot compare")
            return
        
        print(f"\n{'Method':<20} {'Time (s)':<12} {'Speed (MB/s)':<15} {'Speedup':<10} {'Improvement':<12}")
        print("-" * 70)
        
        # Sequential baseline
        print(
            f"{'Sequential':<20} "
            f"{sequential['elapsed_time']:<12.2f} "
            f"{sequential['speed_mbps']:<15.2f} "
            f"{'1.00x':<10} "
            f"{'baseline':<12}"
        )
        
        # Parallel results
        parallel_results = [b for b in benchmarks if b['method'].startswith('parallel_') and b.get('success')]
        
        for result in parallel_results:
            method = f"{result['num_threads']} threads"
            speedup = result.get('speedup', 0)
            improvement = result.get('improvement_percent', 0)
            
            print(
                f"{method:<20} "
                f"{result['elapsed_time']:<12.2f} "
                f"{result['speed_mbps']:<15.2f} "
                f"{speedup:<10.2f}x "
                f"{improvement:>+6.1f}%"
            )
        
        # Best result
        if parallel_results:
            best = max(parallel_results, key=lambda x: x.get('speedup', 0))
            improvement = best.get('improvement_percent', 0)
            
            print("\n" + "=" * 70)
            print(f"BEST RESULT: {best['num_threads']} threads")
            print(f"Performance Gain: {improvement:+.1f}% faster than sequential")
            print(f"Speedup: {best.get('speedup', 0):.2f}x")
            print("=" * 70 + "\n")
            
            # Check if we met the 40% improvement target
            if improvement >= 40:
                print("🎯 TARGET ACHIEVED: 40%+ improvement!")
            else:
                print(f"⚠️  Target not met: {improvement:.1f}% < 40% target")
        
        print()


def main():
    """Main benchmark entry point."""
    parser = argparse.ArgumentParser(
        description='Benchmark SwiftLoad performance'
    )
    parser.add_argument(
        'url',
        help='URL to download for benchmarking'
    )
    parser.add_argument(
        '--threads',
        default='2,4,8,16',
        help='Comma-separated list of thread counts to test (default: 2,4,8,16)'
    )
    parser.add_argument(
        '--output',
        default='./benchmark_results',
        help='Output directory for test files'
    )
    parser.add_argument(
        '--json',
        help='Save results as JSON to specified file'
    )
    
    args = parser.parse_args()
    
    # Parse thread counts
    thread_counts = [int(x.strip()) for x in args.threads.split(',')]
    
    # Run benchmark
    benchmark = DownloadBenchmark(args.url, Path(args.output))
    results = benchmark.run_benchmark_suite(thread_counts)
    
    # Save JSON if requested
    if args.json:
        with open(args.json, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"Results saved to: {args.json}")
    
    return 0


if __name__ == '__main__':
    sys.exit(main())

