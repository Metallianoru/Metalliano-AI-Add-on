# Metalliano AI Add-on

**A procedural furniture workflow and engineering drawing exporter for Blender.**

Metalliano AI is an open-source Blender add-on for discovering and running reviewed Python furniture generators, exposing engineering parameters in Blender, presenting a parts specification (BOM), and exporting production drawing sheets in SVG format.

> **Current release:** 0.5.46  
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

**Interface languages in 0.5.46:** Auto (follows Blender's interface language when supported), English, Español and Русский. Choose the language in the Metalliano panel in the 3D Viewport or in the add-on preferences. SVG drawing titles, title blocks, known generated part names, material labels, scale labels and the drawing index are exported in the selected language. Geometry, BOM identifiers and drawing numbers remain language-independent.

## Installation

### Recommended: install the release package

1. Open the [Releases page](https://github.com/Metallianoru/Metalliano-AI-Add-on/releases).
2. Download `Metalliano_AI_Add-on_vX.Y.Z.zip` from the latest release assets. Do not download the automatically generated **Source code** ZIP.
3. In Blender, open **Edit → Preferences → Add-ons → Install from Disk…**.
4. Select the downloaded add-on ZIP and enable **Metalliano AI**.
5. Open the 3D Viewport sidebar with **N** and select the **Metalliano** tab.

### Manual installation from source

1. Download the repository source and extract it.
2. Copy the `metalliano_ai` folder into Blender's user add-ons directory for the Blender version you use. For Blender 3.6 on Windows, the usual path is:
   `%APPDATA%\Blender Foundation\Blender\3.6\scripts\addons\`
3. Restart Blender and enable **Metalliano AI** in **Edit → Preferences → Add-ons**.

The release ZIP is assembled with the required `metalliano_ai` package folder at its root and can be installed directly through Blender's **Install from Disk…** command.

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
  localization.py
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
