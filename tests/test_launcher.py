import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import credentials

ROOT = Path(__file__).resolve().parents[1]


class LauncherTests(unittest.TestCase):
    def run_launcher(self, env_key='', saved_key=''):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copy(ROOT/'Start.command', root/'Start.command')
            # Fake Keychain result without calling the real OS credential store.
            (root/'credentials.py').write_text("import os\ndef read_keychain():\n    return os.environ.get('FIXTURE_KEY', ''), ''\n")
            venv = root/'.venv'
            (venv/'bin').mkdir(parents=True)
            (venv/'chromium-installed').touch()
            python = venv/'bin'/'python'
            python.write_text('#!/bin/bash\nif [ "$1" = "-c" ]; then exit 0; fi\nprintf "%s\\n" "$WARDROBE_LAUNCH_KEY_SOURCE" > launched\n[ -n "$OPENAI_API_KEY" ]\n')
            python.chmod(0o755)
            env = dict(os.environ, OPENAI_API_KEY=env_key, FIXTURE_KEY=saved_key)
            result = subprocess.run(['/bin/bash', '-x', str(root/'Start.command')], env=env, capture_output=True, text=True, timeout=15)
            marker = root/'launched'
            return result, marker.read_text().strip() if marker.exists() else None

    def test_no_key_stops(self):
        result, source = self.run_launcher('   ')
        self.assertNotEqual(result.returncode, 0)
        self.assertIsNone(source)
        self.assertIn('no OpenAI API key found', result.stderr)

    def test_keychain_launch(self):
        result, source = self.run_launcher(saved_key='fixture-secret-1234')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(source, 'macOS Keychain')
        self.assertNotIn('fixture-secret-1234', result.stdout + result.stderr)

    def test_environment_priority(self):
        result, source = self.run_launcher('fixture-env-5678', 'fixture-secret-1234')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(source, 'Environment')
        self.assertNotIn('fixture-env-5678', result.stdout + result.stderr)

    def test_preloaded_keychain_source(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY':'fixture-key-1234','WARDROBE_LAUNCH_KEY_SOURCE':'macOS Keychain'}):
            self.assertEqual(credentials.startup_key(), ('fixture-key-1234','macOS Keychain',''))


if __name__ == '__main__':
    unittest.main()
