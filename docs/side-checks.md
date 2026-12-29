# Comparing the body with a side photo

Select a 3D body, then open **Side reference checks**. The selector lists the years, trims and sides that share that shape. One profile can span many model years. Read the heading above the drawing to see which application and dimension set are actually being tested.

The drawing overlays a circle for each mark in a reference photo and a cross for the projected model point. Select any row to highlight its pair. The lines represent a few projected body sections. They omit many visible features, including the far side and some bumper corners. Follow the listing link to inspect the original picture. The source filename helps identify a view in a gallery.

To compare one of your own photos, use **Check against a photo**. Choose the front and rear wheel centers on the same side. Adjust field of view, yaw and tilt. Move the points as needed. The overlay uses the assembled exterior with its current paint. Hidden layers and exploded offsets are restored in the garage. The image stays in memory on your device while the dialog is open. A local file is required. The tool does not fetch images or store a photo after closing.

To try an existing alignment, open a reference view and choose the alignment button. The button names any car switch in advance. Use the exact original photo without recropping it. A resized copy works if it retains the aspect ratio. The app applies points automatically when the filename and proportions agree. A renamed copy needs **Apply reference points**. Check the hubs visually even when the name matches.

## Reading the numbers

Before projection the body control points receive the same adjustment for trim that brings the complete exterior to the selected width and length. The wheel positions are applied separately. The front and rear hub centers are the anchors. The comparison excludes them from the reported differences. The app uses a centered pinhole camera. Wheel separation, visible side and estimated wheel face positions set its location for a given field of view, yaw and pitch. The hub line also determines roll. Different cameras can explain the same two points.

The primary quantity is a signed displacement **in the photo**. Let F and R be the photographed hub centers and P and Q the projected and marked feature points in the same image coordinates. The signed percentage is

```
100 × dot(P − Q, R − F) / dot(R − F, R − F)
```

Positive is toward the rear of the car even when the photo is taken from the passenger side. The median and maximum use absolute values. An error of 1% means 4 image pixels if the hubs are 400 pixels apart. A perspective photograph cannot directly turn this into millimetres on the part.

**Camera shift** shows the largest movement of that projected point along the same line under six example changes. Vary horizontal field of view by ±10°, yaw by ±3°, then pitch by ±3°, one at a time. Refit to the same hub marks each time. Skip impossible cameras. These are sensitivity examples. They do not bound the true error or constitute a confidence interval.

## Evidence and limits

- **Used for shaping** identifies a photo that influenced the profile. Its residuals can be small by construction.
- **Additional view** can be another side of the same vehicle or another listing used while checking the geometry. It is not a blind test.
- **Held out of shaping** identifies a separate listing whose scored landmarks were reserved during side-profile tuning. The camera still depends on that image. Repeated pictures of one car are correlated. Different listings are not guaranteed to represent different physical cars.
- The figures cover visible side features only. They cannot certify wheel offset, ride height, roof shape, transverse curvature, hidden surfaces, bolt coordinates, clearance or manufacturability. Even a perfect match of all selected marks could coexist with an incorrect bumper.
- Some cars have nonstandard wheels, modifications, settlement, different equipment or uncertain trim. A shared profile remains an estimate. Check the individual notes.

## Adding a reference

Use a publicly linkable photo or independently collected measurements that can be submitted under the project's evidence rules. Do not commit third-party photos, private file locations, identifiable people, owner contact details, plates or VINs. Reference entries in `packs/side-checks.json` contain only numbers, source locators, identities of vehicle types and explanatory text.

1. Confirm the make, model, year, trim and body. Use the exact profile, dimension source and its native unit. Add the public listing to the vehicle sources and the profile reference list.
2. Scale both pixel coordinates by 800 divided by the original image width. Keep the proportional height. Use the upper left as origin, rightward X and downward Y. Record the near front and rear hub centers in that order.
3. Estimate the camera separately from the feature marks. In this pack most views began with two manual rim locations. A local edge fit used brightness transitions around each rim, an estimated lip outside the nominal bead seat and a joint camera solution. Wheel covers, alternate wheel sizes and image distortion can bias this process. Weak solutions were checked visually. The saved points and angles are the reproducible input for projection. Their stored precision preserves the calculation, including uncertainty in those assumptions.
4. Mark the visible mirror housing center, door pulls, middle of the center post at the glass belt, rearmost side-glass tip, fuel door center and identifiable leading and trailing door seams. Omit hidden or ambiguous points. The current door landmarks use roughly 46% and 57% of model height. Sloping seams and differences in picking height add uncertainty. Vertical residuals are kept for diagnosis and excluded from the main metric.
5. Save a role and a short note. Reserve entire additional vehicles for checks where possible. If you tune the profile to those observations, change the affected role and obtain another test set. `node tests/sightlines.mjs` validates the references, projection, scaling and separation of roles.

Use **Save check data** to export the exact record, predicted coordinates, signed and perpendicular residuals, and changes under each camera hypothesis. The export contains no images.
