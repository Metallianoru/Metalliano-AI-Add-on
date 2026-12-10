# Metalliano Geometry Nodes Lab — Experiment 009

## Purpose
Test a real geometric mating cut for two rectangular profile members meeting as an angled welded corner joint.

Unlike Experiment 008, the two members are not merely joined at a shared reference point. Each solid member is clipped by one common miter plane. The fixed member occupies one side of the plane and the angled member occupies the opposite side, so their cut faces are intended to coincide without volumetric overlap.

The joint is a welded connection. No hinge, pin, leaf, or moving hardware is represented.

## Initial scope
- Two equal rectangular **solid-envelope** profile members.
- Fixed member along +X.
- Second member rotates in the X-Z plane from +X toward +Z.
- One shared planar miter cut, located on the internal angle bisector.
- Both pieces remain separate mesh islands in one Geometry Nodes output.
- Inputs: Segment Length, Profile Width, Profile Depth, Joint Angle.
- Joint angle range: 15–165 degrees.

This first prototype deliberately uses solid rectangular envelopes. Hollow walls, weld bevel/preparation, weld beads, distortion, collision analysis, strength analysis, BOM, drawings, and production integration are deferred.

## Geometric method
The centreline directions are:
- Fixed: u1 = (1, 0, 0)
- Moving: u2 = (cos θ, 0, sin θ)

The common miter plane passes through the shared origin and has a normal parallel to u1 − u2. The fixed member is intersected with the positive half-space; the moving member is intersected with the negative half-space. Both Boolean intersections use the same plane.

## Experiment stages

- **009A — placement baseline:** passed. Confirms the two profile axes, common origin, adjustable angle, and fixed-member placement.
- **009B — first Boolean miter:** script ran in Blender without errors and angle changes rebuilt the geometry. The user observed protruding stock edges at the origin, so this is a partial result, not an accepted joint.
- **009C — inward stock extension:** adds an angle-aware extension behind the common origin before applying the same complementary Boolean cuts. The extension is calculated as profile_width / (2 × tan(joint_angle / 2)) plus a 2 mm Boolean margin. Both far ends are intended to remain at their original 009A positions.

## Run
Open `experiment_009c_welded_joint_miter_extended.py` in Blender 3.6 Text Editor and run it. The script creates `METALLIANO_GN_TEST_WELDED_MITER_009C`.

## Runtime verification status
**009C is not yet tested in Blender 3.6.** A successful script run and visual inspection are required before this stage can be marked passed.

## First test sequence
1. Run the script and confirm that it completes without errors.
2. Inspect the default 90-degree joint. Confirm that the two cut faces meet on one planar interface, with no visible gap and no volumetric overlap.
3. Confirm that the two members remain separate mesh islands in the output.
4. Change Joint Angle to 60 degrees, then 120 degrees. Confirm that the mating plane remains common and both cut faces continue to meet.
5. Change Segment Length, Profile Width, and Profile Depth individually. Confirm that the joint rebuilds and the cut faces remain coincident.

Do not proceed to hollow profiles or weld preparation until the basic solid-envelope joint passes.

## Known limitations / questions for later stages
- Boolean robustness at extreme angles and very small/large profile-to-length ratios is not established.
- The prototype does not model tube wall thickness or internal cavities.
- A planar miter is a first controlled joint type, not a universal solution for every welded frame topology.
- Manufacturing feasibility, weld access, weld preparation, distortion, and structural performance are not evaluated.
