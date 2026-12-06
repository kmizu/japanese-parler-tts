#!/bin/bash
# Build "Japanese Parler-TTS.app" and wrap it in a .dmg (Apple Silicon only:
# PyTorch ships macOS wheels for arm64 / macOS 14+ only).
#
# Usage (from the repository root, on macOS):
#   packaging/macos/build_dmg.sh <version> <path-to-uv-binary>
# Output: dist/JapaneseParlerTTS-<version>-macos-arm64.dmg
set -euo pipefail

VERSION="${1:?version required}"
UV_BIN="${2:?path to uv binary required}"

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
HERE="$ROOT/packaging/macos"
BUILD="$ROOT/build/macos"
APP="$BUILD/dmgroot/Japanese Parler-TTS.app"
DMG="$ROOT/dist/JapaneseParlerTTS-${VERSION}-macos-arm64.dmg"

rm -rf "$BUILD"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/app" "$ROOT/dist"

sed "s/__VERSION__/${VERSION}/g" "$HERE/Info.plist" > "$APP/Contents/Info.plist"
install -m 755 "$HERE/launcher" "$APP/Contents/MacOS/launcher"
install -m 755 "$HERE/start.command" "$APP/Contents/Resources/start.command"
install -m 755 "$UV_BIN" "$APP/Contents/Resources/uv"
for f in app.py tts.py pyproject.toml uv.lock README.md LICENSE; do
    install -m 644 "$ROOT/$f" "$APP/Contents/Resources/app/$f"
done

# Ad-hoc signature: required for arm64 binaries to run at all. This is not a
# Developer ID signature, so Gatekeeper still asks on first open (right-click > Open).
codesign --force --deep --sign - "$APP"
codesign --verify --deep --strict "$APP"

ln -s /Applications "$BUILD/dmgroot/Applications"
rm -f "$DMG"
hdiutil create -volname "Japanese Parler-TTS" -srcfolder "$BUILD/dmgroot" -ov -format UDZO "$DMG"
echo "Built $DMG"
