#!/usr/bin/env bash
# build.sh OUT.so - compile the bridge against the Qt and KDE installed here.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
Q=/usr/include/qt6 K=/usr/include/KF6
inc=(-I"$Q")
for m in QtCore QtGui QtWidgets QtQml QtNetwork QtDBus QtQmlIntegration; do [[ -d $Q/$m ]] && inc+=(-I"$Q/$m"); done
for m in KCMUtils KCMUtilsCore KCMUtilsQuick KCoreAddons KConfig KConfigCore; do [[ -d $K/$m ]] && inc+=(-I"$K/$m"); done
exec g++ -std=c++20 -O2 -fPIC -shared "${inc[@]}" "$here/kcm.cpp" -o "$1" \
    -lKF6KCMUtils -lKF6KCMUtilsCore -lKF6CoreAddons -lQt6Widgets -lQt6Gui -lQt6Core
