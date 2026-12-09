# Metalliano Geometry Nodes Lab — Experiment 006

## Purpose
Create a rectangular frame from four rectangular-profile members with 45-degree mitered ends at all four corners. This follows Experiment 005 and tests corner geometry while keeping the production add-on isolated.

## Construction
- Two full-height vertical uprights and two full-width horizontal cross-members.
- Each member is generated from a cube primitive.
- The eight cube vertices are repositioned by Geometry Nodes fields to form planar 45-degree miter faces.
- No Boolean cutters are used.
- The four members are joined into one evaluated output geometry.
- The frame remains centered around X=0 with its base at Z=0.
- Intended outside dimensions remain controlled by Frame Width and Frame Height.

## Inputs
| Input | Default | Range |
|---|---:|---:|
| Frame Width (mm) | 700 | 300–1400 |
| Frame Height (mm) | 710 | 300–1200 |
| Profile Width (mm) | 80 | 20–200 |
| Profile Depth (mm) | 60 | 20–200 |

## Run
Open `experiment_006_mitered_rectangular_frame.py` in Blender 3.6 Text Editor and run it. The script creates `METALLIANO_GN_TEST_MITERED_FRAME_006`.

## Runtime verification status
**Not yet tested in Blender.** The script and node graph have been added to the isolated Geometry Nodes Lab branch. Successful creation of the GitHub file is not a Blender runtime test.

## Acceptance checks
1. The script runs in Blender 3.6 without errors.
2. The output contains four frame members with visible 45-degree miter faces at all four corners in Wireframe mode.
3. The miter faces meet cleanly without visible gaps or excessive intersections.
4. The four input parameters update the geometry correctly.
5. The outer frame dimensions remain equal to the requested width and height.
6. Changing Profile Width preserves the outside frame dimensions and maintains matching miter faces.
7. Changing Profile Depth changes only the depth of the members.
8. The geometry remains responsive on the target machine.

## Deferred
Hollow profile integration, mitre cut-length/BOM calculations, fasteners, detachable connections, material assignment, drawings, and production add-on integration are outside this experiment.
