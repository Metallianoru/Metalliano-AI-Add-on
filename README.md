# Metalliano AI Add-on

**A procedural furniture workflow and engineering drawing exporter for Blender.**

Metalliano AI is an open-source Blender add-on for discovering and running reviewed Python furniture generators, exposing engineering parameters in Blender, presenting a parts specification (BOM), and exporting production drawing sheets in SVG format.

> **Current release:** 0.5.43  
> **Blender compatibility:** 3.6.0 and later (compatibility beyond Blender 3.6 should be verified before relying on it in production).  
> **License:** GNU General Public License v3.0 or later.

## Features

- Browse Python furniture generator scripts from a configurable local library.
- Load matching JSON parameter files and synchronize values with Blender controls.
- Adjust dimensions, frame profiles, longitudinal rails, connections, mounting plates, fasteners, finishes and supports.
- Generate parametric furniture geometry using the selected generator.
- Review an engineering specification / Bill of Materials (BOM), including part quantities, materials, dimensions, profile sections, cut lengths and end-cut angles.
- Export individual-part and assembly drawings as SVG sheets, including orthographic and axonometric views.

The exact available controls and drawing content depend on the selected generator and its specification.

## Language support

The repository is prepared for an international project with English, Spanish and Russian documentation:

- [English](README.md)
- [Español](README.es.md)
- [Русский](README.ru.md)

**Important:** release 0.5.43 currently has a Russian-language Blender interface. English and Spanish interface localization are planned; the translated documentation does not mean those UI translations are already implemented. Internal Python identifiers and JSON parameter keys remain language-independent.

## Installation

### Manual installation (Windows)

1. Download the repository using **Code → Download ZIP** and extract it.
2. Copy the `metalliano_ai` folder into Blender's add-ons directory for the Blender version you use. For Blender 3.6 on Windows, the usual path is:
   `%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons\`
3. Restart Blender.
4. Open **Edit → Preferences → Add-ons**, search for **Metalliano AI**, and enable it.

On other operating systems or Blender versions, use the corresponding user scripts/add-ons directory.

For a distributable add-on ZIP, archive the `metalliano_ai` folder itself so that `metalliano_ai/__init__.py` is at the ZIP root level. The repository ZIP is a source archive and is not the prebuilt add-on package.

## Generator library

The add-on is an interface and workflow layer; furniture geometry is produced by separate Python generator scripts. Set the add-on's script-library directory to a folder containing the generator `.py` files. A matching `.json` file can provide default parameters for each generator.

The add-on does not currently bundle a complete furniture-generator library. Generator scripts and their JSON sidecars must be obtained separately.

## Engineering notes

- Dimensions in the specification describe the finished design geometry; they are not cutting allowances.
- Profile cut length and project-axis length serve different purposes and should not be interchanged.
- SVG exports are vector drawings. They are intended as engineering documentation and should be reviewed before manufacturing.

## Repository layout

```text
metalliano_ai/
  __init__.py
  drawing_export.py
docs/
  en/
  es/
  ru/
translations/
  README.md
LICENSE
README.md
README.es.md
README.ru.md
CHANGELOG.md
```

## Contributing

Bug reports, reproducible examples and pull requests are welcome. Please include the Blender version, add-on version, generator name, parameter values and a concise description of the expected and actual result.

When changing user-visible text, keep internal identifiers and JSON keys stable. New interface strings should be added to the localization workflow rather than translated by changing internal keys.

## License

This project is licensed under the **GNU GPL v3.0 or later**. See [LICENSE](LICENSE).

The license applies to the add-on source code. It does not automatically place user-created furniture models, drawings or other output under the GPL. The Metalliano name and logo are not granted for unrestricted trademark use by this software license.
