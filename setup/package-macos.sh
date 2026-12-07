#!/bin/sh
# Build a Finder-launchable app without changing the source-run environment.
set -eu
[ "$(uname -s)" = Darwin ] || { echo 'Build the macOS app on a Mac.' >&2; exit 1; }
cd "$(dirname "$0")/.."
root=$(pwd -P)
build="$root/.artifacts/macos-package"
export UV_PROJECT_ENVIRONMENT="$build/venv"
mkdir -p "$build"
uv sync --locked --python 3.12 --group macos-package
/usr/bin/sips -s format icns client/logo-steamdeck-256.tga --out "$build/Devkit.icns" >/dev/null
"$UV_PROJECT_ENVIRONMENT/bin/python" -m PyInstaller --noconfirm \
    --workpath "$build/work" --distpath "$root/dist" setup/macos.spec
printf '\nReady: %s/dist/SteamOS Devkit Client.app\n' "$root"
