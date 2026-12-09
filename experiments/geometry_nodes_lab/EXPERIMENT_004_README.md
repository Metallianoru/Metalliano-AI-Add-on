# Metalliano Geometry Nodes Lab — Experiment 004

## Purpose
Test a procedural rectangular steel profile with two geometry modes: a lightweight solid outer envelope by default, and an optional hollow section assembled from four wall plates. The hollow mode avoids a mesh Boolean operation in this low-memory prototype.

This experiment is isolated. It does not import, register, or modify the Metalliano production add-on, Studio experiment, or previous lab objects.

## Geometry
- One straight rectangular profile with a Geometry Nodes Boolean input named `Полая модель`.
- Checkbox OFF (default): one lightweight solid outer envelope.
- Checkbox ON: four joined walls (top, bottom, left and right), with the profile open at both ends.
- Both modes use the same outer cross-section dimensions and profile length.
- Wall thickness controls the inner opening in hollow mode.
- Coordinate convention: X = profile length, Y = outer width, Z = outer height.
- The profile is centered at the origin.

## Inputs
| Input | Default | Range |
|---|---:|---:|
| Profile Length (mm) | 700 | 100–2000 |
| Outer Width (mm) | 80 | 30–200 |
| Outer Height (mm) | 60 | 30–200 |
| Wall Thickness (mm) | 4 | 1–10 |
| Полая модель | Off | On / Off |

Keep wall thickness below half of both outer cross-section dimensions. The current UI ranges are broad and are not dynamically constrained.

## Run
Open `experiment_004_hollow_rectangular_profile.py` in Blender 3.6 Text Editor and run it. The script creates `METALLIANO_GN_TEST_HOLLOW_PROFILE_004` and a separate Geometry Nodes group. Earlier experiment objects are left untouched.

## Acceptance checks
1. The script runs without errors in Blender 3.6.
2. With `Полая модель` OFF, the object uses the lightweight solid envelope.
3. Switching `Полая модель` ON produces a hollow profile open at both ends.
4. Switching between modes does not change the outer dimensions or length.
5. In hollow mode, changing wall thickness changes the internal opening only; outer width and height remain unchanged.
6. Changing outer width or height changes the outside section dimensions in both modes.
7. Changing profile length changes only the length in both modes.
8. The checkbox and numeric inputs update interactively in the modifier.

## Blender runtime verification

**Status: passed in Blender 3.6.** The user confirmed that the script builds the geometry correctly; the `Полая модель` checkbox switches between solid and hollow modes; all four numeric inputs (length, outer width, outer height, wall thickness) rebuild the geometry as intended; and increasing wall thickness changes the inner opening while preserving the outside dimensions.

During testing, the Geometry Switch connections were corrected to select the enabled sockets for the `GEOMETRY` data type. The script now validates the required switch and group-output links and prints the resulting connections. The verified script is `experiment_004_hollow_rectangular_profile.py`.

## Deliberately deferred
No mitres, end caps, weld gaps, joining details, structural analysis, BOM extraction, drawings, material assignment, or production add-on integration.
