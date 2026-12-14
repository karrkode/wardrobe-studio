#!/bin/bash
cd "$(dirname "$0")" || exit 1
command -v python3 >/dev/null || { echo 'Install Python 3.9 or newer.'; exit 1; }
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv || exit 1; fi
if ! .venv/bin/python -c 'import PIL, playwright' 2>/dev/null; then
  .venv/bin/python -m pip install -r requirements.txt || exit 1
fi
if [ ! -f .venv/chromium-installed ]; then
  .venv/bin/python -m playwright install chromium && touch .venv/chromium-installed || echo 'Browser installation failed; direct retailer lookup still works.'
fi
exec .venv/bin/python app.py
