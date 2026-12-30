# Approximately Up Converter 2.0.0 – Vorschau-Finalisierung (30.12.2026)

## Preview geometry
- The exact dashed STL and Blueprint bounding boxes remain unchanged and continue to match their real model extents.
- Removed the four vertical drop-lines that connected the model's lower outer corners to build-floor Z=0.
- Added a dashed rectangular XY footprint projection directly on the checkerboard floor for both STL and Blueprint previews.
- The projected floor outline uses the exact model X/Y bounds; it does not enlarge or alter the model bounding box.
- The two rear-wall projection guides and their checkerboard backgrounds remain unchanged.

## Compatibility
- The production STL-to-blueprint converter and BP serializer are unchanged.
- No BP record layout, block encoding, geometry filtering, voxel sealing, rotation, or scaling behavior has changed.
- The update is limited to the static 3D preview helper and version/release documentation.

## Validation
- Python syntax compilation passed.
- Rendered the controlled Rickerts STL reference and Krait Blueprint reference with the updated helper.
- Verified that no vertical Z=0 corner drop-lines remain in either render path.
- Verified that four dashed footprint edges are drawn at build-floor Z=0 using the exact X/Y model bounds.
- Native Windows and in-game import tests remain outstanding.
