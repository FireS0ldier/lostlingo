# Changes

## 0.2.0

The first release with ready-made downloads, for macOS (Apple silicon) and Linux (x86-64 and arm64).

New:

- `.lostlingo.json` holds the settings of a project.
- `--baseline` hides known problems, so only new ones are reported.
- `--format json` and `--format sarif`, and `sarif-file` in the GitHub Action.
- `--exclude` skips files and folders, `--ignore-keys` skips keys.
- A hook for [pre-commit](https://pre-commit.com).
- The GitHub Action downloads a small program instead of the whole Blood compiler.
- New rules: `percent`, `plural-number`, `token` and `duplicate-key`.
- Named placeholders such as `%(count)lld` are understood.

Fixed, after trying it on the catalogs of well-known open-source apps:

- Plural forms follow Unicode CLDR 49 for every language it lists.
- "25%-ot" is no longer taken for a placeholder if the text has no placeholders.
- A translation may use an argument that only the key names.
- A substitution that never shows its number may be left out.
- Chinese, Japanese and similar languages may drop a space at the edge of a text.
- Texts without words, such as `%@`, need no translation.
- In Polish, Russian, Ukrainian and Belarusian, `other` may stand in for one missing form.
- The line number is right for keys that are named like a JSON field, such as `state`.

## 0.1.0

The first version.
