# Geometry Nodes Lab — Experiment 001

## Purpose

Explore Blender 3.6 Geometry Nodes as a procedural geometry engine for Metalliano, without changing the production add-on or its Python furniture generators.

## Isolation

- Branch: `experiment/geometry-nodes-lab`
- Baseline: stable tag `v0.5.46`
- Production add-on files are not modified by this experiment.
- The Studio experiment remains separate.
- Nothing from this lab is promoted to production without Blender runtime tests and an explicit review.

## Experiment index

- **Experiment 001 — Basic side frame:** passed. Four independent geometry parameters were tested in Blender 3.6.
- **Experiment 002 — Adjustable middle cross-member:** passed. The fifth parameter moves only the middle cross-member; the viewport updates continuously while dragging the slider. See [EXPERIMENT_002_README.md](EXPERIMENT_002_README.md).
- **Experiment 003 — Two adjustable cross-members:** Blender runtime test passed for independent movement of the middle and upper members. The middle and upper cross-members have independent height inputs while the lower member remains fixed. See [EXPERIMENT_003_README.md](EXPERIMENT_003_README.md).
- **Experiment 004 — Parametric rectangular profile:** passed in Blender 3.6. The `Полая модель` checkbox switches between a lightweight solid envelope and a four-wall open-ended hollow section. Length, outer width, outer height, and wall thickness were all tested; wall thickness changes the inner opening without changing outer dimensions. See [EXPERIMENT_004_README.md](EXPERIMENT_004_README.md).
- **Experiment 005 — Four-member rectangular frame:** construction, all four geometry parameters, and correct member-to-member contact verified in Blender 3.6. See [EXPERIMENT_005_README.md](EXPERIMENT_005_README.md).
- **Experiment 006 — 45-degree mitered rectangular frame:** passed in Blender 3.6. All four corners have matching 45-degree miter planes; all four parameters and dimensional accuracy were confirmed by the user. See [EXPERIMENT_006_README.md](EXPERIMENT_006_README.md).
- **Experiment 007 — Single 90-degree angle between two profile sections:** passed in Blender 3.6. Both rigid sections were confirmed at 90 degrees; Segment Length, Profile Width, and Profile Depth were tested individually. Both sections update consistently and the shared geometric reference point remains fixed. The “hinge” is conceptual only; the intended physical connection is welded. See [EXPERIMENT_007_README.md](EXPERIMENT_007_README.md).
- **Experiment 008 — Adjustable angle between two profile sections:** passed in Blender 3.6. The script runs; 90, 60, 45, 30, and 15 degree configurations were checked, as were the other geometry parameters. The shared geometric reference point remained fixed at all tested angles. The “hinge” is a kinematic reference only; the intended physical connection is welded. See [EXPERIMENT_008_README.md](EXPERIMENT_008_README.md).
- **Experiment 009 — Parametric mitered welded corner joint:** 009A placement baseline passed; 009B Boolean trimming ran successfully but left protruding stock edges at the origin; 009C adds angle-aware inward stock extension while preserving the original far-end positions. 009C is awaiting Blender 3.6 runtime verification. Two equal solid-envelope profile members are clipped by a shared angle-bisector plane. Hollow walls and weld preparation are deferred. See [EXPERIMENT_009_README.md](EXPERIMENT_009_README.md).

## Experiment 001: dining-table side frame

Build one rectangular steel-profile side frame as a Geometry Nodes modifier.

### Initial exposed parameters

| Parameter | Default | Initial range | Meaning |
|---|---:|---:|---|
| Frame width | 700 mm | 300–1400 mm | Overall outside width |
| Frame height | 710 mm | 300–1200 mm | Overall outside height |
| Profile width | 80 mm | 10–200 mm | Profile dimension in the frame plane |
| Profile depth | 60 mm | 10–200 mm | Profile dimension perpendicular to the frame plane |

The first prototype uses four solid rectangular members: two uprights and two cross-members. This deliberately isolates dimensional control and node evaluation before adding mitres, hollow sections, plates, bolts or BOM extraction.

### Coordinate convention

- X: frame width.
- Y: profile depth.
- Z: frame height.
- Frame is centered around X=0.
- Bottom of the frame rests at Z=0.
- The four members meet without overlap gaps.
- Dimensions are in millimetres at the user interface; the implementation converts them to Blender metres.

### Acceptance checks

1. A Geometry Nodes modifier is created and evaluates in Blender 3.6.
2. Changing each exposed input updates the frame immediately.
3. Overall outside dimensions match the requested width and height.
4. The frame remains symmetric around X=0.
5. The prototype is lightweight on the target machine.
6. No production generator, BOM or drawing-export code is changed.

### Deferred work

Do not implement these until Experiment 001 passes:

- hollow profile walls;
- mitred ends and cut-length calculations;
- multiple cross-members and adjustable positions;
- mirrored paired side frames;
- fasteners and mounting plates;
- material assignment;
- BOM/specification extraction;
- integration with the Metalliano panel.

## Test environment

Target: Blender 3.6.0, Windows, low-memory hardware. Runtime compatibility must be confirmed in Blender; successful code generation or GitHub commits do not count as a runtime test.
