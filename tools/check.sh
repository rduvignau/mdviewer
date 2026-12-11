#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "$0")/.." && pwd)
cd -- "$root"
python=${1:-.venv/bin/python}
"$python" -m unittest discover -s tests -v
export MDVIEWER_QT_API=pyqt5 QT_QPA_PLATFORM=offscreen
export QTWEBENGINE_CHROMIUM_FLAGS=${QTWEBENGINE_CHROMIUM_FLAGS:---disable-gpu}
unset XDG_CURRENT_DESKTOP QT_QPA_PLATFORMTHEME
for test in tests/qt_*.py; do
    printf '\n%s\n' "$test"
    timeout 90s "$python" "$test"
done
