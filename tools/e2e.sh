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
# valid NAME ARGS...: the output is JSON
valid() {
  name=$1; shift
  if "$bin" "$@" 2>/dev/null | python3 -m json.tool >/dev/null; then echo "ok   $name"; else echo "FAIL $name"; fails=$((fails + 1)); fi
}
valid "JSON output parses" --format json App
valid "SARIF output parses" --format sarif App
expect "JSON names the file" 1 '"file": "App/Sub/L.xcstrings", "line": 25' --format json App
expect "excluded folders are skipped" 2 "no .xcstrings files" --exclude Sub App
expect "paths are tidied" 1 "
App/Sub/L.xcstrings:25" ./App/
expect "keys can be ignored" 1 "1 file, 3 errors" --ignore-keys "Delete*" App

expect "a baseline is written" 0 "wrote 5 problems" --baseline known.json --write-baseline App
expect "known problems are hidden" 0 "0 errors, 0 warnings (5 more in the baseline)" --baseline known.json App
sed 's/"Abbrechen"/""/' "$root/example/Broken.xcstrings" > App/Sub/L.xcstrings
expect "new problems are not" 1 "1 error, " --baseline known.json App
cp "$root/example/Good.xcstrings" App/Sub/L.xcstrings
expect "fixed problems are mentioned" 0 "5 problems in known.json did not occur" --baseline known.json App
expect "a missing baseline gives 2" 2 "nope.json" --baseline nope.json App
expect "writing needs a file name" 2 "needs --baseline" --write-baseline App
cp "$root/example/Broken.xcstrings" App/Sub/L.xcstrings

printf '{"paths": ["App"], "ignore": ["needs-review"], "baseline": "known.json"}' > .lostlingo.json
expect "the config file is read" 0 "4 more in the baseline" --strict
printf '{"language": ["de"]}' > other.json
expect "unknown settings give 2" 2 'other.json: unknown setting "language"' --config other.json
rm .lostlingo.json

code=0; LOSTLINGO_BIN=$bin "$root/tools/run.sh" App >/dev/null || code=$?
if [ "$code" = 1 ]; then echo "ok   tools/run.sh passes the exit code on"; else echo "FAIL tools/run.sh: exit $code"; fails=$((fails + 1)); fi
[ "$fails" -eq 0 ] || { echo "$fails failed"; exit 1; }
