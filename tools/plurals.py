"""Writes plural.blood from the plural rules of Unicode CLDR.
Usage: python3 tools/plurals.py [--check] [plurals.json]
Without a file it downloads the pinned CLDR version. --check fails if plural.blood is out of date."""
import collections, json, pathlib, re, sys, urllib.request
VERSION = "49.0.0"
URL = f"https://raw.githubusercontent.com/unicode-org/cldr-json/{VERSION}/cldr-json/cldr-core/supplemental/plurals.json"
OUT = pathlib.Path(__file__).resolve().parent.parent / "plural.blood"
args = [a for a in sys.argv[1:] if a != "--check"]
raw = open(args[0]).read() if args else urllib.request.urlopen(URL, timeout=30).read()
data = json.loads(raw)["supplemental"]
assert data["version"]["_cldrVersion"] == VERSION.split(".")[0], data["version"]

def numbers(rule):
    """The sample whole numbers of a rule; compact forms such as 1c6 are left out."""
    if "@integer" not in rule: return []
    text = rule.split("@integer")[1].split("@decimal")[0]
    out = []
    for part in re.findall(r"[\dc~]+", text):
        if "c" in part: continue
        a, _, b = part.partition("~")
        out += range(int(a), int(b or a) + 1)
    return out

# CLDR 49 gave these a form for 1, but macOS 27 doesn't use it, so it can't be asked for.
NOT_ON_APPLE = {"tg", "vi"}
rows = collections.defaultdict(list)
for lang, rules in data["plurals-type-cardinal"].items():
    forms = []
    for name in ["zero", "one", "two", "few", "many", "other"]:
        n = numbers(rules.get("pluralRule-count-" + name, ""))
        # `many` in French, Spanish and others is only for round millions.
        if not n or (name == "many" and min(n) >= 1000): continue
        # A form for 0 and 1 counts as a form for one number: apps rarely show it for 0.
        more = [x for x in n if x > 1 and x != n[0]]
        forms.append(f"{name}:{more[0]}" if more and name != "other" else name)
    rows["other" if lang in NOT_ON_APPLE else " ".join(forms)].append(lang)
rows["one other"].append("no")
for old, new in {"iw": "he", "in": "id"}.items():
    for langs in rows.values():
        if new in langs and old not in langs: langs.append(old)
lines = []
for forms, langs in sorted(rows.items(), key=lambda r: min(r[1])):
    if forms == "other": continue
    names = " | ".join(f'"{l}"' for l in sorted(set(langs)))
    lines.append(f'        {names} => "{forms}",')
none = " | ".join(f'"{l}"' for l in sorted(set(rows["other"])))
text = f'''/// Plural forms of whole numbers in each language.
/// Made by tools/plurals.py from Unicode CLDR {VERSION.split(".")[0]}. Don't edit by hand.
namespace lostlingo

/// The forms `lang` uses, or "" if CLDR doesn't know the language. `few:3` means the form covers
/// several numbers and 3 is one of them. `other` is listed only if whole numbers use it.
priv fn plural_row(lang: str) -> str {{
    match lang {{
''' + "\n".join(lines) + f'''
        {none} => "other",
        _ => "",
    }}
}}
'''
if "--check" in sys.argv:
    if OUT.read_text() != text: sys.exit("plural.blood is out of date; run python3 tools/plurals.py")
    print("plural.blood matches CLDR", VERSION)
else:
    OUT.write_text(text); print("wrote", OUT)
