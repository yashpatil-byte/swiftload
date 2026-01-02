.PHONY: help build test benchmark clean install run docker-build docker-test docker-benchmark venv

# Python virtual environment
VENV = venv
PYTHON = $(VENV)/bin/python
PIP = $(VENV)/bin/pip
PYTEST = $(VENV)/bin/pytest

# Default target
help:
	@echo "SwiftLoad - High-Performance Multithreaded File Downloader"
	@echo ""
	@echo "Available targets:"
	@echo "  make venv            - Create virtual environment"
	@echo "  make install         - Install dependencies (creates venv if needed)"
	@echo "  make test            - Run test suite"
	@echo "  make benchmark       - Run performance benchmarks"
	@echo "  make docker-build    - Build Docker image"
	@echo "  make docker-test     - Run tests in Docker"
	@echo "  make docker-benchmark - Run benchmarks in Docker"
	@echo "  make run             - Run CLI (use ARGS='download URL' to specify command)"
	@echo "  make clean           - Clean build artifacts and temp files"
	@echo ""
	@echo "Examples:"
	@echo "  make install         - First time setup"
	@echo "  make run ARGS='download https://example.com/file.zip -o output.zip'"
	@echo "  make benchmark URL=https://speed.hetzner.de/100MB.bin"

# Create virtual environment
venv:
	python3 -m venv $(VENV)
	@echo "✓ Virtual environment created"
	@echo "To activate: source $(VENV)/bin/activate"

# Install dependencies
install: venv
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	$(PIP) install -e .
	@echo ""
	@echo "✓ Installation complete!"
	@echo "To use SwiftLoad, activate the virtual environment:"
	@echo "  source $(VENV)/bin/activate"

# Run tests
test:
	@if [ ! -d "$(VENV)" ]; then echo "Run 'make install' first"; exit 1; fi
	$(PYTHON) -m pytest tests/ -v --cov=swiftload --cov-report=term-missing

# Run benchmarks
benchmark:
	@if [ ! -d "$(VENV)" ]; then echo "Run 'make install' first"; exit 1; fi
	@if [ -z "$(URL)" ]; then \
		echo "Error: URL not specified. Use: make benchmark URL=https://example.com/file"; \
		exit 1; \
	fi
	$(PYTHON) benchmarks/benchmark.py $(URL) --threads 2,4,8,16 --json benchmark_results.json

# Run CLI
run:
	@if [ ! -d "$(VENV)" ]; then echo "Run 'make install' first"; exit 1; fi
	$(PYTHON) -m swiftload.client.cli $(ARGS)

# Docker build
docker-build:
	docker-compose build swiftload

# Docker test
docker-test:
	docker-compose run --rm test

# Docker benchmark
docker-benchmark:
	docker-compose run --rm benchmark

# Clean artifacts
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type f -name ".coverage" -delete 2>/dev/null || true
	rm -rf build/ dist/ .eggs/ htmlcov/ 2>/dev/null || true
	rm -rf .swiftload_temp/ downloads/ benchmark_results/ 2>/dev/null || true
	@echo "✓ Cleaned build artifacts"

# Clean everything including venv
clean-all: clean
	rm -rf $(VENV)
	@echo "✓ Removed virtual environment"

# Format code (requires black)
format:
	@command -v black >/dev/null 2>&1 || { echo "black not installed. Run: pip install black"; exit 1; }
	black swiftload/ tests/ examples/ benchmarks/

# Type check (requires mypy)
typecheck:
	@command -v mypy >/dev/null 2>&1 || { echo "mypy not installed. Run: pip install mypy"; exit 1; }
	mypy swiftload/

# Run example - basic download
example-basic:
	@if [ ! -d "$(VENV)" ]; then echo "Run 'make install' first"; exit 1; fi
	$(PYTHON) examples/basic_download.py

# Run example - resume download
example-resume:
	@if [ ! -d "$(VENV)" ]; then echo "Run 'make install' first"; exit 1; fi
	$(PYTHON) examples/resume_download.py

# Run example - batch download
example-batch:
	@if [ ! -d "$(VENV)" ]; then echo "Run 'make install' first"; exit 1; fi
	$(PYTHON) examples/batch_download.py

