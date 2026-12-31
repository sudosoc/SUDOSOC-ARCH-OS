#!/usr/bin/env bash
# build.sh OUT.so - compile the bridge against the Qt and KDE installed here.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
Q=/usr/include/qt6 K=/usr/include/KF6
inc=(-I"$Q")
for m in QtCore QtGui QtQml QtQmlIntegration QtNetwork; do [[ -d $Q/$m ]] && inc+=(-I"$Q/$m"); done
for m in KWindowSystem; do
    [[ -d $K/$m ]] && inc+=(-I"$K/$m"); done
tmp="$(mktemp -d)"; trap 'rm -r -- "$tmp"' EXIT
moc="$(command -v moc-qt6 || echo /usr/lib/qt6/moc)"
"$moc" "${inc[@]}" "$here/glass.cpp" -o "$tmp/glass.moc"
g++ -std=c++20 -O2 -fPIC -shared "${inc[@]}" -I"$tmp" "$here/glass.cpp" -o "$1" \
    -lKF6WindowSystem -lQt6Qml -lQt6Gui -lQt6Core
