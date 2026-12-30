# GUI 1.7.1 – startup hotfix

- Fixed a startup-order bug: the GUI no longer imports Pillow from the global Python installation before the private virtual environment is prepared.
- After the dependency check succeeds, the GUI resolves the private environment's `site-packages` directory and loads Pillow from there.
- Added a guarded Tkinter import and a persistent launch exception log at `converter_data/logs/launch_error.log` so hidden `.pyw` failures are diagnosable.
- Added `Start_Converter_Debug.bat`, which runs the same `.pyw` entry point with a visible console.
- No changes to the STL conversion algorithm, BP serialization, block placement, preview renderer, or reference data.

## Verification

- Python syntax compilation: passed.
- Import-only test: Pillow is not imported at module load; it loads successfully only after the private environment's site-packages path is activated.
- Startup diagnostics: guarded exception path compiles; native Windows launch was not available in this environment.
