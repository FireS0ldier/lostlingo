# LostLingo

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

LostLingo is one small program written in [Blood](https://github.com/anomalyco/blood). It needs no Xcode, so it also runs on Linux.

## Install

There are no ready-made downloads yet. With Blood 0.0.26 installed:

```sh
git clone https://github.com/FireS0ldier/lostlingo && cd lostlingo
mkdir -p dist && blood build lostlingo.main -o dist/lostlingo
```

## Use

```sh
lostlingo                        # every catalog below the current folder
lostlingo MyApp/Localizable.xcstrings
lostlingo --languages de,fr      # each key must have German and French
lostlingo --ignore stale         # skip a rule
lostlingo --strict               # warnings fail too
```

Without `--languages`, each key needs every language that appears in its file. Keys marked "Don't translate" are skipped. So are `Pods`, `Carthage`, `DerivedData`, `build`, `node_modules` and hidden folders.

The exit code is 0 without errors, 1 with errors, and 2 if a file couldn't be read or an option was wrong.

## GitHub Actions

Problems show up next to the changed lines of a pull request. The first step builds LostLingo, which downloads the Blood compiler (about 140 MB).

```yaml
jobs:
  strings:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4
      - uses: FireS0ldier/lostlingo@main
        with:
          args: --languages de,fr MyApp
```

## Rules

| Rule | Level | Finds |
|---|---|---|
| `missing` | error | a language without a translation, or one still marked as new |
| `empty` | error | an empty translation |
| `placeholder` | error | placeholders that are missing, added or of another kind than in the source |
| `substitution` | error | `%#@name@` without a substitution of that name |
| `plural-other` | error | a plural without the `other` form |
| `app-name` | error | a Siri phrase without `${applicationName}` |
| `plural-form` | warning | a plural form the language uses, such as `few` in Polish |
| `needs-review` | warning | a translation marked for review |
| `stale` | warning | a key Xcode no longer finds in the code |
| `whitespace` | warning | a space or line break at the start or end that differs from the source |

Plural forms other than `other` may leave out a placeholder, as in "1 day".

## Limits

- It reads catalogs only. It doesn't look at your Swift code or at old `.strings` files.
- Two placeholders of the same kind in swapped order can't be told apart unless they are numbered, as in `%1$@`.
- It doesn't judge whether a translation is any good.

## Development

```sh
blood check && blood lint && blood test
mkdir -p dist && blood build lostlingo.main -o dist/lostlingo && tools/e2e.sh dist/lostlingo
```

`tools/mutate.py dist/lostlingo YOUR.xcstrings` plants mistakes in copies of a real catalog and checks that each one is found.

## License

[MIT](LICENSE)
