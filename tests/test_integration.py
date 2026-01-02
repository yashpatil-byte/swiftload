"""Integration tests for SwiftLoad."""

import tempfile
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler
import threading
import pytest
from swiftload.core.orchestrator import DownloadOrchestrator
from swiftload.core.integrity import IntegrityChecker


# Test HTTP server for integration tests
class TestHTTPHandler(SimpleHTTPRequestHandler):
    """Simple HTTP handler for testing."""
    
    def do_HEAD(self):
        """Handle HEAD request."""
        self.send_response(200)
        self.send_header('Content-Length', str(len(self.server.test_data)))
        self.send_header('Accept-Ranges', 'bytes')
        self.end_headers()
    
    def do_GET(self):
        """Handle GET request."""
        # Parse Range header if present
        range_header = self.headers.get('Range')
        data = self.server.test_data
        
        if range_header:
            # Parse range (simple implementation)
            range_str = range_header.replace('bytes=', '')
            start, end = range_str.split('-')
            start = int(start)
            end = int(end) if end else len(data) - 1
            
            data = data[start:end + 1]
            
            self.send_response(206)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Content-Range', f'bytes {start}-{end}/{len(self.server.test_data)}')
        else:
            self.send_response(200)
            self.send_header('Content-Length', str(len(data)))
        
        self.send_header('Content-Type', 'application/octet-stream')
        self.end_headers()
        self.wfile.write(data)
    
    def log_message(self, format, *args):
        """Suppress log messages."""
        pass


def create_test_server(test_data: bytes, port: int = 0):
    """Create test HTTP server."""
    server = HTTPServer(('localhost', port), TestHTTPHandler)
    server.test_data = test_data
    return server


@pytest.fixture
def test_server():
    """Fixture for test HTTP server."""
    # Create test data (10KB)
    test_data = b"A" * 10240
    
    server = create_test_server(test_data)
    
    # Start server in background thread
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    
    yield server
    
    server.shutdown()


def test_basic_download(test_server):
    """Test basic download functionality."""
    url = f"http://localhost:{test_server.server_port}/testfile"
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_file = Path(tmpdir) / "downloaded.bin"
        
        orchestrator = DownloadOrchestrator(
            url=url,
            output_path=output_file,
            num_threads=2,
            temp_dir=Path(tmpdir) / "temp"
        )
        
        success = orchestrator.download()
        
        assert success
        assert output_file.exists()
        assert output_file.read_bytes() == test_server.test_data


def test_multithreaded_download(test_server):
    """Test download with multiple threads."""
    url = f"http://localhost:{test_server.server_port}/testfile"
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_file = Path(tmpdir) / "downloaded.bin"
        
        orchestrator = DownloadOrchestrator(
            url=url,
            output_path=output_file,
            num_threads=4,
            temp_dir=Path(tmpdir) / "temp"
        )
        
        success = orchestrator.download()
        
        assert success
        assert output_file.exists()
        assert output_file.stat().st_size == len(test_server.test_data)


def test_download_with_checksum_verification(test_server):
    """Test download with checksum verification."""
    url = f"http://localhost:{test_server.server_port}/testfile"
    
    # Calculate expected checksum
    with tempfile.NamedTemporaryFile() as f:
        f.write(test_server.test_data)
        f.flush()
        expected_checksum = IntegrityChecker.calculate_sha256(Path(f.name))
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_file = Path(tmpdir) / "downloaded.bin"
        
        orchestrator = DownloadOrchestrator(
            url=url,
            output_path=output_file,
            num_threads=2,
            temp_dir=Path(tmpdir) / "temp",
            expected_checksum=expected_checksum,
            checksum_algorithm="sha256"
        )
        
        success = orchestrator.download()
        
        assert success
        assert output_file.exists()


def test_single_thread_download(test_server):
    """Test download with single thread."""
    url = f"http://localhost:{test_server.server_port}/testfile"
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_file = Path(tmpdir) / "downloaded.bin"
        
        orchestrator = DownloadOrchestrator(
            url=url,
            output_path=output_file,
            num_threads=1,
            temp_dir=Path(tmpdir) / "temp"
        )
        
        success = orchestrator.download()
        
        assert success
        assert output_file.exists()
        assert output_file.read_bytes() == test_server.test_data


def test_optimal_thread_calculation():
    """Test optimal thread count calculation."""
    with tempfile.TemporaryDirectory() as tmpdir:
        orchestrator = DownloadOrchestrator(
            url="http://example.com/file",
            output_path=Path(tmpdir) / "output"
        )
        
        # Small file
        assert orchestrator._calculate_optimal_threads(5 * 1024 * 1024) == 2
        
        # Medium file
        assert orchestrator._calculate_optimal_threads(50 * 1024 * 1024) == 4
        
        # Large file
        assert orchestrator._calculate_optimal_threads(200 * 1024 * 1024) == 8
        
        # Huge file
        assert orchestrator._calculate_optimal_threads(600 * 1024 * 1024) == 16

