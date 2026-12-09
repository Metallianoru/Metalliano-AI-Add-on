# Metalliano Geometry Nodes Lab — Experiment 002

## Purpose
Extend Experiment 001 with a third horizontal cross-member between the two uprights. Its vertical center position is exposed as an independent Geometry Nodes input.

This is an isolated prototype for Blender 3.6+. It does not import, register, or modify the Metalliano production add-on or the separate Studio experiment.

## Geometry
- Two full-height vertical uprights.
- Fixed top and bottom cross-members.
- One additional adjustable middle cross-member.
- All three cross-members fit between the uprights and use the same rectangular profile dimensions.
- Coordinate convention: X = frame width, Y = profile depth, Z = frame height.
- The adjustable parameter is measured from the bottom outer face of the frame to the centerline of the middle cross-member.

## Inputs
| Input | Default | Range |
|---|---:|---:|
| Frame Width (mm) | 700 | 300–1400 |
| Frame Height (mm) | 710 | 300–1200 |
| Profile Width (mm) | 80 | 10–200 |
| Profile Depth (mm) | 60 | 10–200 |
| Cross-member Center Height (mm) | 355 | 100–1100 |

The cross-member height range is a broad UI range, not a collision-aware constraint. Keep the middle cross-member clear of the fixed top and bottom members during this experiment.

## Run
Open `experiment_002_adjustable_cross_member.py` in Blender 3.6 Text Editor and run it. The script creates a separate object named `METALLIANO_GN_TEST_FRAME_002` and a separate node group. Experiment 001 is left in the scene.

Edit the five inputs in the Geometry Nodes modifier. No re-run is needed for parameter changes.

## Acceptance checks
1. The middle cross-member appears between the uprights.
2. Changing Cross-member Center Height moves only the middle cross-member vertically.
3. Frame width, frame height, and profile dimensions remain unchanged.
4. The middle cross-member remains centered and spans between the uprights.
5. The script runs without errors in Blender 3.6.

## Deliberately deferred
No hollow profile walls, mitres, end plates, bolts, BOM extraction, drawings, material assignment, collision-aware limits, or production add-on integration.

## Test results — passed in Blender 3.6

The prototype was run successfully in Blender 3.6 without errors. All five Geometry Nodes inputs were visible in the modifier.

The middle cross-member was moved by changing **Cross-member Center Height (mm)** from 355 mm to 450 mm. Only the middle cross-member moved upward; the frame dimensions and the positions of the fixed top and bottom cross-members remained unchanged.

**Real-time interaction confirmed:** while dragging the Geometry Nodes slider, the middle cross-member updated continuously in the viewport. No script re-run was required.

Acceptance checks 1–5 passed.
