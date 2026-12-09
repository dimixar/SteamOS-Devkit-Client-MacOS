"""Open interactive devkit commands in a local macOS terminal."""

import logging
import os
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path


logger = logging.getLogger(__name__)

REX_SCRIPT = '''
on run {commandLine, workingDirectory}
    tell application id "com.superlogical.rex"
        set targetSession to current session
        if targetSession is not missing value then
            if remote of targetSession then set targetSession to missing value
        end if
        if targetSession is missing value then
            set targetSession to new session named "SteamOS Devkit" at workingDirectory running commandLine
        else
            set targetSession to run command commandLine in targetSession at workingDirectory
        end if
        show targetSession
    end tell
end run
'''


def open_terminal(commands, cwd):
    ssh = shutil.which(commands[0])
    if ssh is None:
        raise RuntimeError(f'Could not find {commands[0]!r} to start the remote shell.')
    command_line = 'exec ' + shlex.join([ssh, *commands[1:]])

    # Launch Services finds Rex even when it is not running and Finder's PATH
    # does not include the Rex CLI. Start it in the background until the tab is ready.
    rex = subprocess.run(
        ['/usr/bin/open', '-g', '-b', 'com.superlogical.rex'],
        capture_output=True, text=True, timeout=15,
    )
    if rex.returncode == 0:
        result = subprocess.run(
            ['/usr/bin/osascript', '-', command_line, cwd], input=REX_SCRIPT,
            capture_output=True, text=True, timeout=120,
        )
        if result.returncode == 0:
            logger.info('Opened an interactive command in Rex')
            return result
        error = result.stderr.strip()
        if not error.endswith('(-1743)'):
            # Don't launch the command a second time if Rex might already have run it.
            raise RuntimeError(f'Could not open a Rex tab: {error or "unknown error"}')
        logger.info('macOS denied Rex automation; using Terminal instead')
    else:
        logger.info('Rex is unavailable; using Terminal instead')

    return _open_apple_terminal(command_line, cwd)


def _open_apple_terminal(command_line, cwd):
    # Opening a .command document in Terminal doesn't require AppleScript permission.
    # The temporary file is private and the script removes itself when it starts.
    with tempfile.NamedTemporaryFile(mode='w', suffix='.command', prefix='steamos-devkit-',
                                     encoding='utf-8', delete=False) as script:
        path = Path(script.name)
        try:
            script.write(f'#!/bin/sh\n/bin/rm -f -- "$0"\ncd {shlex.quote(cwd)} || exit\n{command_line}\n')
            script.close()
            path.chmod(0o700)
            result = subprocess.run(
                ['/usr/bin/open', '-b', 'com.apple.Terminal', os.fspath(path)],
                capture_output=True, text=True, timeout=15,
            )
            if result.returncode != 0:
                raise RuntimeError(f'Could not open Terminal: {result.stderr.strip() or "unknown error"}')
            return result
        except Exception:
            path.unlink(missing_ok=True)
            raise
