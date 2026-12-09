# Metalliano Geometry Nodes Lab — Experiment 003

## Purpose
Extend Experiment 002 by making the upper horizontal cross-member independently adjustable as well. The lower cross-member remains fixed; the middle and upper cross-members each receive their own vertical center-height input.

This is an isolated prototype for Blender 3.6+. It does not import, register, or modify the Metalliano production add-on or the separate Studio experiment.

## Geometry
- Two full-height vertical uprights.
- One fixed lower cross-member.
- One independently adjustable middle cross-member.
- One independently adjustable upper cross-member.
- All three cross-members fit between the uprights and use the same rectangular profile dimensions.
- Coordinate convention: X = frame width, Y = profile depth, Z = frame height.
- Both adjustable heights are measured from the bottom outer face of the frame to the centerline of the relevant cross-member.

## Inputs
| Input | Default | Range |
|---|---:|---:|
| Frame Width (mm) | 700 | 300–1400 |
| Frame Height (mm) | 710 | 300–1200 |
| Upper Cross-member Center Height (mm) | 670 | 100–1100 |
| Profile Width (mm) | 80 | 10–200 |
| Profile Depth (mm) | 60 | 10–200 |
| Cross-member Center Height (mm) | 355 | 100–1100 |

The two adjustable height ranges are broad UI ranges, not collision-aware constraints. During testing, keep both adjustable cross-members clear of each other and of the fixed lower cross-member. The upper member may also be moved away from its default position, so do not assume it remains at the top of the frame.

## Run
Open `experiment_003_two_adjustable_cross_members.py` in Blender 3.6 Text Editor and run it. The script creates a separate object named `METALLIANO_GN_TEST_FRAME_003` and a separate node group. Earlier experiment objects are left in the scene.

Edit the six inputs in the Geometry Nodes modifier. No script re-run is needed for parameter changes.

## Acceptance checks
1. The frame is created without errors in Blender 3.6.
2. The lower cross-member remains fixed.
3. Changing **Cross-member Center Height (mm)** moves only the middle cross-member.
4. Changing **Upper Cross-member Center Height (mm)** moves only the upper cross-member.
5. Moving either adjustable member does not change frame width, frame height, profile dimensions, or the other cross-member.
6. Both adjustable members update interactively while dragging their sliders, without re-running the script.

## Deliberately deferred
No hollow profile walls, mitres, end plates, bolts, BOM extraction, drawings, material assignment, collision-aware limits, or production add-on integration.

## Test results — partially confirmed in Blender 3.6

The script ran successfully and the upper and middle cross-members were confirmed to move independently using their separate Geometry Nodes controls.

The remaining acceptance checks (fixed lower member, unchanged frame/profile dimensions, collision behavior, and continuous viewport response while dragging) have not yet been explicitly reported and remain to be verified if needed.
