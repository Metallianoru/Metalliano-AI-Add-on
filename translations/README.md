# Localization

The add-on is being prepared for three interface languages:

- `en` — English
- `es` — Spanish
- `ru` — Russian

## Current status

In version 0.5.43, user-visible Blender interface strings are primarily Russian. English and Spanish interface translations are not yet implemented. This directory documents the intended localization area; it does not contain completed translation catalogs.

## Rules for future localization

1. Keep Python identifiers, Blender property identifiers, operator IDs and JSON keys language-independent.
2. Translate only user-visible labels, descriptions, menu entries, status messages and documentation.
3. Use Blender's supported translation registration mechanism and stable context/key pairs.
4. Keep English as the source language for new translation entries.
5. Do not silently change parameter semantics while translating labels.
6. Verify all three languages in Blender before marking a release as fully localized.

Suggested future layout:

```text
translations/
  en.py
  es.py
  ru.py
```
