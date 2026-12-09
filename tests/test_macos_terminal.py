import shlex
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from devkit_client import macos_terminal


class MacOSTerminalTests(unittest.TestCase):
    cwd = '/a folder/with spaces'
    command = ['ssh', '-i', "/keys/a b's key", 'deck@steamdeck.local']

    def setUp(self):
        find_ssh = patch.object(macos_terminal.shutil, 'which', return_value='/usr/bin/ssh')
        run = patch.object(macos_terminal.subprocess, 'run')
        self.addCleanup(find_ssh.stop)
        self.addCleanup(run.stop)
        self.find_ssh = find_ssh.start()
        self.run = run.start()

    def test_rex_receives_command_and_working_directory_as_arguments(self):
        success = subprocess.CompletedProcess([], 0, '', '')
        self.run.side_effect = [success, success]

        self.assertIs(macos_terminal.open_terminal(self.command, self.cwd), success)

        locate_rex, open_tab = self.run.call_args_list
        self.assertEqual(locate_rex.args[0], ['/usr/bin/open', '-g', '-b', 'com.superlogical.rex'])
        args = open_tab.args[0]
        self.assertEqual(args[:2], ['/usr/bin/osascript', '-'])
        self.assertEqual(shlex.split(args[2]), ['exec', '/usr/bin/ssh', *self.command[1:]])
        self.assertEqual(args[3], self.cwd)
        self.assertEqual(open_tab.kwargs['input'], macos_terminal.REX_SCRIPT)

    def test_missing_rex_opens_private_command_document_in_terminal(self):
        def launch(args, **kwargs):
            if args[-1] == 'com.superlogical.rex':
                return subprocess.CompletedProcess(args, 1, '', 'not found')
            self.assertEqual(args[:3], ['/usr/bin/open', '-b', 'com.apple.Terminal'])
            document = Path(args[3])
            self.addCleanup(document.unlink, missing_ok=True)
            self.assertEqual(document.suffix, '.command')
            self.assertEqual(document.stat().st_mode & 0o777, 0o700)
            shebang, cleanup, cd, ssh = document.read_text().splitlines()
            self.assertEqual(shebang, '#!/bin/sh')
            self.assertIn('"$0"', cleanup)
            self.assertEqual(shlex.split(cd), ['cd', self.cwd, '||', 'exit'])
            self.assertEqual(shlex.split(ssh), ['exec', '/usr/bin/ssh', *self.command[1:]])
            return subprocess.CompletedProcess(args, 0, '', '')

        self.run.side_effect = launch
        self.assertEqual(macos_terminal.open_terminal(self.command, self.cwd).returncode, 0)
        self.assertEqual(self.run.call_count, 2)

    def test_denied_rex_automation_falls_back_to_terminal(self):
        self.run.side_effect = [
            subprocess.CompletedProcess([], 0, '', ''),
            subprocess.CompletedProcess([], 1, '', 'Not authorized to send Apple events to Rex. (-1743)\n'),
        ]
        with patch.object(macos_terminal, '_open_apple_terminal') as terminal:
            macos_terminal.open_terminal(self.command, self.cwd)
            terminal.assert_called_once()

    def test_rex_execution_error_does_not_attempt_a_second_launch(self):
        self.run.side_effect = [
            subprocess.CompletedProcess([], 0, '', ''),
            subprocess.CompletedProcess([], 1, '', 'Could not show session.'),
        ]
        with self.assertRaisesRegex(RuntimeError, 'Could not show session'):
            macos_terminal.open_terminal(self.command, self.cwd)
        self.assertEqual(self.run.call_count, 2)

    def test_failed_terminal_launch_removes_command_document(self):
        self.run.return_value = subprocess.CompletedProcess([], 1, '', 'Unavailable')
        with self.assertRaisesRegex(RuntimeError, 'Could not open Terminal: Unavailable'):
            macos_terminal.open_terminal(self.command, self.cwd)
        self.assertFalse(Path(self.run.call_args.args[0][-1]).exists())


if __name__ == '__main__':
    unittest.main()
