# Using a local Grand Prix study

If you have a compatible native REVision ZIP, you can build a local viewer for the **1997 US Pontiac Grand Prix GT sedan with the B4S GTP package**. It uses front-wheel drive, the L67 and the 4T65-E HD. Neither the coupe nor any other year or trim inherits this study.

The source checkout contains the reader and tests. It includes no complete Grand Prix model or reference photos. The full repository also has the authoring code of the [exterior](https://github.com/Officialsparxx/REVision/blob/main/docs/grand-prix.md) and the [assembly](https://github.com/Officialsparxx/REVision/blob/main/docs/grand-prix-assembly.md), which build this input from saved sections. The published downloads, Windows model store and standard builds continue to use their existing models.

## Open your study

1. Follow [the source and hardware setup](validation.md#source-checks) for Core.
2. Extract the native ZIP to a separate directory. Keep `gp97.json`, `gp97.gz` and `gp97Normals.gz` together in its `geometry` folder.
3. From the checkout, substitute your directory below. Use a fresh HTML filename.

~~~text
python tests/grand_prix_inputs.py EXTRACTED/geometry
python tools/build_app.py build build/Grand-Prix.html --grand-prix EXTRACTED/geometry
~~~

Open the HTML locally in a recent browser. **Car** shows the assembled selection. **Body study** isolates layers and parts. With the assembly input, try **Roof and glass**, **Front hubs** or **Cabin**. Reassemble before measuring. A missing or inconsistent input stops the operation. The viewer never substitutes a rougher model.

For an independent front-frame comparison, the standalone command also accepts `--grand-prix-cradle CHASSIS_FOLDER` with the matching, separately checked chassis table and payload. **Front frame** switches studies. The provisional cradle has unresolved interference with the estimated rotor web. Do not register the two by eye or infer mechanical compatibility.

## What the files preserve

**Download full sized version** saves the selected native study, including hidden alternatives and the integrity manifest. Files use millimetres. The origin lies midway between the front hubs. In the table, positive X points left, Y aft and Z up. Packed file coordinates use left, up and forward. Apply `assembly.series.translationMM` once to the shared Series II section in author coordinates. Other sections already use the vehicle frame.

**Body study** can save the visible selection as a GLB in 32-bit metres, or its bounds as JSON in millimetres. Display offsets are excluded. Use the native ZIP for the original polygon order, alternative parts and full stored precision.

- The exterior input has no complete cabin or driveline. Concealed backings and caliper outlines are visual aids.
- The assembly adds glazing and wheel revisions, cabin, engine bay, a partial L67 and MN7, and underbody studies. The reference harness and older backings are comparison layers. Their presence in the ZIP does not establish an installation.
- The assembly stores positions as 64-bit millimetres. Its pinned powertrain master already had 1,242,939 positions at 32-bit precision and 80,211 at 64-bit precision. Storing them together cannot recover earlier rounding. The original corners, including repeated corners, remain in the native files. The display split omits 73 zero-area triangle halves.
- The camera for a new photo uses the modeled wheel centers. The brochure comparison keeps its original calibration so a change in camera pose cannot masquerade as a change in body shape.

These are visual estimates. Several glass and roof targets came from a grouped Canadian survey. The lower windshield datum, hub mounting depth, loaded tires, cabin hardware, wiring and routing still need vehicle-specific measurements. Confidence in fit remains low. See [how assessments work](accuracy.md).
