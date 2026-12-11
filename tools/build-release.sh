#!/usr/bin/env bash
set -euo pipefail

root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
commit=$(git -C "$root" rev-parse --verify --end-of-options "${1:-HEAD}^{commit}")
version=$(git -C "$root" show "$commit:mdviewer/__init__.py" |
    sed -n 's/^__version__ = "\([^"]*\)"$/\1/p')
if [[ ! $version =~ ^[0-9]+\.[0-9]+(\.[0-9]+)?([+-][A-Za-z0-9.-]+)?$ ]]; then
    printf 'Invalid release version in %s\n' "$commit" >&2
    exit 1
fi

destination=${2:-"$root/dist"}
mkdir -p -- "$destination"
cd -- "$destination"
name="mdviewer-$version.tar.gz"
staged=$(mktemp "./.$name.XXXXXX")
trap 'rm -f -- "$staged" "$staged.sha256"' EXIT

GIT_ATTR_NOSYSTEM=1 git -C "$root" -c core.attributesFile=/dev/null -c tar.umask=0022 \
    archive --format=tar --prefix="mdviewer-$version/" "$commit" | env -u GZIP gzip -n -9 > "$staged"
digest=$(sha256sum -- "$staged")
printf '%s  %s\n' "${digest%% *}" "$name" > "$staged.sha256"
chmod 644 "$staged" "$staged.sha256"
mv -- "$staged" "$name"
mv -- "$staged.sha256" "$name.sha256"
printf '%s\n' "$PWD/$name" "$PWD/$name.sha256"
