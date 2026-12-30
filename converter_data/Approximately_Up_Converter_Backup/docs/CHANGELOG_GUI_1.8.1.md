# GUI 1.8.1 – Opt-in setup, rotation reset and rear-wall guides (30.12.2026)

- Startup now performs a read-only check of already-installed local Python components. It does not create a virtual environment, download packages, or install anything.
- If required components are missing, a green “Download required components” / “Benötigte Komponenten laden” button appears next to “Create Blueprint”. Pressing it opens an explicit confirmation; only after confirmation does the converter create its private environment and download/install NumPy, SciPy, trimesh, Matplotlib and Pillow.
- The setup button is hidden after successful setup; normal converter operation then continues as before. If setup fails, the button is shown again for a deliberate retry.
- X/Y/Z rotation always starts at 0° and is no longer restored from saved settings.
- The visible −90° and +90° rotation controls now apply the opposite direction on all three axes, as requested.
- The rear-wall projections now include bottom edges at Z=0, closing rectangles with the same X/Y extents as the exact STL/Blueprint bounding frame. Vertical edges continue down to the build floor.
- No changes to the production STL conversion algorithm, BP serializer, block placement rules, or controlled reference data.

## Validation

- GUI syntax compiled.
- Tk/Xvfb startup test used settings containing a saved Z=90° value; all three axes started at 0°.
- In a clean environment, the green setup button appeared after a read-only check. Declining the confirmation created no virtual environment and started no installation.
- Simulated ready-environment queue event stored the Python interpreter and hid the setup button.
- Static STL and Blueprint preview renders completed with the expanded rear-wall guide geometry.
- Production converter and all controlled reference files were compared against the 1.8.0 baseline and remained byte-identical.
- Native Windows run and in-game BP import were not performed.
