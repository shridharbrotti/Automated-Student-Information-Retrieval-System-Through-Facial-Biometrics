#!/bin/bash
# ============================================================
#  run.sh
#  Run once to install dependencies and launch ASIRS.
#  No virtual environment required.
#
#  Usage:
#    chmod +x run.sh
#    ./run.sh
# ============================================================

set -e

echo ""
echo "==> Installing system packages (Ubuntu/Debian) ..."
if command -v apt-get &>/dev/null; then
    sudo apt-get install -y build-essential cmake python3-pip python3-tk \
         libopenblas-dev liblapack-dev libx11-dev libgtk-3-dev
fi

# macOS: install cmake via brew if missing
if command -v brew &>/dev/null && ! command -v cmake &>/dev/null; then
    echo "==> Installing cmake via Homebrew ..."
    brew install cmake
fi

echo ""
echo "==> Upgrading pip ..."
pip3 install --upgrade pip setuptools wheel

echo ""
echo "==> Installing dlib (compiles from source — ~5 min) ..."
pip3 install dlib

echo ""
echo "==> Installing remaining packages ..."
pip3 install opencv-python face-recognition Pillow numpy

echo ""
echo "==> Initialising database ..."
python3 create_db.py

echo ""
echo "==> Launching ASIRS ..."
python3 main.py
