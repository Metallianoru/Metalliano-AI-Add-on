# Changelog

All notable changes to Metalliano AI Add-on are documented here.

## [0.5.44] - 2026-12-02

- Added selectable interface languages: Auto, English, Español and Русский.
- Auto follows Blender's active locale when Russian or Spanish is detected; English is the fallback.
- Added English and Spanish translations for the engineering panel, BOM display, controls and common operator messages.
- Added the language selector to the 3D Viewport Metalliano panel and add-on preferences.
- Added `metalliano_ai/localization.py` to the installable release package.
- Internal identifiers and JSON parameter keys remain unchanged.

## [0.5.43] - 2026-12-02

- Published the current add-on source as a standalone repository.
- Includes the engineering parameter panel and generator-library browser.
- Includes BOM/specification display and SVG production drawing export.
- Includes single and paired longitudinal rail controls.
- Initial public repository structure and multilingual documentation scaffold.

### Localization status

- Russian: current Blender interface language.
- English: documentation available; interface translation planned.
- Spanish: documentation available; interface translation planned.

## Release packaging

- GitHub Actions validates Python syntax and the add-on version.
- A tag matching the add-on version (for example, `v0.5.43`) builds the installable ZIP and publishes a GitHub Release.
- The release includes a SHA-256 checksum file.
