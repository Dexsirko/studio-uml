#!/usr/bin/env bash
# Build a small architecture-independent .deb (Debian, Ubuntu, Linux Mint…) that uses the system PyQt5.
#   packaging/linux/build_deb.sh            -> dist/studio-uml_<version>_all.deb
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
VERSION="$(python3 -c 'import studio_uml; print(studio_uml.__version__)')"
PKG="$ROOT/build/deb/studio-uml_${VERSION}_all"
rm -rf "$PKG"
mkdir -p "$PKG/DEBIAN" "$PKG/usr/bin" "$PKG/usr/share/studio-uml" "$PKG/usr/share/applications" \
         "$PKG/usr/share/mime/packages" "$PKG/usr/share/doc/studio-uml"

cp -r studio_uml "$PKG/usr/share/studio-uml/"
find "$PKG" -name '__pycache__' -prune -exec rm -rf {} +
for s in 16 32 48 64 128 256 512; do
  mkdir -p "$PKG/usr/share/icons/hicolor/${s}x${s}/apps"
  cp "packaging/icons/studio-uml-$s.png" "$PKG/usr/share/icons/hicolor/${s}x${s}/apps/studio-uml.png"
done
cp packaging/linux/studio-uml.desktop "$PKG/usr/share/applications/"
cp packaging/linux/studio-uml-mime.xml "$PKG/usr/share/mime/packages/studio-uml.xml"
cp LICENSE "$PKG/usr/share/doc/studio-uml/copyright"

cat > "$PKG/usr/bin/studio-uml" <<'EOF'
#!/bin/sh
export PYTHONPATH="/usr/share/studio-uml${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m studio_uml "$@"
EOF
chmod 755 "$PKG/usr/bin/studio-uml"

SIZE="$(du -sk "$PKG/usr" | cut -f1)"
cat > "$PKG/DEBIAN/control" <<EOF
Package: studio-uml
Version: $VERSION
Section: devel
Priority: optional
Architecture: all
Depends: python3 (>= 3.8), python3-pyqt5, python3-pyqt5.qtsvg
Recommends: xdg-utils
Installed-Size: $SIZE
Maintainer: Studio UML contributors <studio-uml@users.noreply.github.com>
Homepage: https://github.com/Dexsirko/studio-uml
Description: StarUML-style UML diagram editor (HELHa course)
 Draw class, object, use case, activity, state and sequence diagrams with
 the mouse, check them against the rules of the HELHa "Formalisation et
 modélisation" course and export them to PNG, SVG or PDF.
EOF
cat > "$PKG/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
command -v update-mime-database >/dev/null && update-mime-database /usr/share/mime || true
command -v update-desktop-database >/dev/null && update-desktop-database -q /usr/share/applications || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -f /usr/share/icons/hicolor || true
exit 0
EOF
cp "$PKG/DEBIAN/postinst" "$PKG/DEBIAN/postrm"
chmod 755 "$PKG/DEBIAN/postinst" "$PKG/DEBIAN/postrm"
find "$PKG/usr" -type d -exec chmod 755 {} + ; find "$PKG/usr" -type f ! -path '*/usr/bin/*' -exec chmod 644 {} +

mkdir -p dist
dpkg-deb --root-owner-group --build "$PKG" "dist/studio-uml_${VERSION}_all.deb"
echo "dist/studio-uml_${VERSION}_all.deb"
