"""Breaks copies of real catalogs in known ways and checks that lostlingo finds each break.
Usage: python3 tools/mutate.py dist/lostlingo CATALOG..."""
import copy, json, os, random, re, subprocess, sys, tempfile
binary, files = os.path.abspath(sys.argv[1]), sys.argv[2:]
rng = random.Random(1)
def run(data):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "a.xcstrings")
        json.dump(data, open(p, "w"), ensure_ascii=False, indent=2, separators=(",", " : "))
        r = subprocess.run([binary, p], capture_output=True, text=True)
        assert r.returncode in (0, 1), r.stderr
        lines = open(p).read().split("\n")
        found = []
        for l in r.stdout.splitlines()[:-1]:
            m = re.match(r".*?\.xcstrings:(\d+): (\w+): .*\((\S+)\)$", l)
            found.append((m[3], lines[int(m[1]) - 1]))
        return found
total = caught = 0
for f in files:
    base = json.load(open(f)); src = base["sourceLanguage"]
    before = run(base)
    sites = [(k, l) for k, e in base["strings"].items() if e.get("extractionState") != "stale" and e.get("shouldTranslate") is not False
             for l, v in e.get("localizations", {}).items() if l != src and "stringUnit" in v and v["stringUnit"]["value"] and "substitutions" not in v]
    def attempt(rule, k, l, change):
        global total, caught
        data = copy.deepcopy(base); change(data["strings"][k]["localizations"], l)
        new = [x for x in run(data) if x not in before]
        total += 1
        if any(r == rule and json.dumps(k, ensure_ascii=False) in line for r, line in new): caught += 1
        else: print("MISSED", rule, f, repr(k), l, new[:3])
    def value(fn):
        def change(locs, l): locs[l]["stringUnit"]["value"] = fn(locs[l]["stringUnit"]["value"])
        return change
    pick = lambda s: rng.sample(s, min(12, len(s)))
    others = lambda k, l: any(l in e.get("localizations", {}) for k2, e in base["strings"].items() if k2 != k)
    for k, l in pick(sites):
        if others(k, l): attempt("missing", k, l, lambda locs, l: locs.pop(l))
        attempt("empty", k, l, value(lambda v: ""))
        attempt("placeholder", k, l, value(lambda v: v + " %9$@"))
    for k, l in pick([s for s in sites if "%lld" in base["strings"][s[0]]["localizations"][s[1]]["stringUnit"]["value"] and base["strings"][s[0]]["localizations"][s[1]]["stringUnit"]["value"].strip() != "%lld"]):
        attempt("placeholder", k, l, value(lambda v: v.replace("%lld", "%@", 1)))
        attempt("placeholder", k, l, value(lambda v: v.replace("%lld", "", 1)))
print(f"{caught} of {total} planted mistakes found")
sys.exit(caught != total)
