# Metalliano Geometry Nodes Lab — Experiment 008

## Purpose
Extend Experiment 007 with an adjustable hinge angle. The moving rectangular-profile segment rotates in the X-Z plane around the Y axis while the shared hinge origin remains fixed.

This is a geometry and transform test only. It is not a physical hinge design and does not include plates, bolts, pins, welds, clearances, or load-bearing validation.

## Construction
- The fixed segment extends along +X from the hinge origin.
- The moving segment starts from the same hinge origin and rotates from +X toward +Z.
- The hinge axis is Y.
- The user-facing angle is measured in degrees from 0 to 90.
- The Geometry Nodes transform uses the negative Y Euler rotation so positive UI angles move the segment toward +Z.
- The moving segment centre is positioned using cosine and sine of the angle, keeping its near end at the hinge origin.
- Both sections retain the same rectangular cross-section and are joined into one Geometry Nodes output.

At 0 degrees the two segments are collinear and overlap. This is expected for the kinematic test; use angles above 0 degrees to inspect the two sections separately.

## Inputs
| Input | Default | Range |
|---|---:|---:|
| Segment Length (mm) | 700 | 100–1400 |
| Profile Width (mm) | 80 | 20–200 |
| Profile Depth (mm) | 60 | 20–200 |
| Hinge Angle (deg) | 90 | 0–90 |

## Run
Open `experiment_008_adjustable_hinge.py` in Blender 3.6 Text Editor and run it. The script creates `METALLIANO_GN_TEST_ADJUSTABLE_HINGE_008`.

## Runtime verification status
**Not yet tested in Blender.** The script has been added to the isolated Geometry Nodes Lab branch. Code creation and GitHub commits do not count as Blender runtime verification.

## Acceptance checks
1. The script runs in Blender 3.6 without errors.
2. At 90 degrees, the geometry matches the basic arrangement from Experiment 007.
3. At 15, 30, 45, and 60 degrees, the moving segment rotates to the corresponding angle.
4. The moving segment rotates around the shared hinge origin, not around its own centre.
5. The common hinge point remains fixed at every tested angle.
6. Both segments retain a constant rectangular cross-section.
7. Segment Length, Profile Width, and Profile Depth continue to update both sections consistently.

## Deferred
Negative angles, folding in the horizontal plan (rotation around Z), physical hinge hardware, mating-face design, collision checks, structural analysis, hollow profile integration, BOM, drawings, and production add-on integration are outside this experiment.
