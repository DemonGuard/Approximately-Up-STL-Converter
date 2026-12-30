# Changelog – GUI 1.6.0

## Main-window rotation controls restored and surfaced

- Added direct −90° / +90° rotation controls for X, Y and Z in section 02, including current-angle labels and a reset button.
- Kept the full STL orientation editor available; both routes update the same rotation variables consumed by the converter.
- Moved Scale X/Y/Z and X alignment shift into section 02 (Size & Blueprint). There is no longer a separate Advanced Settings disclosure panel.

## Square preview and cached zoom

- Changed the embedded STL/Blueprint image to a square 1:1 viewport.
- Stacked STL and Blueprint selection buttons vertically to the left of the preview image, with the zoom slider below them.
- Added a zoom slider with 50%, 75%, 100%, 125% and 150% steps. It scales the already-rendered Tk image; moving the slider does not launch the 3D renderer or reload the STL/BP.
- Moved X Width, Y Length and Z Height axis names out of the rendered model image into the preview control rail.
- Reversed the floor direction arrow from Y+ to Y−.

## Conversion integrity

- `convert_stl_shell.py` is unchanged from GUI 1.5.0.
- BP serialization, block selection, position encoding, large-block footprints, conversion order and reference saves are unchanged.
- Reference calibration files were not edited.

## Validation

- Python syntax checks passed for the GUI and `tools/preview_3d.py`.
- Xvfb GUI test: 1440 × 980 window; square preview image host measured 680 × 680 pixels (the complete preview card aligns to the combined height of sections 02 and 03).
- Krait STL preview and generated Blueprint preview both loaded in the main window from real source files.
- Direct X rotation +90° changed the GUI rotation state to (90, 0, 0) and triggered a fresh static STL preview.
- Zoom slider changed the displayed image size and label without changing the preview render generation or starting another render process.
- The 90° orientation editor was tested separately; exact rotation controls remain available.
- Native Windows desktop execution and in-game import have not yet been tested for GUI 1.6.0.
