# Metalliano Geometry Nodes Lab — Experiment 008

## Purpose
Extend Experiment 007 with an adjustable relative angle between two rigid profile sections. The moving rectangular-profile segment rotates in the X-Z plane around a shared geometric reference point.

**Terminology note:** the “hinge” is only a kinematic reference used to describe and control the angle in this experiment. It does not represent a physical hinge or moving hardware. In the intended Metalliano product, the profile sections will form a fixed welded joint.

This is a geometry and transform test only. It does not yet validate a manufacturable welded joint, mating cuts, weld preparation, weld access, distortion, or structural strength.

## Construction
- The fixed segment extends along +X from the shared reference point.
- The moving segment starts from the same reference point and rotates from +X toward +Z.
- The rotation axis is Y.
- The user-facing angle is measured in degrees from 0 to 90.
- The Geometry Nodes transform uses the negative Y Euler rotation so positive UI angles move the segment toward +Z.
- The moving segment centre is positioned using cosine and sine of the angle, keeping its near end at the shared reference point.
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
**Partially verified in Blender 3.6.** The user ran the script without errors and confirmed the initial 90-degree arrangement.

The user then tested angles of 45, 30, and 15 degrees. At each tested angle:
- the moving segment changed its inclination as expected;
- the fixed segment remained in place;
- the shared geometric reference point did not move.

The user also changed the other exposed geometry parameters and confirmed that the geometry rebuilds correctly while retaining the fixed reference point.

The 60-degree angle has not yet been explicitly reported as tested. The experiment remains open until that check is completed and the tested angle range is recorded.

## Acceptance checks
1. The script runs in Blender 3.6 without errors. **Passed.**
2. At 90 degrees, the geometry matches the basic arrangement from Experiment 007. **Passed.**
3. At 15, 30, and 45 degrees, the moving segment rotates to the corresponding angle. **Passed.**
4. At 60 degrees, the moving segment rotates to the corresponding angle. **Not yet confirmed.**
5. The moving segment rotates around the shared geometric reference point, not around its own centre. **Passed at the tested angles.**
6. The common reference point remains fixed at every tested angle. **Passed at the tested angles.**
7. Both segments retain a constant rectangular cross-section. **Confirmed by the user during parameter checks.**
8. Segment Length, Profile Width, and Profile Depth continue to update both sections consistently. **Passed.**

## Deferred
Negative angles, folding in the horizontal plan (rotation around Z), welded-joint mating geometry, weld preparation and access, distortion considerations, collision checks, structural analysis, hollow profile integration, BOM, drawings, and production add-on integration are outside this experiment.
