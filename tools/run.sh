#!/bin/sh
# Runs a ready-made lostlingo, downloading it first if needed: tools/run.sh ARGS...
# Used by the GitHub Action and the pre-commit hook.
#   LOSTLINGO_BIN       use this program instead of downloading one
#   LOSTLINGO_VERSION   release to use (default: the version of this checkout)
#   LOSTLINGO_BASE_URL  where the release files are
set -eu
if [ -n "${LOSTLINGO_BIN:-}" ]; then exec "$LOSTLINGO_BIN" "$@"; fi
root=$(cd "$(dirname "$0")/.." && pwd)
version=${LOSTLINGO_VERSION:-$(sed -n 's/^ *version: "\(.*\)".*/\1/p' "$root/package.blood")}
version=${version#v}
fail() { echo "lostlingo: $1" >&2; exit 2; }
case "$(uname -s)-$(uname -m)" in
  Darwin-arm64) target=macos-arm64 ;;
  Linux-x86_64) target=linux-x86_64 ;;
  Linux-aarch64 | Linux-arm64) target=linux-arm64 ;;
  *) fail "no ready-made program for $(uname -s) $(uname -m); build it from source and set LOSTLINGO_BIN" ;;
esac
name=lostlingo-$version-$target
cache=${XDG_CACHE_HOME:-$HOME/.cache}/lostlingo/$name
if [ ! -x "$cache/lostlingo" ]; then
  base=${LOSTLINGO_BASE_URL:-https://github.com/FireS0ldier/lostlingo/releases/download/v$version}
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  for f in "$name.tar.gz" "$name.tar.gz.sha256"; do
    curl -fsSL --retry 3 "$base/$f" -o "$tmp/$f" || fail "can't download $base/$f"
    [ -s "$tmp/$f" ] || fail "can't download $base/$f"
  done
  if command -v sha256sum >/dev/null 2>&1; then sum="sha256sum"; else sum="shasum -a 256"; fi
  (cd "$tmp" && $sum -c "$name.tar.gz.sha256" >/dev/null 2>&1) || fail "the checksum of $name.tar.gz is wrong"
  tar -xzf "$tmp/$name.tar.gz" -C "$tmp"
  mkdir -p "$cache"
  # Moving is atomic, so two runs at once don't disturb each other.
  mv "$tmp/$name/lostlingo" "$cache/lostlingo.$$"
  mv "$cache/lostlingo.$$" "$cache/lostlingo"
  rm -rf "$tmp"
  trap - EXIT
fi
exec "$cache/lostlingo" "$@"
