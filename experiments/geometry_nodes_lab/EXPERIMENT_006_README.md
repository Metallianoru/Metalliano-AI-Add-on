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

## Blender runtime verification
**Passed by user testing in Blender 3.6.** The corrected geometry produces matching 45-degree miter planes in the frame plane at all four corners. The user confirmed that changing all four parameters updates the dimensions accurately, with reported dimensional precision to hundredths of a millimetre.

## Acceptance checks
1. The script runs in Blender 3.6 without errors — passed.
2. The output contains four frame members with visible 45-degree miter faces at all four corners in Wireframe mode — passed.
3. The miter faces meet cleanly — visual test passed.
4. The four input parameters update the geometry correctly — passed.
5. The outer frame dimensions remain correct when parameters change — passed, user reports precision to 0.01 mm.
6. Changing Profile Width preserves the outside frame dimensions and maintains matching miter faces — passed.
7. Changing Profile Depth updates the member depth correctly — passed.
8. Geometry remains responsive on the target machine — responsive during the reported tests.

## Deferred
Hollow profile integration, mitre cut-length/BOM calculations, fasteners, detachable connections, material assignment, drawings, and production add-on integration are outside this experiment.
