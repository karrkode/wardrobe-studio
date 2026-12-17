import os
import subprocess
import unittest
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError
import credentials as c

class CredentialsTests(unittest.TestCase):
    def test_masking(self):
        status = c.key_status('test-secret-AB12', 'macOS Keychain')
        self.assertTrue(status['hasKey'])
        self.assertEqual(status['keyLast4'], 'AB12')
        self.assertNotIn('test-secret', str(status))
        self.assertEqual(c.key_status('abc')['keyLast4'], '')
        self.assertFalse(c.key_status('')['hasKey'])
    def test_environment_priority(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test-env-1234'}), patch.object(c,'read_keychain') as read:
            self.assertEqual(c.startup_key(), ('test-env-1234','Environment',''))
            read.assert_not_called()
    def test_keychain_lookup(self):
        with patch.object(c.sys,'platform','darwin'), patch.dict(os.environ, {'USER':'tester','OPENAI_API_KEY':''}), patch.object(c.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'test-key-5678\n','')) as run:
            self.assertEqual(c.startup_key(), ('test-key-5678','macOS Keychain',''))
            self.assertIn('WardrobeStudio-OpenAI',run.call_args.args[0])
            self.assertNotIn('test-key-5678',str(run.call_args))
    def test_missing_keychain(self):
        with patch.object(c.sys,'platform','darwin'), patch.object(c.subprocess,'run',return_value=subprocess.CompletedProcess([],44,'','private diagnostic')):
            key, message = c.read_keychain()
            self.assertEqual(key,''); self.assertNotIn('private diagnostic',message)
    def test_verify(self):
        response=MagicMock(); response.__enter__.return_value.status=200
        with patch.object(c,'urlopen',return_value=response):
            self.assertEqual(c.verify_key('test-key-5678'),'Verified: model-list access')
        with patch.object(c,'urlopen',side_effect=HTTPError('https://api.openai.com/v1/models',401,'secret error',{},None)):
            self.assertEqual(c.verify_key('test-key-5678'),'Authentication failed (401)')

if __name__=='__main__': unittest.main()
