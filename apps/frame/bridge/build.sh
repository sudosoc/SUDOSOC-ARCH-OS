#!/usr/bin/env bash
# build.sh OUT.so - compile the frame against the Qt and KDE installed here.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
Q=/usr/include/qt6 K=/usr/include/KF6
inc=(-I"$Q" -I/usr/lib/qt6/mkspecs/linux-g++ -I/usr/include/KDecoration3 -I"$here")
for m in QtCore QtGui; do [[ -d $Q/$m ]] && inc+=(-I"$Q/$m"); done
for m in KCoreAddons; do
    [[ -d $K/$m ]] && inc+=(-I"$K/$m"); done
tmp="$(mktemp -d)"; trap 'rm -r -- "$tmp"' EXIT
moc="$(command -v moc-qt6 || echo /usr/lib/qt6/moc)"
"$moc" "${inc[@]}" "$here/frame.cpp" -o "$tmp/frame.moc"
g++ -std=c++20 -O2 -fPIC -shared "${inc[@]}" -I"$tmp" "$here/frame.cpp" -o "$1" \
    -lkdecorations3 -lKF6CoreAddons -lQt6Gui -lQt6Core
