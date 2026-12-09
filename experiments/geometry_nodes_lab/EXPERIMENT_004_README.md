# Metalliano Geometry Nodes Lab — Experiment 004

## Purpose
Test a hollow rectangular steel profile as a procedural Geometry Nodes object. The section is assembled from four wall plates, avoiding a mesh Boolean operation in this low-memory prototype.

This experiment is isolated. It does not import, register, or modify the Metalliano production add-on, Studio experiment, or previous lab objects.

## Geometry
- One straight rectangular hollow profile.
- Four joined walls: top, bottom, left and right.
- The profile is open at both ends.
- The outer cross-section dimensions remain the controlling dimensions.
- Wall thickness is independently adjustable.
- Coordinate convention: X = profile length, Y = outer width, Z = outer height.
- The profile is centered at the origin.

## Inputs
| Input | Default | Range |
|---|---:|---:|
| Profile Length (mm) | 700 | 100–2000 |
| Outer Width (mm) | 80 | 30–200 |
| Outer Height (mm) | 60 | 30–200 |
| Wall Thickness (mm) | 4 | 1–10 |

Keep wall thickness below half of both outer cross-section dimensions. The current UI ranges are broad and are not dynamically constrained.

## Run
Open `experiment_004_hollow_rectangular_profile.py` in Blender 3.6 Text Editor and run it. The script creates `METALLIANO_GN_TEST_HOLLOW_PROFILE_004` and a separate Geometry Nodes group. Earlier experiment objects are left untouched.

## Acceptance checks
1. The script runs without errors in Blender 3.6.
2. The profile is hollow and open at both ends.
3. Changing wall thickness changes the internal opening only; outer width and height remain unchanged.
4. Changing outer width or height changes the outside section dimensions.
5. Changing profile length changes only the length.
6. Wall thickness updates interactively while dragging its slider.

## Deliberately deferred
No mitres, end caps, weld gaps, joining details, structural analysis, BOM extraction, drawings, material assignment, or production add-on integration.
