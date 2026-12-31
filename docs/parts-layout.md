# Using Parts layout

Start in **Garage**. Choose a car and trim, then open **Parts layout**. Each selection has its own work area. It begins with an independent XYZ origin. There is no automatic attachment to an axle, vehicle mesh, donor or bolt hole.

## Create and keep a private part

Choose **Create a part**. Pick a round or rectangular outline and enter your own dimensions in millimetres. The origin is the center of the lower face. Thickness extends along +Z. A blank center bore leaves a solid center. Pattern holes are through holes on a pitch circle. The first angle runs from +X toward +Y. The plan updates as you edit.

Choose **Add to layout**, then **Edit design** for geometry or **Edit layer** for placement. **Isolate layer** temporarily hides the other layers. A plate added to the original Riviera wheel example starts isolated. Return to **Visible layers** to see the other parts. The example supplies no dimensions for your design.

| File | What it saves |
| --- | --- |
| Save part JSON | An editable `revision-plate/1` recipe in millimetres. It omits the vehicle, layer name, notes and placement. Reuse it via **Create a part → Open part JSON**. |
| Export STL | A single tessellated plate at its own origin, with coordinates in millimetres. Select mm when importing. |
| Save layout | All layers, visibility, assembled transforms and notes. Editable plates are embedded in `revision-parts/2`. Layouts containing only catalog or STL layers retain the original `revision-parts/1` format. |

The editor accepts 0.01–10,000 mm dimensions and up to 32 pattern holes. It checks that circular cuts have at least 0.01 mm between edges and stay inside the outline. This is a geometric display limit. It says nothing about safe wall thickness, loading, material or fabrication tolerance.

For an analytic STEP solid, install the pinned CAD dependency described in the [hardware guide](../hardware/README.md). Run this in the source tree with a saved part recipe and a new destination filename.

~~~text
python hardware/plate.py REVision-round-plate.json local-plate.step
~~~

In the unpacked hardware kit the converter is under **Hardware/Source/plate.py**. It checks the native solid, exports it, reopens the STEP file and verifies millimetres, extents, volume and cylindrical faces including the hole locations. The STEP file contains only the local design. Keep the JSON for edits.

## Try a known pattern

1. Select **Buick → Riviera → 1997 → Supercharged → Parts layout**. Use the **Top** camera and show **Guides**.
2. The five nut origins lie on a 115 mm pitch circle. Its radius is 57.5 mm. The angle between successive origins is 72°. Center-to-center distances are about 67.595 mm for neighbors and 109.371 mm across two spaces. Five equally spaced centers have no opposite pair. The 115 mm specification is the diameter of the circle through the centers.
3. Open **Hub dimensions & sources** to check the two replacement listings, application references and partial nut. The 145.5 mm flange and 70.1 mm wheel pilot rings are projected diameters. No flange contour, bore fit, hole size, axial location, wheel thickness, thread engagement or clamp load is established. The initial angular phase is arbitrary.
4. Choose **Isometric**, move **Separate parts**, then **Reassemble**. The displacements affect the picture only. An exploded visual can explain a relationship. It cannot establish installed dimensions.
5. Try **Edit layer** and change the circle diameter. The hub-specific rings go away when the pattern no longer matches the reference. Choose **Undo** to return. A custom placement warning identifies the difference. The automatic note names the original count and diameter. Add your own evidence to document the change.

The adjacent chord is the pitch diameter multiplied by the sine of 180° divided by the count. More generally, a span of k intervals has length D × sin(k × 180° / n). The calculations use nominal dimensions. Extra digits are provided to help catch scaling errors, without implying manufacturing precision.

## Add your own parts

- **Add hardware** selects one of the dimensioned STEP references. Review its limits in **Hardware** first. The projected solid and the downloadable model share a recipe.
- **Import STL** takes one local binary or single-solid text file at a time. Select the units used at export. The app shows the axis-aligned extents before placement. Verify a known dimension. The origin stays where the author put it, even if it is outside the mesh. No centering, hole inference or repair is applied.
- Give the layer a short name. Enter a translation in millimetres. Enter angles in degrees. Choosing inches in the viewer changes readouts only. Edit fields and output coordinates always use millimetres.
- With one copy, the origin is the translation. For more copies, enter the full pitch circle diameter and phase. The first origin is measured counterclockwise from +X toward +Y in the local XY plane. Successive origins are evenly spaced. All copies retain the same orientation. To rotate individual parts independently, use separate layers.
- The project is right-handed. A layer turns about fixed X, then Y, then Z at the pattern center. Translation follows rotation. The equivalent matrix is T × Rz × Ry × Rx. The Top view shows +X to the right and +Y upward.
- Select the active layer to hide, edit, duplicate or remove it. Undo retains up to 20 changes during the session. A removed mesh may need to be reattached. Use the **Fit to screen** control after orbiting or zooming. An empty or hidden layer has no surface to measure.

Use a CAD sketch, solid model or constrained source when fit matters. STL supplies a surface approximation. It carries no reliable unit, analytical hole, tolerance, material or part identity. Overlap can mean missing relief, a wrong datum or an intentional proxy. This work area does not solve constraints or certify clearances.

## Keep your work

**Save project** in Garage stores the description and dimensions of a personal vehicle. **Save layout** writes a separate JSON file with the vehicle identity, source fingerprints, layer names, notes, visibility and assembled transforms. Local meshes stay in their original files. The app never looks for files on disk. Save all three before leaving. The app has no cloud account or autosave.

1. Reopen the app. Select the same catalog trim or load the matching personal vehicle first.
2. Open **Parts layout → Open layout**. If an STL is missing, select that layer and choose **Reattach STL**. The app checks the original file fingerprint, triangle count and saved source units. A re-exported file may have a different fingerprint even if it looks the same. Review it as a new layer.
3. **Export origins CSV** lists every assembled part origin and rotation, including hidden and presently unattached references. Rows are numbered from one. Visibility records the saved checkbox. The origin is a feature of the source model, which may differ from an installation datum. The CSV omits free text and mesh names.

An STL must be at most 16 MB with 1–200,000 complete, finite, nondegenerate triangles. The limit is 20 layers, 32 copies per layer, 160 instances and 1.2 million triangles per layout, including hidden layers. The app rejects unexpected fields and changed CAD references. It does not prove that a supplied file depicts the claimed part.

Review every name, note, coordinate and file fingerprint before sharing. No app action submits a contribution.

## Preview a steering wheel or seats in the Riviera

Open **Garage → Car** or **Body study → Cabin parts** on a detailed Riviera with the named interior. This separate preview uses the 1997 US reference cabin. It does not attach a Parts layout to the car.

1. Choose the steering wheel, either front seat, rear bench or center stack surround. The matched native cabin also separates the center console, floor shifter, two door inserts and dashboard trim. **View this part** opens the corresponding interior camera. **Empty** hides the selected assembly.
2. Choose the STL export units and select **Choose STL file**. Check the three extents in millimetres and the triangle count. Change the units and choose the file again if the scale is wrong. The file limits above apply to each position.
3. Choose an initial alignment and select **Use local STL**. **Match bounds centers** moves the center of the STL bounding box to the stock reference center. The split wheel uses the rim as its reference. This is an estimated starting point. **Keep STL origin in car coordinates** uses the ground midway between the axles as the origin. Neither choice rescales the part.
4. Adjust the part color, offsets and angles. Positive X points left, Y rearward and Z up. Rotations apply about fixed X, then Y, then Z around the chosen center or origin. Offsets in millimetres apply last. **Reset offsets** clears the angles and translations.
5. Switch between **Stock**, **Empty** and **Local STL** to compare. **Show all stock cabin parts** retains the imports for this selection. **Remove STL and restore stock** discards the selected import.

Check the steering wheel label. On the supported split assembly the column, stalk and ignition remain in place when the wheel and its switches are removed. On a grouped assembly the entire wheel and column change together. The preview cannot establish compatibility of a hub, airbag, controls, seat tracks, belts or anchors. See the [cabin evidence](riviera-cabin.md) for the stock model's limits.

If a console model already contains a lever, set **Floor shifter** to **Empty**. Otherwise the original lever remains. The console carries its own gear gate, storage and CD equipment. An imported door insert moves with the rest of its door. **Dashboard trim** replaces the wide fascia and script. **Center stack surround** changes just the bezel around the radio and climate controls.

## Change upholstery and inlays

Open **Upholstery and inlays** for the matched stock surfaces. Choose **Seat upholstery**, **Door inserts**, **Console and dash inlays** or **Dashboard fascia**. Try a material, adjust the color, or use **Choose texture** for a repeating PNG or JPEG up to 4 MB and 2048 pixels on each side. The viewer flattens transparency onto white and re-encodes the pixels without the source filename. A thumbnail shows the original tile before tinting. The material applies to the remaining original parts in the selected area. The fascia option colors the wide band around the instruments independently of the console and center bezel. STL imports have a separate solid color. **Reset all materials** drops the custom finishes and texture files. **Reset finishes** in the paint panel restores the vehicle's base color selections.

The preview stays in memory for the current selection. Changing vehicles, years or trims or reloading the app clears it. **Save layout** and stock package downloads exclude these edits. A saved view shows the current preview. **Export visible parts · GLB** includes visible local meshes with their assembled placement, color and any visible custom surface textures. Check the contents before sharing a capture or GLB.
