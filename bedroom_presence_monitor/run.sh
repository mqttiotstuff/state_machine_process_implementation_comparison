#!/bin/bash
# Run script for bedroom_presence_monitor state machine
# This script activates the virtual environment and runs the state machine

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Virtual environment not found. Running setup.sh first..."
    ./setup.sh
fi

# Activate virtual environment
source .venv/bin/activate

# Run the state machine
echo "Starting bedroom_presence_monitor state machine..."
python main.py --broker 192.168.4.16 --port 1883 --username sys --password xxxxxx
