# Changelog

All notable changes to Metalliano AI Add-on are documented here.


## [0.5.46] - 2026-12-03

- Localized SVG drawing title blocks, assembly drawing titles, scale labels and material labels using the selected add-on language.
- Localized generated part names for the current industrial dining table generator in individual detail sheets.
- Localized the drawing index CSV headers and material values.
- Kept geometry, visibility calculations, BOM identifiers, drawing numbers and language-independent output filenames unchanged.

## [0.5.45] - 2026-12-03

- Hardened Blender Scene-property registration by removing existing Metalliano properties before registering replacements.
- Made property cleanup safe when registration or unregistration is repeated or partially completed.
- Cleared dynamic enum item caches during unregistration to avoid stale references in Blender 3.6.
- No generator geometry, BOM calculation or drawing-export behavior changed.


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
