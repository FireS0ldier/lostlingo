"""Breaks copies of real catalogs in known ways and checks that lostlingo finds each break.
Usage: python3 tools/mutate.py dist/lostlingo CATALOG..."""
import collections, concurrent.futures, copy, json, os, random, re, subprocess, sys, tempfile
binary, files = os.path.abspath(sys.argv[1]), sys.argv[2:]
SAMPLES = 12

def run(data):
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "a.xcstrings")
        with open(path, "w") as out: json.dump(data, out, ensure_ascii=False, indent=2, separators=(",", " : "))
        r = subprocess.run([binary, "--format", "json", path], capture_output=True, text=True)
        assert r.returncode in (0, 1), r.stderr
        lines = open(path).read().split("\n")
    found = set()
    for f in json.loads(r.stdout)["findings"]:
        # The line must be the one that holds the key.
        assert json.dumps(f["key"], ensure_ascii=False) in lines[f["line"] - 1], f
        found.add((f["rule"], f["key"], f["language"], f["message"]))
    return found

def check(path):
    rng = random.Random(1)
    base = json.load(open(path)); src = base["sourceLanguage"]
    # A part of a big catalog is enough, and much faster.
    keep = set(rng.sample(sorted(base["strings"]), min(300, len(base["strings"]))))
    strings = base["strings"] = {k: e for k, e in base["strings"].items() if k in keep}
    before = run(base)
    langs = collections.Counter(l for e in strings.values() for l in e.get("localizations", {}))
    text = lambda k, l: strings[k]["localizations"][l]["stringUnit"]["value"]
    source = lambda k, e: e.get("localizations", {}).get(src, {}).get("stringUnit", {}).get("value", k)
    live = [(k, e) for k, e in strings.items() if e.get("extractionState") != "stale" and e.get("shouldTranslate") is not False]
    sites = [(k, l) for k, e in live for l, v in e.get("localizations", {}).items()
             if l != src and v.get("stringUnit", {}).get("value") and v["stringUnit"].get("state") != "new" and "substitutions" not in v and re.search(r"[A-Za-z]{3}", source(k, e))]
    plurals = [(k, l) for k, e in live for l, v in e.get("localizations", {}).items()
               if l != src and "other" in (p := v.get("variations", {}).get("plural", {})) and len(p) > 1]
    result = []
    def attempt(rule, k, l, change):
        data = copy.copy(base); data["strings"] = dict(strings); data["strings"][k] = copy.deepcopy(strings[k])
        change(data["strings"][k]["localizations"])
        hit = any(f[0] == rule and f[1] == k and f[2] == l for f in run(data) - before)
        result.append((rule, hit, path, k, l))
    def value(l, fn):
        def change(locs): locs[l]["stringUnit"]["value"] = fn(locs[l]["stringUnit"]["value"])
        return change
    pick = lambda s: rng.sample(s, min(SAMPLES, len(s)))
    variant = lambda l: l.split("-")[0] == src.split("-")[0]
    for k, l in pick(sites):
        if langs[l] > 1 and not variant(l): attempt("missing", k, l, lambda locs: locs.pop(l))
        attempt("empty", k, l, value(l, lambda v: ""))
        attempt("placeholder", k, l, value(l, lambda v: v + " %9$@"))
        attempt("token", k, l, value(l, lambda v: v + " ${nope}"))
    for k, l in pick([s for s in sites if "%lld" in text(*s) and text(*s).strip() != "%lld"]):
        attempt("placeholder", k, l, value(l, lambda v: v.replace("%lld", "%@", 1)))
        attempt("placeholder", k, l, value(l, lambda v: v.replace("%lld", "", 1)))
    for k, l in pick([s for s in sites if "%@" in text(*s) or "%lld" in text(*s)]):
        attempt("percent", k, l, value(l, lambda v: v + " 100% sicher"))
        attempt("percent", k, l, value(l, lambda v: v + " 5 %"))
    for k, l in pick(plurals):
        attempt("plural-other", k, l, lambda locs: locs[l]["variations"]["plural"].pop("other"))
    return result

with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
    results = [r for one in pool.map(check, files) for r in one]
for rule, hit, path, k, l in results:
    if not hit: print("MISSED", rule, path, repr(k), l)
caught = sum(r[1] for r in results)
print(f"{caught} of {len(results)} planted mistakes found:", dict(sorted(collections.Counter(r[0] for r in results).items())))
sys.exit(caught != len(results) or not results)
