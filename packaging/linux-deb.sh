#!/usr/bin/env bash
set -euo pipefail

version="$1"
root="build/deb"
install -d "$root/DEBIAN" "$root/opt/luck-assistente"
cp -a dist/Luck/. "$root/opt/luck-assistente/"
install -Dm644 packaging/luck.desktop "$root/usr/share/applications/luck-assistente.desktop"
install -Dm644 luck/web/assets/luck-icon.svg "$root/usr/share/icons/hicolor/scalable/apps/luck-assistente.svg"
cat > "$root/DEBIAN/control" <<EOF
Package: luck-assistente
Version: $version
Architecture: $(dpkg --print-architecture)
Maintainer: Luck Assistant contributors
Depends: libc6 (>= 2.35), xdg-utils
Section: utils
Priority: optional
Description: Local desktop assistant for chat, search, and browser voice
EOF
dpkg-deb --root-owner-group --build "$root" "dist/Luck-$version-linux-$(dpkg --print-architecture).deb"
