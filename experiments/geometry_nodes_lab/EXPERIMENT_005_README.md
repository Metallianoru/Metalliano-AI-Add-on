# Metalliano Geometry Nodes Lab — Experiment 005

## Purpose
Build a rectangular frame from four separate rectangular profile members using Blender 3.6 Geometry Nodes. This is the first assembly test after the independently verified side-frame and profile experiments.

The experiment is isolated and does not modify the production add-on, BOM, drawing exporter, or Studio experiment.

## Initial construction
- Two full-height vertical uprights.
- One upper and one lower horizontal cross-member.
- Horizontal members fit between the inner faces of the uprights.
- The four members are joined into one evaluated output geometry, while remaining separate generated components in the node graph.
- Frame is centered around X=0; its base is at Z=0.
- X = frame width, Y = profile depth, Z = frame height.

## Inputs
| Input | Default | Range |
|---|---:|---:|
| Frame Width (mm) | 700 | 300–1400 |
| Frame Height (mm) | 710 | 300–1200 |
| Profile Width (mm) | 80 | 20–200 |
| Profile Depth (mm) | 60 | 20–200 |

## Run
Open `experiment_005_rectangular_frame.py` in Blender 3.6 Text Editor and run it. The script creates `METALLIANO_GN_TEST_RECTANGULAR_FRAME_005`.

## Blender runtime verification

**The initial runtime checks and the four-parameter interface test passed in Blender 3.6.** The user confirmed that the script runs without errors, creates the expected frame, and all four inputs (frame width, frame height, profile width, profile depth) update the geometry as intended.

**Corner/interface integrity passed.** The user changed all four parameters and confirmed that the horizontal cross-members continue to meet the inner faces of the uprights correctly, without visible gaps or intersections.

The construction, parameter response, and member-to-member fit are therefore confirmed. Other acceptance checks, such as a separate bounding-dimension audit and performance assessment, have not been recorded as completed.

## Acceptance checks
1. The script runs without errors and creates visible geometry — passed.
2. The frame contains two uprights and two cross-members — passed by visual inspection.
3. Changing frame width changes the frame width and cross-member span — passed.
4. Changing frame height changes the frame height — passed.
5. Changing profile width and profile depth changes the member section as intended — passed.
6. Members remain correctly aligned and joined at their intended interfaces — passed for all four parameter changes.
7. Inputs update interactively in the modifier — parameter response confirmed; continuous slider-drag behavior not separately recorded.

## Deferred
Hollow profile integration, mitres, fasteners, detachable connections, material assignment, BOM extraction, drawings, and production add-on integration are not part of this first assembly test.
