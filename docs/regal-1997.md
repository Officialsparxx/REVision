# 1997½ Buick Regal GS exterior, first study

The [shared exterior for 1997½ and 1998](regal.md) continues this work. This study and its Blender export stay available.

**Visual study · Low confidence · Revision 2.1**

This local REVision Garage study represents the US W-body front-drive, four-door Buick Regal GS with the supercharged 3800 Series II L67 and 4T65-E HD. It shows the solid roof, two-tone Bordeaux and gray finish and nine-opening wheel option. The drivetrain names identify the application. There is no modeled engine, transmission, engine bay, cabin or working suspension in this exterior.

![Revision 2.1 left side and an overlay of the front and rear lens outlines from revisions 1 and 2.1](regal-lamps.svg)

Both lens details use the same enlarged scale. The dashed amber outlines show revision 1 and the solid teal outlines show revision 2.1. Only the 2D illustration simplifies the projected contours. The 3D sources retain their original resolution.

Follow the [local build steps](#reproduce-locally) and open `build/regal-review/Garage.html` in a WebGL-capable browser. Choose **Body study** to inspect individual parts, compare the assembled shape with a local side photo or export visible parts in assembled positions. Choose **Accuracy** below the title to see evidence and limits for the current selection. Both dimension tables are available under **Dimensions**. Changing the diagram leaves the exterior alone.

The application matches one catalog entry. The 1997 LS, later GS sedans and earlier Regal bodies retain their own coverage. The emergency profile stays separate. The shared Series II geometry belongs to its supported installations. A Regal installation would need its own mount, plumbing, wiring and clearance evidence.

## Which dimensions were used?

The [US sales brochure, page 5](https://xr793.com/wp-content/uploads/2018/10/1997-Buick-Regal.pdf#page=5) lists the GS separately. The [owner’s manual, page 6-64](https://www.buick.com/ownercenter/content/dam/gmownercenter/gmna/dynamic/manuals/1997/buick/regal/1997_buick_regal_owners.pdf#page=340) gives different dimensions. Revision 2.1 follows the GS column throughout. The two references agree on wheelbase.

| Nominal dimension | Brochure, in | Manual, in | Model input, mm |
| --- | ---: | ---: | ---: |
| Overall length | 196.2 | 194.5 | 4,983.48 |
| Body width | 72.7 | 73 | 1,846.58 |
| Height | 56.6 | 56.5 | 1,437.64 |
| Wheelbase | 109 | 109 | 2,768.60 |
| Front track | 62 | 61.5 | 1,574.80 |
| Rear track | 61.3 | 61 | 1,557.02 |

The extra decimals come from converting inches. Manufacturing tolerances, trim-dependent measuring points and the actual dimensions of the photographed cars remain unknown. Length alone differs by 43.18 mm between tables.

[Canadian Vehicle Specifications](https://carsp.ca/en/news-and-resources/safety-sources/canadian-vehicle-specifications/) groups LS and GS in 1997 row 45. The overhangs are 109 and 113 cm. Combining those rounded values with the brochure wheelbase leaves a length difference of −5.12 mm. The model shares this difference equally between the two ends, giving 1,087.44 mm in front and 1,127.44 mm behind. The manual length would give −48.3 mm. No exact cut points are known.

The nominal P225/60R16 section gives a free radius of 338.2 mm. A hub height of 330 mm above a flat road and a visible wheel-center mark 100 mm outboard of the wheel center plane are estimates. Tire pressure and load remain unknown. The nine-opening wheel face uses the same design at all four locations. Unresolved features include finish, OE number, offset, seats and replacements. Dark backing behind the openings has no brake or clearance meaning.

## What changed

Revision 1 established the editable body, doors, glazing, wheel openings and separate trim. Revision 2 reshaped the hood and roof, glass border, mirrors, grille, bumper inlets, lamp bowls, continuous rear light panel, reverse strips, trunk opening and outlets. Revision 2.1 sets the indicator rim and fog-lamp trim underneath the clear covers and shortens the molding shadows at their tapered tips. The earlier files remain separate.

The primary references are [the Bordeaux 1997 GS, lot 193956](https://bringatrailer.com/listing/1997-buick-regal-gs-2/) and [the black 1997 GS gallery](https://www.hagerty.com/marketplace/auction/1997-buick-regal/3Qsy5GK383vxlDLiIQzP0U). See views 4 and 10 for the side checks, 7 and 12 for rear and front proportions and 17–38 for individual trim features. [The 1998 Canadian elevations, page 14](https://xr793.com/wp-content/uploads/2022/07/1998-Buick-Regal-CN.pdf#page=14) guide proportions only. The evidence record identifies photo locators, units and open questions. No source photographs or plates are embedded.

## How close are the photo projections?

The check reads the exported GLB and projects the actual meshes. It anchors both visible wheel centers on each image. The four comparisons below use the back end of each headlight and front end of each rear lamp. Each value is the absolute horizontal difference divided by the photographed hub span. Smaller values indicate closer agreement with that particular image.

| Black GS gallery, 25° field of view | Housing 1 | Housing 2.1 | Lens 1 | Lens 2.1 |
| --- | ---: | ---: | ---: | ---: |
| View 4, headlight | 2.98% | 0.07% | 3.33% | 0.48% |
| View 4, rear lamp | 2.92% | 0.51% | 2.79% | 0.01% |
| View 10, headlight | 2.36% | 0.56% | 2.72% | 0.15% |
| View 10, rear lamp | 2.16% | 0.24% | 2.03% | 0.77% |
| Mean of four unrounded differences | 2.61% | 0.35% | 2.72% | 0.35% |

The housing columns use all points in the main lamp mesh, including any returns embedded in the body. The lens columns use only the clear or ruby cover material. These projections compare two definitions of a lamp end against the same manually picked pixels.

The same images guided the changes. The camera uses assumed 0° yaw and 1° pitch, with horizontal fields of view of 13°, 25° and 38°. The mean for these lamp ends stayed near 0.35% in all three runs. Bumper ends move more with the camera. At 25° the projected deck edge sits about 1.3% of a hub span above its mark in both photos, and the right mirror differs by about 1.2% along the hub line. The dark ceramic border and the actual rear corner of the glass are tracked separately. Pixel picks, focal length, viewpoint and vehicle loading all contribute uncertainty.

A second check uses 15 marks from [two views of one 1998 GS, lot 271020](https://bringatrailer.com/listing/1998-buick-regal-3/). The mean absolute differences along and across the hub line were 0.19% and 1.27% of the image hub span. The original catalog profile averaged 0.36% along that line. The later car is a cross-check. Those views have already been inspected and cannot count as new blind evidence. None of these percentages is a vehicle accuracy score or a physical tolerance.

## Comparing the 1998 study

[Issue #3](https://github.com/Officialsparxx/REVision/issues/3) describes a separate 1998 GS. Both drawings use millimeters, with the origin midway between the front hubs, X left, Y aft and Z up. Preserve each drawing’s original placement. The 1997 rear axle lies at Y = 2,768.60 mm and the estimated road at Z = −330 mm. The 1998 study reports Y = 2,769 mm and Z = −327 mm respectively. Those small differences reflect modeling assumptions. Neither car has surveyed hub positions.

Compare both bodies against the same new views before selecting a common master. Separate measured year or trim differences from camera and loading effects. The 1998 photos above are already known to both studies. Image offsets expressed as a percentage of hub span cannot be compared directly with distances in millimeters.

## Resolution and checks

- The native file has 196 named parts, 441 material and topology batches, 2,313,181 vertices and 2,246,997 original polygons. The assembled GLB has 4,477,137 triangles. The paired JSON and gzip contain the full native double-precision coordinates in millimeters and the original indices. There is no mesh reduction.
- The front hub midpoint is the origin. The drawing and Blender axes are X left, Y aft, Z up. The stored native stream and GLB use X left, Y up, Z forward. Blender and GLB use float32 meters. The greatest observed per-axis float32 conversion difference was below 0.00012 mm.
- Independent GLB import in Blender 4.5 checked both wheelbases, both tracks, handedness and the exterior envelope. The body excluding mirrors measured 4,983.47 × 1,846.56 × 1,437.65 mm in the file. This confirms the chosen drawing scale. No real body deviation was measured.
- Both the Blender and GLB meshes passed targeted checks for mirror supports through glass, lighting details through clear covers and molding through door skins. Edge seals, housing surrounds and panel reveals deliberately overlap parent surfaces. The study uses open surfaces, estimated seams, opaque glass and visual backing. It cannot resolve hardware, panel motion, lens optics or fit.
- Garage embeds the same compressed geometry. The 25 layer exports and one complete export preserve every position and triangle index even after an exploded display. The original tire, wheel and panel geometry is also used for photo comparison. Offline browser checks covered isolation, PNG and GLB output, a synthetic side photo overlay, switching vehicles, a missing study and a retry. Phone tests used a simulated viewport.
- The next useful evidence would be calibrated 1997 side and rear views, actual axle-to-bumper measurements, loaded wheel-center height, and surveyed panel, glass and wheel datums. The disagreement on outside dimensions remains open.

## Reproduce locally

Use the [validation guide](validation.md) to install the Node dependencies and generate `build/hardware`. The study was checked with Python 3.12, NumPy 2.3.5, Node 24 and Blender 4.5. Browser tests use Python Playwright with Chromium. Run these commands from the repository root with a new `build/regal-review` directory. The review builder leaves earlier outputs intact.

~~~text
node tools/check.mjs examples/riviera-wheel-nut.json vehicles/reg97/evidence.json
python -m vehicles.reg97.export build/regal-review
python tests/regal.py build/regal-review
node tests/regal.mjs build/regal-review
blender -b --factory-startup --python-exit-code 1 --python vehicles/reg97/blender.py -- build/regal-review
blender -b --factory-startup --python-exit-code 1 --python tests/regal_import.py -- build/regal-review
python -m vehicles.reg97.garage build build/regal-review build/regal-review/Garage.html
node tests/regal-garage.mjs build/regal-review build/regal-review/Garage.html
python tests/regal_garage.py build/regal-review/Garage.html
~~~

To test switching between model packages, append `--stock <reviewed Riviera ZIP> <cradle directory>` to the Garage build command. The directory must contain the pinned chassis JSON and gzip. This is a local review build. It does not update public downloads, add an install ID, or authorize a new package. The evidence and image-space annotations are in `vehicles/reg97/evidence.json` and `vehicles/reg97/side-checks.json`.

Render each angle in a fresh Blender process to keep the studio, caption and lights out of the editable model.

~~~text
blender -b build/regal-review/Regal-GS-1997-Study.blend --python-exit-code 1 --python vehicles/reg97/render.py -- build/regal-review/front.png 46 3000 128
blender -b build/regal-review/Regal-GS-1997-Study.blend --python-exit-code 1 --python vehicles/reg97/render.py -- build/regal-review/rear.png -134 3000 128
~~~
