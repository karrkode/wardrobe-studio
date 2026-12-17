#!/bin/bash
# Never trace credential handling, even when invoked with bash -x.
set +x
cd "$(dirname "$0")" || exit 1
command -v python3 >/dev/null || { echo 'Install Python 3.9 or newer.'; exit 1; }
# Resolve the key before installing anything or starting the server.
if [[ -n "${OPENAI_API_KEY//[[:space:]]/}" ]]; then
  launch_key="$OPENAI_API_KEY"
  launch_source='Environment'
else
  if ! launch_key="$(python3 -c 'from credentials import read_keychain; import sys; key, message = read_keychain(); sys.stdout.write(key); sys.exit(0 if key else 1)')" || [[ -z "${launch_key//[[:space:]]/}" ]]; then
    printf '%s\n' 'Wardrobe Studio did not start: no OpenAI API key found.' 'Unlock Keychain and check the generic password WardrobeStudio-OpenAI (account: your macOS username), or set OPENAI_API_KEY.' 'No server was started.' >&2
    exit 1
  fi
  launch_source='macOS Keychain'
fi
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv || exit 1; fi
if ! .venv/bin/python -c 'import PIL, playwright' 2>/dev/null; then
  .venv/bin/python -m pip install -r requirements.txt || exit 1
fi
if [ ! -f .venv/chromium-installed ]; then
  .venv/bin/python -m playwright install chromium && touch .venv/chromium-installed || echo 'Browser installation failed; direct retailer lookup still works.'
fi
OPENAI_API_KEY="$launch_key" WARDROBE_LAUNCH_KEY_SOURCE="$launch_source" exec .venv/bin/python app.py
