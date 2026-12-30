# Version 1.3.1 – Automatic X grid alignment

## Fixed
- Fixed a symmetry/large-block packing regression introduced by the 1.3.0 default X alignment of `0.0`.
- The default X alignment is now `auto`: after morphing, the converter probes the voxel grid and aligns the STL bounding-box width centre to the actual voxel-grid centre.
- A numeric X alignment value remains available as a manual override in Advanced Settings.
- The selected alignment mode and resolved translation are recorded in the JSON report and command output.

## Why this matters
- On the previously validated Krait Mk II 65-cell STL, zero alignment created 1,793 unmatched surface voxels, which had to remain 1x1x1.
- The calibrated/automatic alignment reduces this to 70 unmatched source details and restores the known-good distribution: 426 × 1x1x1, 475 × 2x1x1, 1,206 × 2x2x1 (2,107 blocks total).

## Compatibility
- Existing numeric X-alignment overrides still work.
- Scale X/Y/Z, output options, file naming, and blueprint encoding are unchanged.
