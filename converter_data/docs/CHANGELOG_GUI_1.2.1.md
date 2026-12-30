# GUI 1.2.1

- Fixed the Create Blueprint button staying disabled after selecting an STL. The button state now updates whenever the STL path or target length changes, and validates file existence, `.stl` extension, and the 3–100 length range.
- Added optional blocklist CSV export (off by default).
- Removed the per-conversion ZIP package output. The converter now writes `.bp` and `.bpmeta` directly, plus only the optional outputs selected by the user.
- Replaced the old “Open Blueprint ZIP” result action with “Open Blueprint”.
- Added an “Open blocklist” result action when a CSV was requested.
