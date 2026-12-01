#!/usr/bin/env bash
# Turn the PyInstaller build (dist/StudioUML) into a portable AppImage that runs on most x86_64 distros
# (Fedora, Arch, openSUSE, Debian/Ubuntu/Mint…).
#   pyinstaller --noconfirm packaging/pyinstaller/studio-uml.spec
#   packaging/linux/build_appimage.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
VERSION="$(python3 -c 'import studio_uml; print(studio_uml.__version__)')"
[ -x dist/StudioUML/studio-uml ] || { echo "Run PyInstaller first (dist/StudioUML missing)"; exit 1; }

APPDIR="build/StudioUML.AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/lib" "$APPDIR/usr/share/applications" "$APPDIR/usr/share/icons/hicolor/256x256/apps"
cp -r dist/StudioUML "$APPDIR/usr/lib/studio-uml"
cp packaging/linux/studio-uml.desktop "$APPDIR/studio-uml.desktop"
cp packaging/linux/studio-uml.desktop "$APPDIR/usr/share/applications/"
cp packaging/icons/studio-uml-256.png "$APPDIR/studio-uml.png"
cp packaging/icons/studio-uml-256.png "$APPDIR/usr/share/icons/hicolor/256x256/apps/studio-uml.png"
ln -sf studio-uml.png "$APPDIR/.DirIcon"
cat > "$APPDIR/AppRun" <<'EOF'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/lib/studio-uml/studio-uml" "$@"
EOF
chmod +x "$APPDIR/AppRun"

TOOL="build/appimagetool-x86_64.AppImage"
if [ ! -x "$TOOL" ]; then
  curl -fsSL -o "$TOOL" https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
  chmod +x "$TOOL"
fi
mkdir -p dist
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$TOOL" --no-appstream "$APPDIR" "dist/StudioUML-${VERSION}-x86_64.AppImage"
echo "dist/StudioUML-${VERSION}-x86_64.AppImage"
