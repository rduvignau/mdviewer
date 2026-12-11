#!/usr/bin/env bash
set -euo pipefail

archive=$(realpath -- "${1:?Pass a locally built release archive}")
temporary=$(mktemp -d)
trap 'rm -rf -- "$temporary"' EXIT
export HOME="$temporary/test home 50%"
export XDG_DATA_HOME="$HOME/data" XDG_CONFIG_HOME="$HOME/config" XDG_CACHE_HOME="$HOME/cache"
unset XDG_CURRENT_DESKTOP
mkdir -p -- "$XDG_CONFIG_HOME" "$temporary/source"
associations="$XDG_CONFIG_HOME/mimeapps.list"
printf '[Default Applications]\ntext/markdown=other.desktop;\n\n[Added Associations]\ntext/markdown=other.desktop;\n' > "$associations"
cp -- "$associations" "$temporary/original-mimeapps.list"

tar -xzf "$archive" -C "$temporary/source"
checkouts=("$temporary/source"/mdviewer-*)
[[ ${#checkouts[@]} == 1 && -x "${checkouts[0]}/install.sh" ]]
"${checkouts[0]}/install.sh"
"${checkouts[0]}/install.sh"
mv -- "$temporary/source" "$temporary/source moved"

desktop="$XDG_DATA_HOME/applications/local-markdown-viewer.desktop"
desktop-file-validate "$desktop"
launcher="$HOME/.local/bin/mdviewer"
expected_version=${archive##*/}
expected_version=${expected_version#mdviewer-}
[[ $("$launcher" --version) == "${expected_version%.tar.gz}" ]]
for example in WELCOME.md MATH.md DIAGRAMS.md ALERTS.md NOTEBOOK.ipynb; do
    [[ -s "$XDG_DATA_HOME/mdviewer/current/examples/$example" ]]
done
[[ $(grep -c 'local-markdown-viewer.desktop' "$associations") == 1 ]]
"$HOME/.local/bin/mdviewer-uninstall"
[[ ! -e "$XDG_DATA_HOME/mdviewer" && ! -e "$desktop" && ! -L "$launcher" ]]
[[ ! -L "$HOME/.local/bin/mdviewer-uninstall" ]]
cmp -- "$associations" "$temporary/original-mimeapps.list"
printf 'Packaged install, reinstall, launch and uninstall passed.\n'
