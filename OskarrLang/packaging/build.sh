#!/usr/bin/env sh
# Build a standalone binary on macOS or Linux: dist/oskarr
set -e
cd "$(dirname "$0")/.."
python3 -m venv .venv-build
. .venv-build/bin/activate
pip install --upgrade pip pyinstaller
python -c "import tkinter" || { echo "Install tkinter first (see README)."; exit 1; }
pyinstaller --clean --noconfirm --onefile --console --name oskarr oskarr_launcher.py
./dist/oskarr --version
