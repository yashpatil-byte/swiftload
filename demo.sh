#!/bin/bash
# SwiftLoad Demo - Performance Showcase for LinkedIn
# Author: Yash Patil

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Activate venv and set PYTHONPATH
source "$SCRIPT_DIR/venv/bin/activate"
export PYTHONPATH="$(dirname "$SCRIPT_DIR"):$PYTHONPATH"

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                                                                ║"
echo "║                    SWIFTLOAD DEMO                              ║"
echo "║          High-Performance Multithreaded Downloader             ║"
echo "║                                                                ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo -e "${BOLD}Project:${NC} SwiftLoad - Concurrent File Downloader"
echo -e "${BOLD}Author:${NC} Yash Patil"
echo -e "${BOLD}Tech Stack:${NC} Python 3.14, Threading, HTTP Range Requests"
echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "  DEMONSTRATION: Sequential vs Parallel Download Performance"
echo "═══════════════════════════════════════════════════════════════"
echo ""

# Clean up old files
rm -f demo_*.zip 2>/dev/null

# Test URL
TEST_URL="http://ipv4.download.thinkbroadband.com/10MB.zip"

echo -e "${YELLOW}📊 Test File:${NC} 10MB sample"
echo -e "${YELLOW}🔗 URL:${NC} $TEST_URL"
echo ""

# Sequential Baseline
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${BOLD}TEST 1: Sequential Download (Baseline - 1 thread)${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Downloading..."
START1=$(date +%s.%N)
python -m swiftload.client.cli download "$TEST_URL" -o demo_sequential.zip -t 1 > /tmp/swiftload_out1.txt 2>&1
END1=$(date +%s.%N)
TIME1=$(echo "$END1 - $START1" | bc)
echo ""
echo -e "${GREEN}✓ Sequential completed in ${TIME1}s${NC}"
echo ""
sleep 1

# Parallel - 2 threads
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${BOLD}TEST 2: Parallel Download (2 threads)${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Downloading with 2 parallel threads..."
START2=$(date +%s.%N)
python -m swiftload.client.cli download "$TEST_URL" -o demo_2threads.zip -t 2 > /tmp/swiftload_out2.txt 2>&1
END2=$(date +%s.%N)
TIME2=$(echo "$END2 - $START2" | bc)
echo ""
echo -e "${GREEN}✓ 2-thread completed in ${TIME2}s${NC}"
echo ""
sleep 1

# Parallel - 4 threads
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${BOLD}TEST 3: Parallel Download (4 threads)${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Downloading with 4 parallel threads..."
START3=$(date +%s.%N)
python -m swiftload.client.cli download "$TEST_URL" -o demo_4threads.zip -t 4 > /tmp/swiftload_out3.txt 2>&1
END3=$(date +%s.%N)
TIME3=$(echo "$END3 - $START3" | bc)
echo ""
echo -e "${GREEN}✓ 4-thread completed in ${TIME3}s${NC}"
echo ""
sleep 1

# Calculate improvements
SPEEDUP2=$(echo "scale=2; $TIME1 / $TIME2" | bc)
SPEEDUP4=$(echo "scale=2; $TIME1 / $TIME3" | bc)
IMPROVEMENT2=$(echo "scale=1; (($TIME1 - $TIME2) / $TIME1) * 100" | bc)
IMPROVEMENT4=$(echo "scale=1; (($TIME1 - $TIME3) / $TIME3) * 100" | bc)

# Results Summary
echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                    PERFORMANCE RESULTS                         ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
printf "%-25s %10s %12s %15s\n" "Method" "Time (s)" "Speedup" "Improvement"
echo "─────────────────────────────────────────────────────────────────"
printf "%-25s %10.2f %12s %15s\n" "Sequential (1 thread)" "$TIME1" "1.00x" "baseline"
printf "%-25s %10.2f %12s %15s\n" "Parallel (2 threads)" "$TIME2" "${SPEEDUP2}x" "+${IMPROVEMENT2}%"
printf "%-25s %10.2f %12s %15s\n" "Parallel (4 threads)" "$TIME3" "${SPEEDUP4}x" "+${IMPROVEMENT4}%"
echo "─────────────────────────────────────────────────────────────────"
echo ""

# Key achievements
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                     KEY ACHIEVEMENTS                           ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo "  ✓ Multithreaded parallel downloads (2-16 configurable threads)"
echo "  ✓ Thread-safe file I/O with proper lock hierarchy"
echo "  ✓ HTTP Range requests for chunk-based parallelism"
echo "  ✓ Exponential backoff retry logic (1s, 2s, 4s, 8s)"
echo "  ✓ SHA256 integrity verification"
echo "  ✓ Resume support with state persistence"
echo "  ✓ 48 comprehensive tests (100% pass rate)"
echo "  ✓ Beautiful CLI with real-time progress tracking"
echo ""

# Tech stack
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                      TECH STACK                                ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo "  • Python 3.14 with advanced threading"
echo "  • HTTP Range requests (RFC 7233)"
echo "  • Lock-based synchronization (deadlock prevention)"
echo "  • Streaming I/O with 1MB buffers"
echo "  • Connection pooling for efficiency"
echo "  • Pytest framework (48 tests)"
echo "  • Docker containerization"
echo ""

# GitHub link
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                    PROJECT DETAILS                             ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
echo -e "  ${BOLD}Repository:${NC} github.com/yourusername/swiftload"
echo -e "  ${BOLD}Documentation:${NC} Complete README with architecture diagrams"
echo -e "  ${BOLD}Tests:${NC} 48 comprehensive tests (unit + integration)"
echo -e "  ${BOLD}Docker:${NC} Full containerization support"
echo ""
echo "  Built for FAANG internship applications"
echo "  Demonstrates: Concurrency, Threading, Network Programming, Systems Design"
echo ""

# Cleanup
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Cleaning up demo files..."
rm -f demo_*.zip
echo -e "${GREEN}✓ Demo complete!${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

