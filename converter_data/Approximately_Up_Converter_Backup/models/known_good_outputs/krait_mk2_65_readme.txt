Approximately Up – Krait Mk II – 65 cells – cleaned outer hull

Blueprint: 6b77d1bb-4ca2-4017-b69e-1facf99f5a63.bp
Visible name: Krait Mk II - 65 Zellen - bereinigte symmetrische Aussenhuelle
Source STL: krait_mk2(1).stl

Raster: 64 x 65 x 13; longest axis: 65 cells.
Raw surface voxels: 8547
Embedded/internal surface candidates removed: 2314
Additional low-visibility cells removed: 33
Final surface cells: 6200

Block counts:
- 1x1x1: 426
- 2x1x1: 475
- 2x2x1: 1206
- total blocks: 2107

The mesh is watertight. Cleanup fills the closed solid volume and keeps only its true boundary. A secondary 26-direction first-hit visibility filter removes cells visible from fewer than two sampled directions. This is a discrete visibility heuristic, not a proof of visibility from all possible viewpoints.

The exact filtered voxel occupancy is covered once each by the emitted block footprints. Symmetric large-block placements are paired across ship width whenever possible.
In-game import has not yet been confirmed.
