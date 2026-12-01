#!/usr/bin/env bash
# Remove a from-source install of Studio UML (your .huml projects are not touched).
set -euo pipefail
APP_ID="studio-uml"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
rm -rf "$DATA/$APP_ID"
rm -f "$HOME/.local/bin/$APP_ID" "$DATA/applications/$APP_ID.desktop" "$DATA/mime/packages/$APP_ID.xml"
for s in 16 32 48 64 128 256 512; do rm -f "$DATA/icons/hicolor/${s}x${s}/apps/$APP_ID.png"; done
update-mime-database "$DATA/mime" >/dev/null 2>&1 || true
update-desktop-database "$DATA/applications" >/dev/null 2>&1 || true
echo "Studio UML désinstallé. Tes projets .huml sont conservés."
