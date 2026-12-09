# PyInstaller spec; run via package-macos.sh so the lockfile and icon are used.
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files

root = Path(SPECPATH).parent
client = root / 'client'
name = 'SteamOS Devkit Client'
assets = ['logo-steamdeck-256.tga', 'devkit-utils', 'devkit-msvsmon']
datas = [(str(client / asset), asset if (client / asset).is_dir() else '.') for asset in assets]
datas += [(str(root / 'LICENSE'), '.'), (str(root / 'third-party-licenses'), 'third-party-licenses')]

a = Analysis([str(root / 'setup' / 'macos-launcher.py')], pathex=[str(client)],
             datas=datas + collect_data_files('sdl2dll', includes=['dll/SDL2.framework/**/*']),
             excludes=['tkinter'])  # xdialog uses its native backend on Darwin.
# A top-level alias to the SDL2 binary shadows the sdl2 Python package on
# case-insensitive volumes. PySDL2 loads the bundled framework by its own path.
a.binaries = [entry for entry in a.binaries if not (entry[0] == 'SDL2' and entry[2] == 'SYMLINK')]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name=name, console=False)
files = COLLECT(exe, a.binaries, a.datas, name=name)
app = BUNDLE(files, name=name + '.app', bundle_identifier='com.dimixar.steamos-devkit-client',
             icon=str(root / '.artifacts' / 'macos-package' / 'Devkit.icns'),
             info_plist={
                 'NSLocalNetworkUsageDescription': 'Discover and connect to SteamOS devkits on your local network.',
                 'NSAppleEventsUsageDescription': 'Open an interactive SteamOS devkit shell in Rex.',
                 'NSBonjourServices': ['_steamos-devkit._tcp'],
             })
