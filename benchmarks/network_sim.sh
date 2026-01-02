#!/bin/bash
# Network simulation script for testing SwiftLoad under different conditions
# Requires root/sudo for tc (traffic control) commands on Linux

set -e

print_usage() {
    cat << EOF
Network Simulation for SwiftLoad Benchmarking

Usage: $0 [COMMAND] [OPTIONS]

Commands:
    slow        Simulate slow network (1 Mbps, 100ms latency)
    medium      Simulate medium network (10 Mbps, 50ms latency)
    fast        Simulate fast network (100 Mbps, 10ms latency)
    lossy       Simulate lossy network (10% packet loss)
    reset       Remove all network limitations
    status      Show current network settings

Examples:
    $0 slow         # Apply slow network simulation
    $0 reset        # Remove all limitations
    $0 lossy        # Simulate packet loss

Note: This script requires sudo/root privileges on Linux.
      On macOS, some features may not be available.
EOF
}

check_platform() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        PLATFORM="linux"
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        PLATFORM="macos"
        echo "⚠️  Network simulation has limited support on macOS"
    else
        echo "❌ Unsupported platform: $OSTYPE"
        exit 1
    fi
}

apply_linux_slow() {
    echo "🐌 Applying slow network simulation (1 Mbps, 100ms latency)..."
    sudo tc qdisc add dev eth0 root handle 1: htb default 12
    sudo tc class add dev eth0 parent 1:1 classid 1:12 htb rate 1mbit ceil 1mbit
    sudo tc qdisc add dev eth0 parent 1:12 handle 10: netem delay 100ms
    echo "✓ Slow network applied"
}

apply_linux_medium() {
    echo "🚶 Applying medium network simulation (10 Mbps, 50ms latency)..."
    sudo tc qdisc add dev eth0 root handle 1: htb default 12
    sudo tc class add dev eth0 parent 1:1 classid 1:12 htb rate 10mbit ceil 10mbit
    sudo tc qdisc add dev eth0 parent 1:12 handle 10: netem delay 50ms
    echo "✓ Medium network applied"
}

apply_linux_fast() {
    echo "🚀 Applying fast network simulation (100 Mbps, 10ms latency)..."
    sudo tc qdisc add dev eth0 root handle 1: htb default 12
    sudo tc class add dev eth0 parent 1:1 classid 1:12 htb rate 100mbit ceil 100mbit
    sudo tc qdisc add dev eth0 parent 1:12 handle 10: netem delay 10ms
    echo "✓ Fast network applied"
}

apply_linux_lossy() {
    echo "📉 Applying lossy network simulation (10% packet loss)..."
    sudo tc qdisc add dev eth0 root netem loss 10%
    echo "✓ Lossy network applied"
}

reset_linux() {
    echo "🔄 Resetting network simulation..."
    sudo tc qdisc del dev eth0 root 2>/dev/null || true
    echo "✓ Network simulation reset"
}

show_status_linux() {
    echo "Current network settings:"
    sudo tc qdisc show dev eth0 || echo "No limitations applied"
}

# Main command handling
check_platform

case "${1:-}" in
    slow)
        if [ "$PLATFORM" = "linux" ]; then
            apply_linux_slow
        else
            echo "❌ Slow network simulation not supported on macOS"
            exit 1
        fi
        ;;
    medium)
        if [ "$PLATFORM" = "linux" ]; then
            apply_linux_medium
        else
            echo "❌ Medium network simulation not supported on macOS"
            exit 1
        fi
        ;;
    fast)
        if [ "$PLATFORM" = "linux" ]; then
            apply_linux_fast
        else
            echo "❌ Fast network simulation not supported on macOS"
            exit 1
        fi
        ;;
    lossy)
        if [ "$PLATFORM" = "linux" ]; then
            apply_linux_lossy
        else
            echo "❌ Lossy network simulation not supported on macOS"
            exit 1
        fi
        ;;
    reset)
        if [ "$PLATFORM" = "linux" ]; then
            reset_linux
        else
            echo "Nothing to reset on macOS"
        fi
        ;;
    status)
        if [ "$PLATFORM" = "linux" ]; then
            show_status_linux
        else
            echo "Status check not available on macOS"
        fi
        ;;
    *)
        print_usage
        exit 1
        ;;
esac

