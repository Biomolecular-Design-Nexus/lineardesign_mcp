#!/bin/bash
# Quick setup script for LinearDesign MCP
# mRNA optimization using LinearDesign

set -e
cd "$(dirname "$0")"

echo "Setting up LinearDesign MCP..."

# Create conda/mamba environment with Python 3.10
(command -v mamba >/dev/null 2>&1 && mamba create -p ./env python=3.10 -y) || \
(command -v conda >/dev/null 2>&1 && conda create -p ./env python=3.10 -y) || \
(echo "Warning: Neither mamba nor conda found, creating venv instead" && python3 -m venv ./env)

# Install MCP dependencies (declared in requirements.txt) and the test runner
./env/bin/pip install --ignore-installed -r requirements.txt
./env/bin/pip install pytest

echo "Setup complete for LinearDesign MCP!"
echo "To activate: conda activate ./env"
echo
echo "NOTE: this only prepares the Python environment. The upstream algorithm"
echo "still needs:"
echo "  - python2 + gflags + six, and repo/LinearDesign/lineardesign (wrapper)"
echo "  - repo/LinearDesign/bin/LinearDesign_2D (built from the vendor source)"
