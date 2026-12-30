# GUI 1.7.0 – 30.12.2026

## Preview
- Render STL triangles and Blueprint exposed faces with angle-dependent face shading and no explicit polygon/block edge overlay.
- Keep the same translucent material family across STL and Blueprint.
- Reduce preview column width by widening sections 02 and 03.
- Keep the square viewport, fixed camera, STL/Blueprint controls and vertical zoom controls.
- Expand zoom range to 0–300%; 0% hides the image. Zoom resizes the cached image only and does not invoke the renderer.

## Orientation and sizing
- Rotation controls keep exact 90-degree steps and use the themed `Rotation.TButton` style.
- Hover help explains X = Pitch, Y = Roll, Z = Yaw.
- Fit target length to the longest global axis after rotation and Scale X/Y/Z; it is no longer forced onto global Y.
- Track the original STL-X width axis through the rotation matrix for symmetry and grid-phase alignment.
- Add a 1e-6-voxel phase retry only when floating-point tie rounding gives the wrong grid cell count.

## Non-watertight mesh handling
- Remove the strict `is_watertight` abort.
- Apply two 6-neighbour voxel-closing iterations to non-watertight/non-manifold inputs before hole filling and external-boundary extraction.
- Added seal voxels take part in the exported shell boundary. Very wide openings still need visual review.

## Regression
- Krait Mk II / 65 / no rotation: 6,200 outer-shell cells and 2,107 BP blocks, unchanged.
- `xxx_-_donny.stl` / 90: 35×90×36 with no rotation; 90×35×36 with Z=90°. Both static exports pass record, GUID, position, footprint and bounds checks.
- Windows-native execution and in-game imports of the Donny BP files remain untested.
