# GUI 1.3.2 – visual polish

## Changes
- Replaced the light native-looking language selector with a themed dark Tk menu.
- Section headings (Ship Model, Size & Blueprint, Output, Optional files, Result) now blend into their parent surface and use a larger semibold font.
- Changed the ready status separator to a comma in English and German.
- Added footer credits: Demon_Guard and ChatGPT, alongside game version and community-tool notice.
- No converter-engine or blueprint-generation logic changed.

## Validation
- Python syntax compilation passed.
- GUI construction tested under Xvfb.
- English and German language switching tested programmatically.
- Themed menu and section-heading styles inspected in generated screenshots.
- CLI converter smoke test completed with the unchanged 1.3.1 conversion engine.
- Full package ZIP integrity and SHA-256 verified.

A native Windows desktop interaction test was not available in this build environment.
