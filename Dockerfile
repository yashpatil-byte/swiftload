# SwiftLoad Dockerfile
# Multi-stage build for minimal production image

FROM python:3.11-slim as builder

WORKDIR /build

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Production stage
FROM python:3.11-slim

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /root/.local /root/.local

# Copy application code
COPY swiftload/ ./swiftload/
COPY examples/ ./examples/
COPY benchmarks/ ./benchmarks/

# Make sure scripts are executable
RUN chmod +x benchmarks/*.sh 2>/dev/null || true

# Set Python path
ENV PYTHONPATH=/app
ENV PATH=/root/.local/bin:$PATH

# Create directories
RUN mkdir -p /downloads /temp

# Default command
CMD ["python", "-m", "swiftload.client.cli", "--help"]

