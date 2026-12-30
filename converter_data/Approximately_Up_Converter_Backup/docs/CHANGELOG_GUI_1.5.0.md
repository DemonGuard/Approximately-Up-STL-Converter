# Changelog – GUI 1.5.0

## Integrated static previews

- Moved sections 02 (size/Blueprint) and 03 (output) into a vertical stack on the left.
- Added a fixed-camera preview panel on the right side of the main converter window.
- The STL view refreshes once after STL selection and after changes to target length, Scale X/Y/Z or rotation (debounced after editing pauses).
- After a successful conversion, the right-hand panel can display the generated Blueprint directly from its `.bp` records. The result button now switches to this embedded view instead of opening another viewer window.
- Kept the existing 90-degree X/Y/Z orientation controls and the rotation order used by the converter. Removed mouse camera navigation from the orientation editor.
- Added a floor arrow pointing along +Y / ship forward.
- Removed the STL renderer's former 10,000-triangle sampling limit. All source triangles are drawn.
- STL triangles and exposed Blueprint block faces now use one shared light-blue material with transparency.
- Static image generation uses a fixed orthographic painter, keeping larger STL previews much faster while retaining every triangle/quad.
- BP serialization, block selection, position encoding, large-block footprints and conversion pipeline are unchanged.

## Validation performed

- Python syntax checks passed for the GUI and `tools/preview_3d.py`.
- Static STL preview rendered the 161,524-triangle Krait Mk II source without face sampling.
- Krait STL static preview rendered in approximately 3.9 seconds at 830 × 460 pixels in the development container.
- Generated Blueprint preview rendered from `krait_mk2_65_clean_shell.bp`, including the documented 1×1×1, 2×1×1 and 2×2×1 footprints.
- The main-window preview panel loaded both STL and Blueprint images under Xvfb; both appeared at 830 × 460 pixels in the test layout.
- GUI geometry/layout was smoke-tested under Xvfb at 1440 × 980; the preview host measured 854 × 480 pixels.
- Native Windows desktop execution and user in-game import remain to be confirmed.
