#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/python -m pip install -r desktop-requirements.txt
.venv/bin/python -m playwright install chromium
exec .venv/bin/python desktop.py
