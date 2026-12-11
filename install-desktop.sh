#!/bin/sh
# Optional application-menu entry for a checkout that already runs.
set -eu
APP_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
case "${1:-}" in
    '') action=desktop-install ;;
    --uninstall) action=desktop-uninstall ;;
    *) echo "Usage: $0 [--uninstall]" >&2; exit 2 ;;
esac
exec python3 -I "$APP_DIR/tools/installation.py" "$action"
