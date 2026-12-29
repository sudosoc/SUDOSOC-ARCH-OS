#!/usr/bin/env bash
# build.sh OUT.so - compile the bridge against the Qt and KDE installed here.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
Q=/usr/include/qt6 K=/usr/include/KF6
inc=(-I"$Q") lib=()
for m in QtCore QtGui QtWidgets QtNetwork QtDBus QtXml; do [[ -d $Q/$m ]] && inc+=(-I"$Q/$m"); done
for m in KParts KCoreAddons KXmlGui KConfig KConfigCore KConfigGui KConfigWidgets KColorScheme KWidgetsAddons KIO KIOCore KIOGui KIOWidgets KService KWindowSystem KJobWidgets KCompletion; do
    [[ -d $K/$m ]] && inc+=(-I"$K/$m"); done
# Without it everything works but the drop-down terminal.
if [[ -e /usr/include/LayerShellQt/Window ]]; then inc+=(-DHAVE_LAYER_SHELL); lib+=(-lLayerShellQtInterface); fi
tmp="$(mktemp -d)"; trap 'rm -r -- "$tmp"' EXIT
moc="$(command -v moc-qt6 || echo /usr/lib/qt6/moc)"
"$moc" "$here/term.cpp" -o "$tmp/term.moc"
g++ -std=c++20 -O2 -fPIC -shared "${inc[@]}" -I"$tmp" "$here/term.cpp" -o "$1" "${lib[@]}" \
    -lKF6Parts -lKF6XmlGui -lKF6CoreAddons -lKF6WindowSystem -lQt6Widgets -lQt6Gui -lQt6Core
