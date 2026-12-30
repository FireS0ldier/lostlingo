# LostLingo

[![CI](https://github.com/FireS0ldier/lostlingo/actions/workflows/ci.yml/badge.svg)](https://github.com/FireS0ldier/lostlingo/actions/workflows/ci.yml)
[![BloodPkg](https://bloodpkg.org/badge/fires0ldier/lostlingo.svg)](https://bloodpkg.org/pkg/fires0ldier/lostlingo/)

A linter for Xcode String Catalogs (`.xcstrings`). It finds translations that are missing, empty or broken before your users do.

```text
$ lostlingo example
example/Broken.xcstrings:4: error: "%lld days left" [de]: the plural has no "other" form (plural-other)
example/Broken.xcstrings:15: error: "%@ sent %lld photos" [de]: argument 1 is %@ in the source, but a whole number such as %lld here (placeholder)
example/Broken.xcstrings:15: error: "%@ sent %lld photos" [de]: argument 2 is a whole number such as %lld in the source, but %@ here (placeholder)
example/Broken.xcstrings:20: warning: "Cancel" [de]: marked for review (needs-review)
example/Broken.xcstrings:25: error: "Delete account" [de]: no translation (missing)
1 file, 4 errors, 1 warning
```

The second message is the kind that matters most: Swift would read a number as an object there, and the app can crash, but only in German.

LostLingo is one small program without dependencies. It needs no Xcode, so it also runs on Linux.

## Install

On a Mac with Apple silicon:

```sh
curl -fsSL https://github.com/FireS0ldier/lostlingo/releases/download/v0.2.0/lostlingo-0.2.0-macos-arm64.tar.gz | tar -xz
sudo mv lostlingo-0.2.0-macos-arm64/lostlingo /usr/local/bin/
```

For Linux, take `linux-x86_64` or `linux-arm64` instead of `macos-arm64`. All files and their checksums are on the [releases page](https://github.com/FireS0ldier/lostlingo/releases). There is no download for Macs with an Intel chip; [build it from source](#development) there.

## Use

```sh
lostlingo                        # every catalog below the current folder
lostlingo MyApp/Localizable.xcstrings
lostlingo --languages de,fr      # each key must have German and French
lostlingo --ignore stale         # skip a rule
lostlingo --exclude Tests        # skip a folder
lostlingo --strict               # warnings fail too
lostlingo --format json          # or sarif, or github
```

Without `--languages`, each key needs every language that appears in its file. Keys marked "Don't translate" are skipped. So are `Pods`, `Carthage`, `DerivedData`, `build`, `node_modules` and hidden folders.

The exit code is 0 without errors, 1 with errors, and 2 if a file couldn't be read or an option was wrong.

### Start with an old project

If there are many problems already, write them down once and commit the file. From then on only new ones are reported.

```sh
lostlingo --baseline lostlingo-baseline.json --write-baseline
lostlingo --baseline lostlingo-baseline.json
```

A problem counts as known by its file, rule, language and key, so it doesn't matter if lines move. Run it from the same folder each time, because the file paths are part of it.

### Settings file

`.lostlingo.json` in the current folder saves you the options. Every setting is optional, and options on the command line win.

```json
{
  "paths": ["MyApp"],
  "languages": ["de", "fr"],
  "ignore": ["stale"],
  "ignoreKeys": ["debug.*"],
  "exclude": ["Tests", "Demo/*.xcstrings"],
  "strict": false,
  "baseline": "lostlingo-baseline.json"
}
```

## GitHub Actions

Problems show up as annotations on the pull request. GitHub displays at most ten errors and ten warnings per step; the log has all of them.

```yaml
jobs:
  strings:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4
      - uses: FireS0ldier/lostlingo@v0.2.0
        with:
          args: --languages de,fr MyApp
```

To see the findings under Security → Code scanning, add `sarif-file: lostlingo.sarif` and upload that file with `github/codeql-action/upload-sarif`.

## pre-commit

With [pre-commit](https://pre-commit.com), changed catalogs are checked before each commit:

```yaml
repos:
  - repo: https://github.com/FireS0ldier/lostlingo
    rev: v0.2.0
    hooks:
      - id: lostlingo
```

## Rules

| Rule | Level | Finds |
|---|---|---|
| `missing` | error | a language without a translation, or one still marked as new |
| `empty` | error | an empty translation |
| `placeholder` | error | placeholders that are missing, added, or of another kind or name than in the source |
| `percent` | error | a bare `%` in a text with placeholders, as in "%lld, 100% sicher", which can crash; it must be `%%` |
| `substitution` | error | `%#@name@` without a substitution of that name |
| `plural-other` | error | a plural without the `other` form |
| `app-name` | error | a Siri phrase without `${applicationName}` |
| `token` | error | an App Intents token such as `${target}` that is missing or unknown |
| `duplicate-key` | error | a key that occurs twice, often after a merge |
| `plural-form` | warning | a missing plural form the language uses, such as `few` in Polish |
| `plural-number` | warning | a form that hides its number although it covers several, such as Russian `one` for 1, 21 and 31 |
| `needs-review` | warning | a translation marked for review |
| `stale` | warning | a key Xcode no longer finds in the code |
| `whitespace` | warning | a space or line break at the start or end that differs from the source |

What is left alone on purpose:

- Plural forms for a single number may leave it out, as in "1 day". French `one` also covers 0, but that isn't reported.
- Keys without words, such as `%@`, need no translation. Neither do variants of the source language, such as British English, if the key itself is the text.
- A `%` in a text without placeholders is a percent sign.

The plural forms come from [Unicode CLDR](https://cldr.unicode.org) 49. The rules were tried on 105 catalogs from 32 open-source projects, and findings that turned out to be wrong led to fixes.

## Limits

- It reads String Catalogs only. It doesn't look at your Swift code or at old `.strings` files.
- Two placeholders of the same kind in swapped order can't be told apart unless they are numbered, as in `%1$@`, or named, as in `%(name)@`.
- It doesn't judge whether a translation is any good.
- It never changes your files.

## Other tools

LostLingo isn't the only one, and another tool may suit you better. As of December 2026:

- [xcstrings-lint](https://github.com/thatswiftguy/xcstrings-lint) is a GitHub Action. It also reads `.strings` and `.stringsdict`, compares a pull request with its base branch without a baseline file, comments on the pull request, and can require a percentage per language. LostLingo has none of that. LostLingo also runs on your Mac and before each commit, and writes JSON and SARIF.
- [polygo](https://github.com/Na5co/polygo) does much more. It handles many formats besides String Catalogs, has more checks, repairs some mistakes and can translate. It has a baseline, SARIF and pre-commit too. LostLingo is the smaller choice if you only want to check String Catalogs.
- [xcstringslint](https://github.com/nicorichard/xcstringslint) lets you require languages and states for each key. It doesn't compare placeholders.

## Development

LostLingo is written in [Blood](https://github.com/anomalyco/blood), a young language that still changes, so the version is pinned to 0.0.26. With that version installed:

```sh
git clone https://github.com/FireS0ldier/lostlingo && cd lostlingo
blood check && blood lint && blood test
mkdir -p dist && blood build lostlingo.main --release -o dist/lostlingo && tools/e2e.sh dist/lostlingo
```

- `tools/mutate.py dist/lostlingo YOUR.xcstrings` plants mistakes in copies of a real catalog and checks that each one is found.
- `tools/plurals.py` writes `plural.blood` from the Unicode data.
- A tag such as `v0.2.0` builds and publishes a release.

Found a false alarm? Please [open an issue](https://github.com/FireS0ldier/lostlingo/issues) with the entry from your catalog.

## License

[MIT](LICENSE)
