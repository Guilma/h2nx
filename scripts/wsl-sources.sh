#!/usr/bin/env bash
# The project, from its folder on Windows to Linux's own disk inside WSL,
# where compiling is far faster. Only what changed is written, so that a new
# version doesn't compile everything again; files that are gone are removed.
#
#   bash scripts/wsl-sources.sh /mnt/c/.../h2nx /root/h2nx
#   bash scripts/wsl-sources.sh --result /root/h2nx/out/switch/h2nx /mnt/c/.../out/switch/h2nx
#
# The second brings back what the build made: h2nx.nro and its graphics.
# installer/page/windows.py runs it. Needs what the smallest Debian has.
set -euo pipefail
if [ "${1:-}" = --result ]; then
    FROM="${2:?}" TO="${3:?}"
    mkdir -p "$TO"
    rm -f "$TO"/vk_pipeline.cache*
    for f in "$FROM"/vk_pipeline.cache "$FROM"/vk_pipeline.cache.id; do
        if [ -f "$f" ]; then cp "$f" "$TO/"; fi
    done
    cp "$FROM/h2nx.nro" "$TO/h2nx.nro.part"
    mv "$TO/h2nx.nro.part" "$TO/h2nx.nro"
    exit 0
fi
FROM="${1:?}" TO="${2:?}"
LIST="$TO/.from-windows"
mkdir -p "$TO"
cd "$FROM"
[ -f build.sh ] && [ -f scripts/page-build.sh ] || { echo "this is not h2nx's folder: $FROM" >&2; exit 1; }
find . \( -path ./out -o -path ./build -o -path './build-*' -o -path ./.git -o -path ./.venv -o -name __pycache__ \
    -o -path ./halo2-native-tu15/game -o -path ./halo2-native-tu15/src/recomp \) -prune -o -type f -print | LC_ALL=C sort > "$LIST.new"
n=0
while IFS= read -r f; do
    if ! cmp -s "$f" "$TO/$f"; then
        mkdir -p "$TO/${f%/*}"
        cp "$f" "$TO/$f.new" && mv "$TO/$f.new" "$TO/$f"
        n=$((n + 1))
    fi
done < "$LIST.new"
if [ -f "$LIST" ]; then
    LC_ALL=C comm -23 "$LIST" "$LIST.new" | while IFS= read -r f; do rm -f "$TO/$f"; done
fi
mv "$LIST.new" "$LIST"
echo "sources: $n files changed"
