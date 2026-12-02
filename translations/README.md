# Interface localization

Metalliano AI Add-on 0.5.44 provides four language modes:

- **Auto** — follows Blender's active interface locale when it is Russian or Spanish; otherwise uses English.
- **English**
- **Español**
- **Русский**

The language selector is available in the Metalliano panel in the 3D Viewport and in the add-on preferences.

## Implementation

- Runtime translations are stored in `metalliano_ai/localization.py`.
- Russian source strings remain stable translation keys for this release.
- The language preference changes only Metalliano's visible interface; it does not change Blender's global language.
- Python identifiers, Blender property identifiers, operator IDs and JSON keys remain language-independent.
- Generator-provided content and external exception text may retain their original language.
- SVG drawing title-block labels are currently kept in Russian; this release localizes the Blender add-on interface.

When adding a visible UI string, add its English and Spanish translations to `_TRANSLATIONS` and wrap the source string with `tr(...)` where it is displayed. Keep formatting placeholders identical across all translations.
