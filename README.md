# Approximately Up – STL to Blueprint Converter

**Version:** 2.0.0 · **Platform:** Windows · **Target game format:** Approximately Up 1.0.327

[English](README.md) | [Deutsch](README.de.md) · [Changelog](CHANGELOG.md) · [License](LICENSE)

A Windows desktop tool that converts an STL ship model into an Approximately Up Blueprint (`.bp`). It voxelizes the model's outer shell, places supported game blocks, and writes the Blueprint and metadata files.

> **Project status:** Experimental community tool. The Blueprint format and block templates were reverse-engineered and validated against Approximately Up 1.0.327. Always test generated Blueprints in-game and keep backups of existing saves.

## Features

- **STL-to-Blueprint conversion** focused on the visible outer hull rather than filling the entire ship interior.
- **Non-watertight mesh handling** using conservative voxel-level sealing. This helps with open or imperfect meshes, but it is not a universal mesh-repair algorithm.
- **Longest-axis fitting:** the requested target length is applied to whichever model axis is longest after rotation and axis scaling.
- **Independent X/Y/Z scaling** and 90-degree rotation controls.
- **Large-block optimization** using calibrated 1×1×1, 2×1×1 and 2×2×1 block templates.
- **Symmetry-aware placement** where the voxelized geometry supports it.
- **Integrated static 3D preview** for both STL input and generated Blueprints, including dimensions, bounding guides, floor projection and rear reference walls.
- **Optional diagnostic outputs:** preview images, JSON report and CSV block list.

## Requirements

- Windows, 64-bit.
- Python 3.11 or newer, 64-bit.
- Python installed with **Tcl/Tk** support (required by the Tkinter GUI).
- Internet access for the first dependency setup, unless all required packages are already available in the private environment.

The application uses the packages listed in [`tools/requirements.txt`](converter_data/Approximately_Up_Converter_Backup/tools/requirements.txt): NumPy, SciPy, trimesh, Matplotlib and Pillow. These packages are not bundled in the repository; they are installed into the application's private virtual environment.

## Installation

1. Download the repository as a ZIP or clone it with Git.
2. Extract the complete folder to a location where your Windows account can write files. **Keep the directory structure intact.**
3. Install Python 3.11+ (64-bit) with Tcl/Tk if it is not already installed.
4. Double-click `converter_STL_to_Blueprint.pyw`.
5. On first launch, the application checks locally for its required components. It does **not** create a virtual environment, download packages or install anything automatically.
6. If components are missing, a green **Download required components** button appears beside **Create Blueprint**. Read the adjacent explanation and click the button only when you agree to create `converter_data/.venv` and download/install the required packages.
7. After setup completes, the setup button disappears. It does not reappear while the private environment remains valid.

To diagnose a startup problem, run `Start_Converter_Debug.bat`. It starts the same application with a visible console. Logs are written to `converter_data/logs/`.

## Quick start

1. Open the application and choose an `.stl` file.
2. Set the target length (10–100 cells).
3. Adjust Scale X/Y/Z if needed.
4. Rotate the model using the X/Y/Z controls. Each new application session starts at **0° / 0° / 0°**. The displayed `−90°` and `+90°` buttons intentionally apply the opposite internal turn direction.
5. Rotations are applied in X → Y → Z order around the STL bounding-box centre, followed by axis scaling. The target length is fitted to the longest resulting axis; it is **not** forced onto global Y.
6. Optionally enable the preview checkbox. The preview is off by default to reduce resource use.
7. Click **Create Blueprint**.

The output is written to a separate run folder under `output/` (or the selected output location). Each run creates:

- `<name>.bp` – the Blueprint file.
- `<name>.bpmeta` – metadata associated with the Blueprint.

The converter does not create an extra ZIP for each Blueprint.

## Preview controls

- The preview panel remains visible in the main window; its checkbox enables or disables rendering.
- Rendering is disabled by default. When disabled, no renderer is started and active preview work is cancelled.
- STL and Blueprint views use a fixed camera and static images; there is no continuous live 3D interaction.
- STL triangles and visible Blueprint block faces are shaded by surface angle without drawing polygon/block edges.
- The dashed bounding frame follows the actual model bounds. A dashed rectangle projects the model footprint onto the floor; dashed projection guides are also shown on the rear reference walls.
- The floor arrow indicates the ship's forward direction (“Front” / “Vorne”, global Y−).
- The zoom slider scales the cached image only. It does not rerun STL preparation, Blueprint decoding or rendering.
- Approximate Width × Length × Height values are shown beside the preview axes. They are estimates; the final voxelized dimensions can differ slightly.

## Conversion notes and limitations

- The target game format was tested against **Approximately Up 1.0.327**. A game update may change Blueprint serialization or block definitions; re-run small in-game regression tests after updates.
- The converter uses a voxel-based outer-shell workflow. Small holes can remain and may be easier to repair in-game than hidden interior blocks.
- Voxel sealing can close some openings in non-watertight STLs, but very large openings, complex intersecting shells or unusual topology may still produce unexpected results.
- Small visible recesses are intended to remain where possible. Large hangars/openings into the main interior are not guaranteed to be closed correctly in every model.
- Large-block placement is deterministic and symmetry-aware, but it does not guarantee a globally minimal block count.
- A successful file/record validation is not a substitute for importing the Blueprint into the game.
- Keep a copy of the original STL and back up your existing game Blueprints before testing.

## Repository layout

```text
.
├── converter_STL_to_Blueprint.pyw       # Windows GUI entry point
├── Start_Converter_Debug.bat            # Diagnostic launcher
├── converter_data/
│   ├── assets/                           # Application icon and UI assets
│   ├── app_data/                         # Local application settings
│   ├── docs/                             # GUI changelogs and release notes
│   └── Approximately_Up_Converter_Backup/
│       ├── tools/                        # Converter, preview helper, utilities
│       ├── references/                   # Calibrated game templates and test saves
│       ├── docs/                         # Technical specification and experiments
│       ├── models/                       # Example STLs and known-good outputs
│       ├── logs/                          # Historical diagnostic logs
│       └── manifests/                    # File inventory and SHA-256 checksums
├── output/                               # Generated Blueprints (not committed)
├── README.md
├── README.de.md
├── LICENSE
└── .gitignore
```

Keep the complete folder structure intact. The GUI expects its data folder at the relative path shown above.

## Troubleshooting

| Problem | What to try |
|---|---|
| Double-clicking the `.pyw` does nothing | Run `Start_Converter_Debug.bat`; inspect `converter_data/logs/launch_error.log`. Check the Python installation and `.pyw` file association. |
| First setup does not complete | Check `converter_data/logs/startup.log`, confirm internet access, and retry using the green setup button. No packages are installed before that button is clicked. |
| Preview is slow | Leave **Enable preview** unchecked. Conversion does not require the preview. |
| A non-watertight STL produces an unexpected shell | Inspect the preview and diagnostic report. Voxel sealing is approximate and depends on mesh topology. |
| Blueprint preview is blank | Confirm that conversion completed and that the generated `.bp` file exists in the run's output folder. Check the Activity panel for a preview error. |
| Blueprint does not look right in-game | Keep the `.bp` and `.bpmeta`, note the game version and conversion settings, and compare with the technical reference documents before changing the converter. |

If the private Python environment becomes corrupted, close the application and remove `converter_data/.venv`. On the next launch, the app only detects that setup is missing; use the green setup button to explicitly recreate the environment.

## Technical documentation

- [Technical specification (German)](converter_data/Approximately_Up_Converter_Backup/docs/TECHNISCHE_SPEZIFIKATION_DE.md)
- [Large-block reference (German)](converter_data/Approximately_Up_Converter_Backup/docs/GROSSBLOCKS_DE.md)
- [Conversion pipeline (German)](converter_data/Approximately_Up_Converter_Backup/docs/PIPELINE_DE.md)
- [Reference index (German)](converter_data/Approximately_Up_Converter_Backup/docs/REFERENZ_INDEX_DE.md)
- [Version 2.0.0 changelog](converter_data/Approximately_Up_Converter_Backup/docs/CHANGELOG_GUI_2.0.0.md)
- [SHA-256 inventory](converter_data/Approximately_Up_Converter_Backup/manifests/SHA256SUMS.txt)

## Contributing

Bug reports and improvements are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Please include the application, Windows, Python and game versions; reproduction steps; and relevant logs/reports. Only share STL/BP files that you have permission to redistribute.

## License

This repository is released under the [MIT License](LICENSE). You may use, copy, modify, merge, publish, distribute, sublicense and sell copies of the project, provided that the copyright and license notice are retained.

The license applies to project code, documentation and bundled example/reference files contributed for this project, to the extent the project contributors hold the rights to license them. Third-party Python packages, third-party content and trademarks remain subject to their respective owners' terms. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Disclaimer

This is an independent community project and is not affiliated with, endorsed by, or sponsored by the developers or publishers of Approximately Up. “Approximately Up” and related game names/assets are the property of their respective rights holders.
