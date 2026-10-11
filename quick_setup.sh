#!/bin/bash
# Quick setup script for LinearDesign MCP
# mRNA optimization using LinearDesign

set -e
cd "$(dirname "$0")"

echo "Setting up LinearDesign MCP..."

# Create the conda/mamba environment with Python 3.10, unless one is already
# there (re-running must not overlay a venv on an existing conda env) -- BUG-CP
if [ -x ./env/bin/python ]; then
    echo "Existing environment found at ./env -- skipping creation"
else
    (command -v mamba >/dev/null 2>&1 && mamba create -p ./env python=3.10 -y) || \
    (command -v conda >/dev/null 2>&1 && conda create -p ./env python=3.10 -y) || \
    (echo "Warning: Neither mamba nor conda found, creating venv instead" && python3 -m venv ./env)
fi

# Install MCP dependencies (declared in requirements.txt) and the test runner
./env/bin/pip install --ignore-installed -r requirements.txt
./env/bin/pip install pytest

echo "Setup complete for LinearDesign MCP!"
if [ -d ./env/conda-meta ]; then
    echo "To activate: conda activate ./env"
elif [ -f ./env/pyvenv.cfg ]; then
    echo "To activate: source ./env/bin/activate"
else
    echo "To activate: activate ./env with your Python environment tool"
fi
echo
echo "NOTE: this only prepares the Python environment. The upstream algorithm"
echo "still needs:"
echo "  - python2 + gflags + six, and repo/LinearDesign/lineardesign (wrapper)"
echo "  - repo/LinearDesign/bin/LinearDesign_2D (built from the vendor source)"
