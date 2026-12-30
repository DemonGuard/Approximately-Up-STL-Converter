# Changelog – GUI 1.4.0

## Interactive 3D orientation and Blueprint preview

- Added a dedicated interactive STL orientation window with 90-degree rotation controls around X, Y and Z.
- Added a dimensioned 100 × 100 × 100 build-volume preview with a 100 × 100 floor grid and 10-cell grid lines.
- The STL dimension readout reflects rotation, Scale X/Y/Z morphing and target-length fitting.
- The preview warns when the longest model axis is not aligned with game Y or when the transformed model exceeds the build volume.
- Applied rotations are persisted in settings and passed to the conversion engine.
- The conversion engine applies the exact same fixed rotation order (X, then Y, then Z) around the STL bounding-box centre before morphing and voxelization.
- Added an interactive converted-Blueprint viewer that reconstructs actual block footprints from the generated `.bp` records. It works independently of optional PNG export.
- Existing conversion, shell cleanup, symmetry-aware large-block optimization, output options and localization are unchanged.

## Validation

- Python syntax checks passed for GUI, converter and preview helper.
- Venator STL: X +90° rotation correctly moved its original longest axis onto Y; a 24-cell smoke conversion completed.
- Krait Mk II: zero rotations reproduced the established 65-cell result exactly (2,107 blocks; 426 unit, 475 2×1×1, 1,206 2×2×1; grid 64×65×13).
- Generated Krait `.bp` decoded into 2,107 blocks and 6,200 unique occupied cells with no footprint overlap.
- STL orientation preview and generated-Blueprint preview both launched under Xvfb and remained open without startup errors.
- Native Windows desktop execution remains to be confirmed by the user.
