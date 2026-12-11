#!/bin/sh
set -eu
APP_DIR=$(dirname -- "$(readlink -f -- "$0")")
exec python3 -I "$APP_DIR/tools/installation.py" uninstall "$@"
