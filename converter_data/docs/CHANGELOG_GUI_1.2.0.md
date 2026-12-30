# GUI 1.2.0

- Added English/German language selection. English is the default; language preference is persisted locally.
- Localized generated default blueprint names, preview-image titles/axes/legends and technical report descriptions.
- Renamed GUI entry point to `converter_STL_to_Blueprint.pyw`.
- Reorganized package: only the `.pyw`, bilingual `README.md`, `output/` and `converter_data/` remain at root.
- Added optional checkboxes for preview images and technical JSON report. Both default to off.
- Removed CSV/blocklist generation from the production converter and from generated ZIP packages.
- Set root `output/` as the default output folder; each run receives its own subfolder.
- Added determinate, estimated percentage display during Python environment setup.

## Validation notes

- Python syntax compilation passed for the GUI entry point and converter engine.
- English CLI smoke test passed with optional files disabled: only BP, BPmeta and ZIP were created; no CSV, PNG or JSON report was generated.
- German CLI smoke test passed with optional files enabled: 3 localized previews and a localized JSON report were generated; no CSV was generated.
- ZIP integrity checks passed for both output modes.
- Native Windows/Tkinter launch was not available in the build environment and remains to be confirmed on the user PC.
