# GUI 1.7.9 – Preview bounds and rear checkerboard (30.12.2026)

- STL dashed bounding frame now uses the true transformed STL minimum and maximum on X, Y and Z. Four additional dashed drop-lines connect the lower frame corners to the build-area floor at Z=0; these guides do not alter the bounding-box dimensions.
- Blueprint preview now draws the same dashed exact-extent bounding frame and four separate guides down to Z=0, based on the occupied block-cell extents.
- Floor and the two rear build-volume walls (X=0 and Y=100) share a subtle alternating 10×10-cell checkerboard and matching grid lines.
- STL conversion, voxelization, geometry fitting, BP record encoding and serializer are unchanged.
- Visual smoke tests: Rickerts STL preview and the known-good Krait Blueprint preview rendered and inspected. Native Windows and in-game import tests remain outstanding.
