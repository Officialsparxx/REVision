# 1997½ and 1998 Buick Regal GS sedan

This is a **visual study with low confidence**. One exterior serves both model years of the US four-door Regal GS with the supercharged 3800 Series II (L67) and the 4T65-E HD. It supports viewing, comparison with photographs and planning of further measurements. It is not fit, collision or manufacturing evidence. No car was measured by hand.

Included: outer panels and their gaps, glass, lamps, grille, bumpers, mirrors, handles, emblem and lettering, rear window heater, high-mounted stop lamp, wheels, tires, brake discs and exhaust tips. Not included: engine, cabin, underbody, structure, moving panels and license plate. Dark plates behind openings only stop the view through the car.

LS cars, coupes and other model years stay on their present records.

## Why one body

The project had two separate studies, one of a 1997½ GS and one of a 1998 GS. To see whether the years differ, the body was solved without the 1997½ car. Eight photos of a real 1997½ GS then got only their cameras from that body, and each point was placed again from these photos alone.

| Comparison | Number | Median | 90 % within |
| --- | ---: | ---: | ---: |
| Body without the 1997½ car, against its eight photos | 493 readings | 3.2 mm | 8.9 mm |
| Points placed again from the 1997½ photos | 114 points | 4.2 mm | 10.2 mm |

Two of the 114 points moved by slightly more than two standard deviations, fewer than chance alone would give. So the outer panels, glass and lamps of these cars show no difference larger than the reading accuracy. This compares one car of each year. Small running changes would go unnoticed.

[`years.py`](../vehicles/regal/years.py) holds what does differ: the published size table with its units, the name and the notes. The brochure sizes in inches and the Canadian sizes in millimetres agree within 2 mm.

The [first 1997½ study](regal-1997.md) stays available with its Blender export.

### What came from which study

- **1998 study:** panels, seams, lamps, glass and datums. It was closer to the eight photos of the 1997½ car, which it had never used. The median miss was 4 mm over 413 readings, against 13 mm for the first 1997½ study.
- **1997½ study:** the choice of emblem, script, letters, wheel badge, heater wires and stop lamp, the second photographed car, the Garage layers with their exploded offsets, and the size table in inches. The strokes and places of these details were read again from photos.

## Sources and what each one establishes

| Source | Used for | Notes |
| --- | --- | --- |
| [1998 Canadian brochure](https://xr793.com/wp-content/uploads/2022/07/1998-Buick-Regal-CN.pdf#page=14), PDF page 14 | Length, width, height, wheelbase, tracks, wheel design, side drawing | The drawing is vector art. Its lettering is mirrored, so it shows the left side |
| Same brochure, PDF pages 2, 3, 4 and 8 | Shape from photographs | The rear photo shows a black LS in front of black |
| [1997 US brochure](https://xr793.com/wp-content/uploads/2018/10/1997-Buick-Regal.pdf#page=3), PDF pages 3 to 5 | Shape from two photographs, GS size table in inches | Scans across a fold |
| [Listing of a 1998 Regal GS](https://bringatrailer.com/listing/1998-buick-regal-3/) | Shape, colors and small parts from seven photos. Two side photos give only the outline of both bumpers. Everything else in them is held out as a check | One 28-year-old car with new tires. It has a sunroof, which is not modeled |
| [Listing of a black 1997 GS](https://www.hagerty.com/marketplace/auction/1997-buick-regal/3Qsy5GK383vxlDLiIQzP0U), pictures 3, 4, 5, 7, 9, 10, 11 and 12 | Shape and small parts from eight photos | The right mirror is folded back about 25 mm and was left out |
| [1998 owner’s manual](https://www.buick.com/ownercenter/content/dam/gmownercenter/gmna/dynamic/manuals/1998/buick/regal/1998_buick_regal_owners.pdf#page=332), page 332 | Cross-check of the main dimensions | Agrees with the brochure to the centimetre |
| [Canadian Vehicle Specifications](https://carsp.ca/en/news-and-resources/safety-sources/canadian-vehicle-specifications/), 1998 row 48 | F and G place the axles. A to E are held out | Whole centimetres |
| [Rimex wheel data](https://www.rimex.com/wp-content/uploads/2020/10/wcsg.pdf#page=61), [front](https://www.allrotors.com/part-1223-BR55036) and [rear](https://www.allrotors.com/part-1225-BR55039) rotor listings | 5 × 115 mm bolt circle, 278 mm discs, 32.25 and 11 mm thick | Replacement parts for this application |

No artwork or photograph is stored in the project. [`evidence.json`](../vehicles/regal/evidence.json) holds positions only.

## How the shape is made

1. **Readings.** Named points and edges were read in the drawing and the photographs: seam corners, lamp tips, window corners, wheel openings and outlines.
2. **Joint solution.** One calculation finds the camera of every photo and the position of every point, from 741 point readings and 183 lines in 22 views. Left and right readings share one symmetric landmark. The result is in [`landmarks.json`](../vehicles/regal/landmarks.json), with the accuracy of each point.
3. **Surface.** A wall around the car, a lid for hood and trunk, side glass and a roof are each the smoothest sheet that passes the readings within their accuracy. Photographed outlines then pull the crown and the corners into place.
4. **Edges read in several photos.** The edges of both windows, the trunk seam and the outer end of the tail lamp are averaged from two to seven outlines.
5. **Size.** The readings alone leave the sides 2.9 mm too wide at the rear wheels, the nose 1.6 mm and the strips on the rear bumper 5.3 mm short. The finished surface is moved by these amounts to the documented width and length.
6. **Panels.** Seams, glass, lamps and mouldings are cut from that one surface, so neighboring parts always meet.

The left side is modeled and mirrored. Only the fuel door (left), the exhaust tips (right) and the lettering differ.

## Checks

All values are millimetres. They describe agreement with the named reference only. They are not tolerances.

### Against photos that had no part in the shape

| Check | Readings | Median miss | 90 % within |
| --- | ---: | ---: | ---: |
| Brochures alone, before any listing photo was used, against six photos of the 1998 car | 184 | 5.6 | 13.4 |
| Body without the 1997½ car, against its eight photos | 493 | 3.2 | 8.9 |
| Final landmarks, against points in two side photos of the 1998 car that no fit has used | 59 | 6.4 | 12.1 |

Only the camera was fitted to each photo. The first two rows are the strongest evidence, because they compare separate sources.

The upper outline of the car in the two side photos was not used either. Both show all of it 3 higher than the body, which the camera height leaves open. With that taken out, the photos differ from the body by these medians:

| Part | Left photo | Right photo |
| --- | ---: | ---: |
| Hood | +5 | +4 |
| Windshield | +3 | −1 |
| Roof | −5 | −2 |
| Rear window | 0 | −7 |
| Trunk lid | +8 | +5 |

### Corners

The far corner of a bumper, seen against the background, shows directly how far it reaches. These outlines were added last and moved the rear corners out by 10 to 16.

| Outline | Photos | Error before | Error now |
| --- | --- | ---: | ---: |
| Rear bumper corners, with the side views of the rear bumper | both cars, one brochure | 10 | 6 |
| Front bumper corners | both cars | 7 | 4 |
| Front corner in the 1997 brochure, an older reading | one brochure | 6 | 3 |

The errors are root mean squares, and all three rows are part of the fit. The same photos show that the glass of the headlamp stands about 15 in front of the joints between its chambers, which are seen through it.

### Against the Canadian survey

A to E follow sections 4.6 to 4.10 of the [survey guide](https://open.canada.ca/data/dataset/913f8940-036a-45f2-a5f2-19bde76c1252/resource/15dd7a58-f8c1-4ff0-84bf-200198ea17fb/download/guide_to_the_canadian_vehicle_specifications_databaseen.pdf). They were not used for the shape.

| Dimension | Model | Survey | Difference |
| --- | ---: | ---: | ---: |
| A · front bumper to where the hood line meets the windshield | 1366 | 1250 | +116 |
| B · rear bumper to the top of the black band on the rear window | 801 | 720 | +81 |
| C · tallest side glass | 382 | 380 | +2 |
| D · rocker to side glass at the same place | 766 | 760 | +6 |
| E · across the outer edges of the roof strips | 1090 | 1150 | −60 |

C and D agree. A, B and E do not. Photos of two real cars place both windows and the roof strips within about 15 of the model, so the survey values do not fit these cars by the guide's definitions. The reason is unknown. For B the height of the black band is an estimate. Without it the difference is +24. These three stay open until someone measures a car.

### Finished parts

| Size | Model | Documented | Difference |
| --- | ---: | ---: | ---: |
| Length | 4984.0 | 4984 | 0.0 |
| Width without mirrors | 1844.9 | 1845 | −0.1 |
| Height | 1439.2 | 1438 | +1.2 |

The surface was fitted to these sizes, so the table shows only that cutting and shaping the parts kept them. It is not an independent check.

- **Mesh:** 3,086,976 triangles in 42 part groups, built in five lengths. Where two lengths meet, their points lie at most 0.09 apart. All normals have unit length, and at most 0.2 % of the triangles in any row face away from their normals.
- **Pack:** the app's own decoder reads all of it. No part changes its extent or its mean position by more than 0.05, which is half a step of the stored grid.
- **Repeat:** the rear section was built twice from one source and gave identical data.
- **Openings:** 28 pictures around the left side were searched for daylight through the car and for painted panels seen from behind. What remains is the view through the lower wheel windows and beside the air dam, where the underbody is not modeled, and specks of a few pixels.
- **Garage:** the study loads for the 1997 GS and the 1998 GS and for no other car. All 25 layers export without moving a point. This was checked in Node, and the controls of the page in a browser without graphics.
- **Not tested:** the 3D view in a browser or on a graphics card.

## Where the sources disagree

| Feature | What the sources say | Used in the model |
| --- | --- | --- |
| Ride height | The drawn wheels put the hubs 329 mm above the ground. They measure 306 to 330 mm on the 1998 car and 304 to 328 mm on the 1997½ car | 319 mm, which leaves the photographed roof at the documented height |
| Hood edge above the headlamps | An even curve from grille to lamp would stand about 30 mm further forward than the glass allows | The upper edge of the glass, placed by one low and one high photo |
| Roof | A brochure scan and one wide-angle photo put it 16 to 18 mm lower than the other photos | The others. These two count less |
| Rear bumper corners | Four photos place them between 18 mm inside and 7 mm outside the model | The smooth middle, 6 mm root mean square |
| Lower edge of the rear window, middle | The drawing puts it 25 mm behind the visible edge in the straight rear photo, which looks over the lid | The drawing |
| Air dam | The side drawing shows only its outer end. Two photos put its middle about 150 mm further forward | The photos |

## What is documented, solved and estimated

- **Documented:** overall length, width and height, wheelbase, tracks, rim size, tire size, bolt circle, disc diameter and thickness.
- **Solved from drawing and photographs:** all outer panel outlines and seams, glass outlines, lamp and grille openings, bumper strips with their height, bumper shelf and plate tray, mirrors, roof strips, wheel openings, wheel windows, exhaust tip positions, places and strokes of the lettering, reversing light bars and heater wire spacing.
- **Estimated:** panel gap widths, edge radii, depth of the tail lamp and plate recess, the trough below the windshield, lamp reflectors and bulbs, grille bar section, wiper shape and pose, mirror wall and glass depth, handle cup depth, wheel section and offset, brake caliper, tire tread, relief of the lettering, stop lamp housing, width of the black glass borders, exhaust length, height of the hood creases, and all colors.
- **Unknown:** everything behind the visible surface, tolerances, fit of any part, and differences to 1999–2004 cars.

## One chassis for both years

Both years share the datums in [`datums.py`](../vehicles/regal/datums.py): origin midway between the front hubs, wheelbase 2769 mm, tracks 1576 and 1556 mm, hub height 319 mm (estimated). A chassis model that uses them stands in the same place under both.

GM parts lists support the same step for the real parts. They name service parts. They do not prove what left the factory, and equal numbers are no fit check of a model.

| Part | 1997 and 1998 Regal | 1997 Grand Prix |
| --- | --- | --- |
| Front frame (cradle) | 10339790 | same |
| Front hub kit | 12429204, 84641365 | same |
| Front stabilizer bar and link | 10284146, 19417578 | same |
| Front strut mount and bearing | 25875709, 908554 | same |
| Front lower control arm, left and right | 10328905, 10328906 | 22947664, 22947663 |
| Rear knuckle, left and right | 23130696, 23130695 with FE2 or FE3. 18023001, 18023002 with FE1 | 23130696, 23130695 |
| Rear hub | 12413091 | same |
| Rear strut | 88965469 | same |
| Rear stabilizer bar | 10243923 with FE3, 10274736 with FE2, 10243922 with FE1 | 10243923 |
| Rear stabilizer link | 20985982 | same |
| Rear trailing arm | 15820927 | 10282766 |
| Rear lateral rods | 10329687, 10329688 | 10329694, 10329695 |
| Rear springs | eight numbers by weight code | four others by weight code |

Lists: [1997 front](https://www.gmpartsgiant.com/parts-list/1997-buick-regal/front_suspension_steering/suspension_front.html) and [rear](https://www.gmpartsgiant.com/parts-list/1997-buick-regal/frames_springs_shocks_bumpers_fascias/suspension_rear.html), [1998 front](https://www.gmpartsgiant.com/parts-list/1998-buick-regal/front_suspension_steering/suspension_front.html) and [rear](https://www.gmpartsgiant.com/parts-list/1998-buick-regal/frames_springs_shocks_bumpers_fascias/suspension_rear.html), [Grand Prix front](https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/front_suspension_steering/suspension_front.html) and [rear](https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/frames_springs_shocks_bumpers_fascias/suspension_rear.html). The [frame listing](https://www.gmpartsgiant.com/parts/gm-frame-10339790.html) names the 1997–2004 Regal and the 1997–2003 Grand Prix.

What follows for the models:

- One Regal chassis can serve 1997½ and 1998. For the parts in the table the two lists agree. They differ in one extra rear hub (7470549 with JL9) and one front stabilizer insulator (10275556) in 1997, and in a few option codes.
- The Grand Prix front frame study can be the starting point for the Regal, because GM lists one service number for both frames. The front lower arms, trailing arms, lateral rods and springs need their own Regal versions.
- The wheelbase of the Grand Prix is 110.5 in, against 109.0 in here. Behind the front frame, its chassis does not carry over without changes.
- Open: which of FE1, FE2 and FE3 the GS had, the front knuckles (only the 1998 list shows one, 23127630 for the right side), and every measured position.

## Show it in Garage

[`garage.py`](../vehicles/regal/garage.py) writes the finished body once for the local study loader and lists both cars, each with its own size table. Add `--year 1997` or `--year 1998` for a single one.

```text
python -m vehicles.regal.garage SECTIONS STUDY
python -m vehicles.regal.garage SECTIONS STUDY --html build STUDY/Garage.html
```

The second line needs Node packages and `build/hardware`. The study loader in `tools/build_app.py` binds each listed car to exactly one catalog selection. `python tests/shared_exterior.py` and `node tests/shared-exterior.mjs` check this without vehicle data. The viewer works out its shading from shared points, so reflections near panel edges can differ slightly from pictures of the saved sections.

## Reproduce

Run each step from the repository root, one at a time. A section takes about half a minute and half a gigabyte of memory.

```text
python tests/exteriors.py                         shared code on simple shapes with known answers
python -m vehicles.regal.check                    surface, held-out photos and survey sizes
python -m vehicles.regal.pack SECTIONS 0          first of five sections, then 1, 2, 3 and 4
python -m vehicles.regal.pack SECTIONS join       viewer pack from the five sections
python -m vehicles.regal.check SECTIONS           sizes, section joins and mesh health as well
python -m vehicles.regal.cameras                  solve the readings again (rewrites landmarks.json)
```

The general code is in [`vehicles/common`](../vehicles/common), the car itself in [`vehicles/regal`](../vehicles/regal). The [Grand Prix study](grand-prix.md) uses an older copy of the same methods.

## Measurements that would help most

Use an unrepaired GS sedan of either year. Record tire size and pressure, option codes and any replaced panels. Follow the [modeling guide](modeling.md).

1. Hub height, wheel opening height and roof height above the ground at all four corners.
2. Bumper to the visible foot of the windshield and of the rear window on the centerline.
3. Distance across the outer edges of the roof strips at three places.
4. Body width at the front and rear wheel openings, at the accent strip, and the shape of all four bumper corners against a straight edge.
5. Panel gaps, plate recess depth and headlamp depth behind the hood edge.
6. A side photo from at least 15 m with a scale, square to the car.
7. The suspension code on the options label, and the bolts of the front frame measured from the front hubs.

## Before the app uses it by default

- The maintainer decides whether the study is shown and how it is labeled. It must keep its status text and must never replace a more detailed body silently.
- Rights to the brochures and the listing photos remain with their owners. Only links and positions may be shared.
