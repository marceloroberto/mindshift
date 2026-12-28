#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="${1:-0.1.0}"
VERSION="${VERSION#v}"
PKG_NAME="mindshift"
ARCH="all"
STAGE_DIR="$(mktemp -d)"
trap 'rm -rf "$STAGE_DIR"' EXIT

OUT_DIR="${ROOT_DIR}/dist"
mkdir -p "$OUT_DIR"

PKG_ROOT="${STAGE_DIR}/${PKG_NAME}_${VERSION}_${ARCH}"

# Package layout
mkdir -p \
  "${PKG_ROOT}/DEBIAN" \
  "${PKG_ROOT}/usr/lib/mindshift/mindshift" \
  "${PKG_ROOT}/usr/bin" \
  "${PKG_ROOT}/usr/share/applications" \
  "${PKG_ROOT}/usr/share/icons/hicolor/scalable/apps"

# Copy application code
cp "${ROOT_DIR}/mindshift.py" "${PKG_ROOT}/usr/lib/mindshift/mindshift.py"
chmod 755 "${PKG_ROOT}/usr/lib/mindshift/mindshift.py"
cp "${ROOT_DIR}"/mindshift/*.py "${PKG_ROOT}/usr/lib/mindshift/mindshift/"
chmod 644 "${PKG_ROOT}"/usr/lib/mindshift/mindshift/*.py

# CLI / GUI wrapper in /usr/bin
cat > "${PKG_ROOT}/usr/bin/mindshift" <<'EOF'
#!/usr/bin/env bash
exec python3 /usr/lib/mindshift/mindshift.py "$@"
EOF
chmod 755 "${PKG_ROOT}/usr/bin/mindshift"

# Desktop entry & icon
cp "${ROOT_DIR}/packaging/mindshift.desktop" "${PKG_ROOT}/usr/share/applications/mindshift.desktop"
chmod 644 "${PKG_ROOT}/usr/share/applications/mindshift.desktop"
cp "${ROOT_DIR}/packaging/mindshift.svg" "${PKG_ROOT}/usr/share/icons/hicolor/scalable/apps/mindshift.svg"
chmod 644 "${PKG_ROOT}/usr/share/icons/hicolor/scalable/apps/mindshift.svg"

# Debian control metadata
cat > "${PKG_ROOT}/DEBIAN/control" <<EOF
Package: ${PKG_NAME}
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: ${ARCH}
Maintainer: Marcelo Roberto <https://github.com/marceloroberto/mindshift>
Depends: python3 (>= 3.11), python3-gi, gir1.2-gtk-3.0, gir1.2-ayatanaappindicator3-0.1, libnotify-bin
Homepage: https://github.com/marceloroberto/mindshift
Description: Produtividade por modos mentais para Linux (Flowtime)
 Mindshift organiza o dia em modos mentais (Criação, Varredura, Reunião e Buffer)
 com captura rápida na Inbox, âncora do dia e checkpoints para quem alterna
 entre contextos diferentes sem rotina fixa.
EOF

OUT_FILE="${OUT_DIR}/${PKG_NAME}_${VERSION}_${ARCH}.deb"
dpkg-deb --build --root-owner-group "$PKG_ROOT" "$OUT_FILE"
echo "Pacote gerado: ${OUT_FILE}"
