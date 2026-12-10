# Metalliano Geometry Nodes Lab — Experiment 007

## Purpose
Test the basic kinematics of a single hinge using two rigid rectangular-profile segments. The second segment turns 90 degrees in the side-frame plane (X-Z), around the Y axis.

This is a geometry and transform test only. It is not a physical hinge design and does not include plates, bolts, pins, welds, clearances, or load-bearing validation.

## Construction
- Two equal rectangular-profile segments meet at one end.
- The fixed segment extends along +X from the hinge origin.
- The moving segment extends along +Z after a -90-degree rotation around Y.
- The meeting point is the origin (0, 0, 0).
- The moving segment is transformed as a rigid object; its cross-section is not deformed.
- Both segments are joined into one evaluated Geometry Nodes output.

## Inputs
| Input | Default | Range |
|---|---:|---:|
| Segment Length (mm) | 700 | 100–1400 |
| Profile Width (mm) | 80 | 20–200 |
| Profile Depth (mm) | 60 | 20–200 |

The hinge angle is fixed at 90 degrees in this experiment. Adjustable angle control is deferred to Experiment 008.

## Run
Open `experiment_007_single_hinge_90deg.py` in Blender 3.6 Text Editor and run it. The script creates `METALLIANO_GN_TEST_SINGLE_HINGE_007`.

## Runtime verification status
**Not yet tested in Blender.** The node graph has been created and committed to the isolated Geometry Nodes Lab branch. GitHub file creation is not a runtime test.

## Acceptance checks
1. The script runs in Blender 3.6 without errors.
2. Two distinct rigid segments are visible and meet at the origin.
3. The fixed segment lies along +X; the moving segment lies along +Z.
4. The moving segment is rotated in the X-Z plane around Y, not around the viewer-facing axis.
5. The segments retain a constant rectangular cross-section.
6. Segment Length changes both segment lengths while keeping the hinge point fixed.
7. Profile Width and Profile Depth update both sections consistently.
8. No visible gap appears at the meeting point at default settings.

## Deferred
Variable hinge angle, horizontal-plan folding, a physical hinge assembly, collision checks, structural analysis, hollow profile integration, BOM, drawings, and production add-on integration are outside this experiment.
