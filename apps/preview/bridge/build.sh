#!/usr/bin/env bash
# build.sh OUT.so - compile the bridge against the Qt and KDE installed here.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
Q=/usr/include/qt6 K=/usr/include/KF6
inc=(-I"$Q" -I/usr/lib/qt6/mkspecs/linux-g++)
for m in QtCore QtGui QtWidgets QtNetwork; do [[ -d $Q/$m ]] && inc+=(-I"$Q/$m"); done
for m in KIO KIOCore KIOWidgets KIOGui KCoreAddons KService KBookmarks KSolid Solid; do
    [[ -d $K/$m ]] && inc+=(-I"$K/$m"); done
tmp="$(mktemp -d)"; trap 'rm -r -- "$tmp"' EXIT
moc="$(command -v moc-qt6 || echo /usr/lib/qt6/moc)"
"$moc" "${inc[@]}" "$here/peek.cpp" -o "$tmp/peek.moc"
g++ -std=c++20 -O2 -fPIC -shared "${inc[@]}" -I"$tmp" "$here/peek.cpp" -o "$1" \
    -lKF6KIOWidgets -lKF6KIOCore -lQt6Widgets -lQt6Gui -lQt6Core
