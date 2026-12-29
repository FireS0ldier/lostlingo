#!/bin/sh
# End-to-end checks against a built binary: tools/e2e.sh dist/lostlingo
set -eu
bin=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
root=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
fails=0
# expect NAME CODE TEXT ARGS...
expect() {
  name=$1; want=$2; text=$3; shift 3
  code=0; out=$("$bin" "$@" 2>&1) || code=$?
  case "$out" in *"$text"*) seen=1 ;; *) seen=0 ;; esac
  if [ "$code" = "$want" ] && [ "$seen" = 1 ]; then echo "ok   $name"; else echo "FAIL $name: exit $code: $out"; fails=$((fails + 1)); fi
}
mkdir -p App/Sub App/Pods empty
cp "$root/example/Broken.xcstrings" App/Sub/L.xcstrings
cp "$root/example/Broken.xcstrings" App/Pods/L.xcstrings
printf '{"sourceLanguage":"en","strings":{"A":{"localizations":{"de":{"stringUnit":{"state":"needs_review","value":"A"}}}}}}' > warn.xcstrings
printf 'broken' > bad.xcstrings
expect "folders are searched, Pods is skipped" 1 "1 file, 4 errors" App
expect "errors name file and line" 1 "App/Sub/L.xcstrings:25: error: \"Delete account\" [de]: no translation (missing)" App
expect "GitHub output" 1 "::error file=App/Sub/L.xcstrings,line=25" --github App
expect "warnings pass" 0 "0 errors, 1 warning" warn.xcstrings
expect "warnings fail with --strict" 1 "1 warning" --strict warn.xcstrings
expect "broken files give 2" 2 "bad.xcstrings:" bad.xcstrings
expect "missing files give 2" 2 "nope.xcstrings" nope.xcstrings
expect "nothing to check gives 2" 2 "no .xcstrings files" empty
expect "unknown options give 2" 2 "unknown option" --nope
expect "help" 0 "Usage:" --help
[ "$fails" -eq 0 ] || { echo "$fails failed"; exit 1; }
