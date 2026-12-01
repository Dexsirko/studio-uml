#!/usr/bin/env bash
# Studio UML — install from source for the current user (Linux Mint / Ubuntu / Debian).
# Prefer the .deb or the AppImage from the Releases page; this script is for git clones.
set -euo pipefail

APP_ID="studio-uml"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
PREFIX="$DATA/$APP_ID"
BIN_DIR="$HOME/.local/bin"

info() { printf '\033[1;36m==>\033[0m %s\n' "$*"; }
ok()   { printf '\033[1;32m ✔\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m !\033[0m %s\n' "$*"; }
die()  { printf '\033[1;31m ✘\033[0m %s\n' "$*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] && die "Lance ce script avec ton utilisateur normal (sans sudo) : il demandera le mot de passe quand il faut."
[ -f "$ROOT/studio_uml/main.py" ] || die "Dossier studio_uml/ introuvable à côté de install.sh."

if command -v apt-get >/dev/null 2>&1; then
  info "Installation des dépendances (Python 3, PyQt5)…"
  sudo apt-get update -qq
  sudo apt-get install -y python3 python3-pyqt5 python3-pyqt5.qtsvg xdg-utils shared-mime-info
  ok "Dépendances installées."
elif ! python3 -c "import PyQt5" 2>/dev/null; then
  die "PyQt5 manquant : installe-le avec ton gestionnaire de paquets (ex. sudo dnf install python3-qt5), ou utilise l'AppImage."
fi

info "Copie de l'application dans $PREFIX"
rm -rf "$PREFIX"
mkdir -p "$PREFIX" "$BIN_DIR" "$DATA/applications" "$DATA/mime/packages"
cp -r "$ROOT/studio_uml" "$PREFIX/"
find "$PREFIX" -name '__pycache__' -prune -exec rm -rf {} +
for s in 16 32 48 64 128 256 512; do
  mkdir -p "$DATA/icons/hicolor/${s}x${s}/apps"
  cp "$ROOT/packaging/icons/studio-uml-$s.png" "$DATA/icons/hicolor/${s}x${s}/apps/$APP_ID.png"
done

cat > "$BIN_DIR/$APP_ID" <<EOF
#!/bin/sh
export PYTHONPATH="$PREFIX\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m studio_uml "\$@"
EOF
chmod +x "$BIN_DIR/$APP_ID"
sed "s|^Exec=.*|Exec=$BIN_DIR/$APP_ID %f|" "$ROOT/packaging/linux/studio-uml.desktop" > "$DATA/applications/$APP_ID.desktop"
cp "$ROOT/packaging/linux/studio-uml-mime.xml" "$DATA/mime/packages/$APP_ID.xml"

update-mime-database "$DATA/mime" >/dev/null 2>&1 || true
update-desktop-database "$DATA/applications" >/dev/null 2>&1 || true
gtk-update-icon-cache -f -t "$DATA/icons/hicolor" >/dev/null 2>&1 || true
xdg-mime default "$APP_ID.desktop" application/x-studio-uml >/dev/null 2>&1 || true
ok "Lanceur ajouté au menu ; les fichiers .huml s'ouvrent avec Studio UML."

if QT_QPA_PLATFORM=offscreen "$BIN_DIR/$APP_ID" --selftest "$(mktemp -d)" >/dev/null 2>&1; then
  ok "Auto-test réussi."
else
  warn "L'auto-test a échoué : lance « $APP_ID --selftest » pour voir l'erreur."
fi
case ":$PATH:" in *":$BIN_DIR:"*) ;; *) warn "$BIN_DIR n'est pas dans ton PATH : utilise le menu, ou ouvre un nouveau terminal." ;; esac
echo
ok "Terminé ! Lance « Studio UML » depuis le menu, ou tape : $APP_ID"
