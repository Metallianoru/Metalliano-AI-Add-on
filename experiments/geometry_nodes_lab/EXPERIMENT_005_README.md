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

**Initial runtime checks passed in Blender 3.6.** The user confirmed that the script runs without errors, creates a frame visually matching the established Experiment 001 construction, and all four inputs (frame width, frame height, profile width, profile depth) update the geometry as intended. Detailed corner/interface inspection and any additional acceptance checks remain pending.

## Acceptance checks
1. The script runs without errors and creates visible geometry.
2. The frame contains two uprights and two cross-members.
3. Changing frame width changes only the X dimension and cross-member span.
4. Changing frame height changes only the Z dimension.
5. Changing profile width and profile depth changes the member section without changing the requested outer frame width and height.
6. Members remain correctly aligned and joined at their intended interfaces.
7. Inputs update interactively in the modifier.

## Deferred
Hollow profile integration, mitres, fasteners, detachable connections, material assignment, BOM extraction, drawings, and production add-on integration are not part of this first assembly test.
