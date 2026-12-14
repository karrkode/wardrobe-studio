"""Local credentials: only a masked status leaves the server."""
import getpass
import os
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen

SERVICE = 'WardrobeStudio-OpenAI'


def read_keychain():
    if sys.platform != 'darwin':
        return '', 'Keychain is available only on macOS.'
    try:
        result = subprocess.run(['/usr/bin/security', 'find-generic-password', '-a', os.environ.get('USER') or getpass.getuser(), '-s', SERVICE, '-w'], capture_output=True, text=True, timeout=20, check=False)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip(), ''
        return '', 'Keychain entry not found or access denied. Check Keychain Access for WardrobeStudio-OpenAI.'
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return '', 'Unable to read macOS Keychain. Unlock it and retry.'


def startup_key():
    key = os.environ.get('OPENAI_API_KEY', '').strip()
    if key:
        return key, ('macOS Keychain' if os.environ.get('WARDROBE_LAUNCH_KEY_SOURCE') == 'macOS Keychain' else 'Environment'), ''
    key, message = read_keychain()
    return key, 'macOS Keychain' if key else '', message


def key_status(key, source='', message='', verification='Not tested'):
    return {'hasKey': bool(key), 'keyLast4': key[-4:] if len(key) > 4 else '', 'keySource': source if key else '', 'keyMessage': message, 'keyVerification': verification if key else 'Not configured'}


def verify_key(key):
    if not key:
        return 'Not configured'
    try:
        request = Request('https://api.openai.com/v1/models', headers={'Authorization': 'Bearer ' + key})
        with urlopen(request, timeout=12) as response:
            return 'Verified: model-list access' if response.status == 200 else 'Verification unsuccessful'
    except HTTPError as error:
        if error.code == 401:
            return 'Authentication failed (401)'
        if error.code == 403:
            return 'Model-list access denied (403); key may be restricted'
        return 'Verification unsuccessful (HTTP %s)' % error.code
    except (OSError, ValueError):
        return 'Verification unavailable; check your connection'
