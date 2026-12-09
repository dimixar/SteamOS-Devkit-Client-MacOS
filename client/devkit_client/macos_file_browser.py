"""Launch FileZilla or a paired SFTP session from the macOS devkit GUI."""

import logging
import os
import shutil
import subprocess
from urllib.parse import quote

from devkit_client import ensure_devkit_key, spawn_detached
from devkit_client.macos_terminal import open_terminal


logger = logging.getLogger(__name__)


def browse_device_files(machine):
    host = machine.address
    if ':' in host and not host.startswith('['):
        host = f'[{host}]'
    destination = f'sftp://{quote(machine.login, safe="")}@{quote(host, safe=":[]")}'
    filezilla_args = ['-l', 'ask', destination]

    # Finder apps aren't generally on PATH. Start a new instance so Launch
    # Services delivers the connection arguments even if FileZilla is open.
    result = subprocess.run(
        ['/usr/bin/open', '-n', '-a', 'FileZilla', '--args', *filezilla_args],
        capture_output=True, text=True, timeout=15,
    )
    if result.returncode == 0:
        logger.info('Opened the device in FileZilla')
        return
    if result.stderr.strip():
        logger.debug('Could not launch FileZilla.app: %s', result.stderr.strip())

    filezilla = shutil.which('filezilla')
    if filezilla is not None:
        spawn_detached([filezilla, *filezilla_args])
        return

    logger.info('FileZilla is unavailable; opening interactive SFTP with the devkit key')
    _, key_path, _ = ensure_devkit_key()
    open_terminal(
        ['/usr/bin/sftp', '-o', 'IdentitiesOnly=yes', '-i', key_path, '--', destination],
        os.path.expanduser('~'),
    )
