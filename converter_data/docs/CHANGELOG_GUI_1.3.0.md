# GUI 1.3.0 — Morph scaling

- Added independent **Scale X**, **Scale Y**, and **Scale Z** percentage controls under Advanced settings.
- Added hover tooltips in English and German: X = ship width, Y = ship length, Z = ship height.
- Scale values accept whole percentages from 10% to 500%; 100% leaves that axis unchanged.
- Morph scaling is applied around the STL bounding-box centre before calculating the voxel pitch for the requested target length.
- The target cell length along STL Y remains fixed. Scale Y therefore changes the final proportions of width and height relative to the target length.
- Generated preview titles and technical reports record the chosen morph percentages.
- Existing conversion behaviour is unchanged when all scale values are 100%.
- Added a scrollable main content area so Advanced settings and the activity log remain accessible on smaller windows.
