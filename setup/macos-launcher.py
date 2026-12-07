"""Launch from Finder with the external tools and writable cwd the GUI expects."""
import os
import platform
from pathlib import Path

# Finder does not source the user's shell profile. Prefer native Homebrew rsync.
brew_bin = '/opt/homebrew/bin' if platform.machine() == 'arm64' else '/usr/local/bin'
os.environ['PATH'] = os.pathsep.join((brew_bin, os.environ.get('PATH', os.defpath)))
settings_dir = Path.home() / '.devkit-client-gui'
settings_dir.mkdir(exist_ok=True)
os.chdir(settings_dir)  # ImGui saves its layout relative to the working directory.

from devkit_client.gui2 import main

main()
