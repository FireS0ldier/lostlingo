#!/bin/sh
# Packs a built program for a release: tools/package.sh dist/lostlingo TARGET OUTPUT_FOLDER
set -eu
bin=$1; target=$2; out=$3
root=$(cd "$(dirname "$0")/.." && pwd)
version=$(sed -n 's/^ *version: "\(.*\)".*/\1/p' "$root/package.blood")
[ "$("$bin" --version)" = "lostlingo $version" ] || { echo "package.blood says $version, the program says $("$bin" --version)" >&2; exit 1; }
name=lostlingo-$version-$target
mkdir -p "$out/$name"
cp "$bin" "$out/$name/lostlingo"
cp "$root/README.md" "$root/LICENSE" "$root/CHANGELOG.md" "$out/$name/"
cd "$out"
tar -czf "$name.tar.gz" "$name"
rm -r "$name"
if command -v sha256sum >/dev/null 2>&1; then sha256sum "$name.tar.gz"; else shasum -a 256 "$name.tar.gz"; fi > "$name.tar.gz.sha256"
echo "$out/$name.tar.gz"
