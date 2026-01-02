#!/bin/bash
# SwiftLoad Quick Demo - Fast showcase

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
source "$SCRIPT_DIR/venv/bin/activate"
export PYTHONPATH="$(dirname "$SCRIPT_DIR"):$PYTHONPATH"

GREEN='\033[0;32m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m'

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║              SWIFTLOAD - QUICK PERFORMANCE DEMO                ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

TEST_URL="http://ipv4.download.thinkbroadband.com/5MB.zip"
rm -f quick_*.zip 2>/dev/null

echo -e "${BOLD}Comparing Sequential vs Parallel (5MB file)${NC}"
echo ""

# Sequential
echo "⏳ Test 1/2: Sequential (1 thread)..."
START1=$(date +%s.%N)
./run.sh download "$TEST_URL" -o quick_seq.zip -t 1 > /dev/null 2>&1
END1=$(date +%s.%N)
TIME1=$(echo "$END1 - $START1" | bc)
echo -e "${GREEN}   ✓ Completed in ${TIME1}s${NC}"
echo ""

# Parallel
echo "⚡ Test 2/2: Parallel (4 threads)..."
START2=$(date +%s.%N)
./run.sh download "$TEST_URL" -o quick_par.zip -t 4 > /dev/null 2>&1
END2=$(date +%s.%N)
TIME2=$(echo "$END2 - $START2" | bc)
echo -e "${GREEN}   ✓ Completed in ${TIME2}s${NC}"
echo ""

# Results
SPEEDUP=$(echo "scale=2; $TIME1 / $TIME2" | bc)
IMPROVEMENT=$(echo "scale=1; (($TIME1 - $TIME2) / $TIME1) * 100" | bc)

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                         RESULTS                                ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""
printf "  Sequential (1 thread):  %.2fs\n" "$TIME1"
printf "  Parallel (4 threads):   %.2fs\n" "$TIME2"
echo ""
printf "  ${GREEN}⚡ Speedup: ${SPEEDUP}x${NC}\n"
printf "  ${GREEN}📈 Improvement: +${IMPROVEMENT}%%${NC}\n"
echo ""

rm -f quick_*.zip
echo -e "${BLUE}Demo complete!${NC}"
echo ""

