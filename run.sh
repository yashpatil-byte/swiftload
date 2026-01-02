#!/bin/bash
# SwiftLoad run script

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Activate venv
source "$SCRIPT_DIR/venv/bin/activate"

# Set PYTHONPATH to parent directory
export PYTHONPATH="$(dirname "$SCRIPT_DIR"):$PYTHONPATH"

# Run swiftload CLI with all arguments
python -m swiftload.client.cli "$@"

