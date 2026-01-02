# SwiftLoad - Quick Start Guide 🚀

Welcome to SwiftLoad! This guide will get you up and running in 5 minutes.

## 📋 Prerequisites

- Python 3.11 or higher
- pip (Python package installer)
- Docker (optional, for containerized usage)

## 🚀 Installation

```bash
cd swiftload

# Install dependencies
pip install -r requirements.txt

# Make shell scripts executable (if needed)
chmod +x benchmarks/network_sim.sh
```

## ✅ Verify Installation

```bash
# Run tests to verify everything works
python -m pytest tests/ -v

# Should see: 20+ tests PASSED ✓
```

## 📖 Basic Usage

### 1. Download a File

```bash
# Simple download (threads auto-optimized)
python -m swiftload.client.cli download https://speed.hetzner.de/10MB.bin -o test.bin

# Expected output:
# ╔═══════════════════════════════════════════════════════════════╗
# ║                        SWIFTLOAD                              ║
# ╚═══════════════════════════════════════════════════════════════╝
# 
# 📥 Download Progress:
# [████████████████████████████████████] 100%
# Speed: 5.2 MB/s | Time: 1.9s | Threads: 4/4
# ✓ Download completed successfully!
```

### 2. Specify Thread Count

```bash
# Use 8 threads for faster download
python -m swiftload.client.cli download https://speed.hetzner.de/100MB.bin -o large.bin -t 8
```

### 3. Verify with Checksum

```bash
# Download with SHA256 verification
python -m swiftload.client.cli download \
    https://example.com/file.zip \
    -o file.zip \
    -c YOUR_SHA256_CHECKSUM \
    --checksum-algo sha256
```

## 🧪 Run Examples

### Basic Download
```bash
python examples/basic_download.py
```

### Resume Download (Test Interruption)
```bash
python examples/resume_download.py
# Press Ctrl+C to interrupt
# Then run with --resume flag:
python examples/resume_download.py --resume download_state.json
```

### Batch Download
```bash
python examples/batch_download.py
```

## 📊 Run Benchmarks

Prove the 40%+ performance improvement:

```bash
# Benchmark against different thread counts
python benchmarks/benchmark.py https://speed.hetzner.de/100MB.bin \
    --threads 2,4,8,16 \
    --json results.json

# Or use Makefile:
make benchmark URL=https://speed.hetzner.de/100MB.bin
```

Expected output:
```
======================================================================
BENCHMARK SUMMARY
======================================================================

Method               Time (s)     Speed (MB/s)    Speedup    Improvement
----------------------------------------------------------------------
Sequential           25.34        3.95            1.00x      baseline    
8 threads            14.78        6.77            1.71x      +41.7%      

🎯 TARGET ACHIEVED: 40%+ improvement!
```

## 🐳 Docker Usage

```bash
# Build Docker image
docker-compose build

# Run tests in Docker
docker-compose run --rm test

# Run benchmarks in Docker
docker-compose run --rm benchmark

# Download a file using Docker
docker run --rm -v $(pwd)/downloads:/downloads swiftload:latest \
    python -m swiftload.client.cli download \
    https://speed.hetzner.de/10MB.bin \
    -o /downloads/test.bin
```

## 🛠️ Using Makefile

The Makefile provides convenient commands:

```bash
# Show all available commands
make help

# Install dependencies
make install

# Run tests
make test

# Run benchmarks
make benchmark URL=https://speed.hetzner.de/100MB.bin

# Download a file
make run ARGS='download https://example.com/file.zip -o output.zip'

# Clean build artifacts
make clean

# Build Docker image
make docker-build

# Run tests in Docker
make docker-test
```

## 🎯 Test Your Understanding

Try these challenges to master SwiftLoad:

### Challenge 1: Compare Thread Counts
Download the same file with 2, 4, 8, and 16 threads. Which is fastest?

```bash
for threads in 2 4 8 16; do
    echo "Testing with $threads threads..."
    python -m swiftload.client.cli download \
        https://speed.hetzner.de/100MB.bin \
        -o test_${threads}.bin \
        -t $threads
done
```

### Challenge 2: Test Resume
1. Start a large download
2. Interrupt with Ctrl+C
3. Resume from state file
4. Verify final file is complete

### Challenge 3: Verify Performance
Run the benchmark suite and confirm 40%+ improvement

```bash
make benchmark URL=https://speed.hetzner.de/100MB.bin
```

## 📚 Next Steps

1. **Read the Architecture** - Understand how it works (README.md)
2. **Explore the Code** - Start with `core/orchestrator.py`
3. **Run More Tests** - Try different file sizes and thread counts
4. **Customize** - Add your own features

## 🐛 Troubleshooting

### Tests Failing?
```bash
# Ensure all dependencies installed
pip install -r requirements.txt

# Check Python version (must be 3.11+)
python --version
```

### Import Errors?
```bash
# Add swiftload to PYTHONPATH
export PYTHONPATH=/path/to/swiftload:$PYTHONPATH
```

### Docker Issues?
```bash
# Rebuild image
docker-compose build --no-cache

# Check logs
docker-compose logs
```

## ✅ Success Checklist

- [ ] Installed dependencies successfully
- [ ] All 20+ tests pass
- [ ] Downloaded a file successfully
- [ ] Ran benchmarks (40%+ improvement)
- [ ] Tested resume functionality
- [ ] Built Docker image
- [ ] Understand the architecture

## 🎓 Key Concepts to Understand

1. **HTTP Range Requests** - How parallel downloads work
2. **Thread Safety** - Why locks are needed for file writes
3. **Chunk-based Parallelism** - How file splitting improves speed
4. **Exponential Backoff** - Retry strategy for network errors
5. **State Persistence** - How resume support works

## 📞 Need Help?

- Check the comprehensive README.md
- Review example scripts in `examples/`
- Read the test files to understand behavior
- Check architecture diagram in README.md

## 🎉 You're Ready!

You now have a production-grade multithreaded downloader. Use it to:

- Download large files faster
- Build your FAANG internship portfolio
- Learn advanced concurrency concepts
- Impress in technical interviews

**Happy downloading! 🚀**

