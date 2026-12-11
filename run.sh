#!/bin/sh
set -eu
APP_DIR=$(dirname -- "$(readlink -f -- "$0")")
if [ ! -x "$APP_DIR/.venv/bin/python" ]; then
    echo "Missing dependencies. Run ./install.sh from the source directory or see README.md for checkout setup." >&2
    exit 1
fi
export PYTHONPATH="$APP_DIR"
exec "$APP_DIR/.venv/bin/python" -Ps -m mdviewer "$@"
