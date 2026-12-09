import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from devkit_client import macos_file_browser


class MacOSFileBrowserTests(unittest.TestCase):
    machine = SimpleNamespace(login='deck', address='steamdeck.local')
    destination = 'sftp://deck@steamdeck.local'

    def setUp(self):
        def mock(owner, name, **kwargs):
            patcher = patch.object(owner, name, **kwargs)
            self.addCleanup(patcher.stop)
            return patcher.start()

        self.run = mock(macos_file_browser.subprocess, 'run')
        self.which = mock(macos_file_browser.shutil, 'which', return_value=None)
        self.spawn = mock(macos_file_browser, 'spawn_detached')
        self.key = mock(macos_file_browser, 'ensure_devkit_key', return_value=(None, '/a folder/devkit_rsa', None))
        self.terminal = mock(macos_file_browser, 'open_terminal')

    def test_prefers_finder_installed_filezilla(self):
        self.run.return_value = subprocess.CompletedProcess([], 0, '', '')

        macos_file_browser.browse_device_files(self.machine)

        self.assertEqual(self.run.call_args.args[0], [
            '/usr/bin/open', '-n', '-a', 'FileZilla', '--args', '-l', 'ask', self.destination,
        ])
        self.which.assert_not_called()
        self.key.assert_not_called()
        self.terminal.assert_not_called()

    def test_preserves_filezilla_on_path(self):
        self.run.return_value = subprocess.CompletedProcess([], 1, '', 'FileZilla.app not found')
        self.which.return_value = '/usr/local/bin/filezilla'

        macos_file_browser.browse_device_files(self.machine)

        self.spawn.assert_called_once_with(['/usr/local/bin/filezilla', '-l', 'ask', self.destination])
        self.key.assert_not_called()
        self.terminal.assert_not_called()

    def test_sftp_fallback_uses_pairing_key_and_default_host_key_checking(self):
        self.run.return_value = subprocess.CompletedProcess([], 1, '', 'FileZilla.app not found')
        machine = SimpleNamespace(login='deck', address='192.0.2.10')

        macos_file_browser.browse_device_files(machine)

        self.key.assert_called_once_with()
        self.terminal.assert_called_once()
        self.assertEqual(self.terminal.call_args.args[0], [
            '/usr/bin/sftp', '-o', 'IdentitiesOnly=yes', '-i', '/a folder/devkit_rsa',
            '--', 'sftp://deck@192.0.2.10',
        ])


if __name__ == '__main__':
    unittest.main()
