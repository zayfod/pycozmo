# Marker recognition

How Cozmo's markers are recognized in a camera image: the symbols on the faces of the cubes, on the charging platform
and on custom objects. Implemented in `pycozmo/markers.py`.

Parts that follow the original engine are marked *Specified* (exact rule, tested). Parts that are PyCozmo's own choice
are marked *Assumed*.

## The marker

A marker is a black square frame around a white area that holds a symbol. The symbol is described by 1024 *probes*:
the centers of a 32 x 32 grid, in the frame of the marker (a unit square, x to the right and y down, from the top left
corner of the frame). The centers are between 0.218 and 0.782 on both axes, ordered with x changing slowest. Each probe
is the mean of 5 pixels: its center and the four points 0.00626 (205 / 32768) away along each axis.

There are 39 marker types (`MarkerType`): `ARROW`, `BULLSEYE2`, `CHARGER`, `INVALID`, `STAR5`, the six faces (`BACK`,
`BOTTOM`, `FRONT`, `LEFT`, `RIGHT`, `TOP`) of the cubes `LIGHTCUBEI`, `LIGHTCUBEJ` and `LIGHTCUBEK`, and the 16 custom
object markers (`SDK_2CIRCLES` ... `SDK_5TRIANGLES`).

## The library

The library holds 598 symbols of 1024 probe values. Each marker has a label per orientation (150 labels). For each
label it gives the type, the orientation (0, 90, 180 or 270 degrees) and the order of the corners. Label 149 is the
invalid symbol.

The library is not in the app resource files. It is compiled into the engine, `lib/armeabi-v7a/libcozmoEngine.so` in
the APK. `extract_marker_library_from_apk()` reads it from the 3.4.0 APK only, checked by the SHA-256 of the engine
library. `pycozmo_resources.py download` does this with the APK in the archive it downloads, and saves the library to
`cozmo_resources/config/engine/vision/markers.npz` in the asset directory, where `load_marker_library()` finds it.
Resources downloaded before need `pycozmo_resources.py remove` and `download` again. The library is not part of
PyCozmo and must not be redistributed.

## Recognizing a symbol

Given a homography from the frame of the marker to the image (*Specified*):

1. **Probes.** The value of each probe is the mean of its 5 pixels, rounded half away from zero.
2. **Contrast.** The 1024 values are stretched linearly, so that the smallest becomes 0 and the largest 255.
3. **Closest symbol.** The distance to a symbol is the mean absolute difference over the probes, truncated to an
   integer. The symbols are read in order. A symbol becomes the best when its distance is strictly below the best so
   far, which starts at the threshold of **50**. The second best is tracked the same way.
4. **Ambiguity.** When the second best has another label, the probes where the two symbols differ by more than the
   threshold are compared: over them, the mean difference between the probes and the best symbol must be below 1.25
   thresholds, or there is no match. Without such probes, the best symbol is kept.
5. **Result.** The label gives the type, the orientation and the order of the corners. The invalid label and no match
   give no marker.

The corners are numbered top left, bottom left, top right, bottom right. They are reordered so that the first one is
the top left corner of the marker itself.

## Finding the frames

The original engine finds frames with a scale-space binarization, connected components and corner refinement. That
is not reproduced: PyCozmo finds them with OpenCV (*Assumed*).

- **Frames.** The blurred image is binarized in five ways (four adaptive thresholds and Otsu), because the frame of a
  small or faded marker only shows in some of them. A frame is a contour with 4 convex corners, an area from 100 pixels
  to half of the image, sides at least 35% of the longest, and no corner within 2 pixels of the image edge. The same
  frame found twice counts once.
- **Refinement.** Corners found this way are off by a few pixels, which spoils the comparison. Each corner is moved
  step by step (1.5 pixels, halved when nothing improves, 5 rounds) where the distance of the closest symbol decreases,
  first on the 12 closest symbols and a quarter of the probes, then in 0.5 pixel steps on all the probes.
- **Duplicates.** The frame and the border of the symbol both look like squares. Of markers closer than half a side to
  a better one, only the best is kept.

## Objects

- **Cubes** (*Specified*). `LIGHTCUBEI`, `LIGHTCUBEJ` and `LIGHTCUBEK` are the cubes 1, 2 and 3 (`cube_marker()` gives
  the number and the face). A cube is 44 mm wide, and the frame of its markers is 25 mm. Checked on a robot: lighting
  cubes 1, 2 and 3 lit the cubes that the camera recognized as I, J and K.
- **Charging platform.** The `CHARGER` marker has a 27 x 20 mm frame (the order of the two sizes is assumed).
- **Other markers.** Their size depends on the object and is not known.

## Pose

`estimate_marker_pose(marker, size_mm, camera_matrix)` gives the rotation and translation of a marker relative to the
camera, from its four corners (`cv2.solvePnP`). The size of the frame, one value or a width and a height, is given, or
taken from `marker_size_mm()` for the cube and charger markers. The pose of the object itself is not computed.

## Results

- Synthetic images drawn with the real library (each symbol with a random perspective, size, blur, noise and contrast,
  320 x 240): 99% of 114 markers found with the right type and orientation, no wrong type, and no false detection in
  60 images without a marker.
- On a robot (firmware 2381):
  - three cubes side by side at about 15 cm: each one recognized with the right letter in nearly every image, on each
    side face shown (four faces of two cubes, three of the third). A cube seen at a steep angle was not recognized;
  - one cube: recognized in 88 of 91 images at 10 cm and in 66 of 160 at 30 cm, never as another cube. A face that
    cannot be seen (the top or bottom of a standing cube) was sometimes reported;
  - the charging platform at about 30 cm: recognized in 64 of 64 images; `estimate_marker_pose()` with the robot's
    camera calibration gives 32 cm.
- About 0.06 to 0.5 s per 320 x 240 image on a desktop computer.
- Precision on labelled real images has not been measured.
