#!/bin/sh
set -eu
APP_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 -I "$APP_DIR/tools/installation.py" install "$@"
