# 1997 Pontiac Grand Prix GTP sedan

**Which model is open?** This page covers the preserved 76-group exterior. The later [assembly and section study](grand-prix-assembly.md) adds a revised roof and glazing, a second wheel and hub study, the interior, L67 and MN7, engine bay and underbody. Its 311 groups and 67 cuts have their own measurements and limitations. The original notes below still apply to the earlier review.

The repository holds the authoring code and the readings, not the finished vehicle. Default downloads keep the separate provisional front cradle where available. If you have a compatible native study, follow the [local viewer guide](grand-prix-viewer.md).

This is a **visual exterior study** for the US 1997 W-body four-door GT with the B4S GTP Performance Package. The application is front-wheel drive, Series II supercharged L67, 4T65-E HD, QD1 five-spoke wheels and P225/60R16 tires. The evidence supports an exterior reconstruction. No complete car, glass opening, body-in-white or suspension stack was measured. The cockpit, engine bay, underbody, mounting interfaces and panel motion are outside the study. Dark backings and wheel housings are visual placeholders.

## Use in REVision

Open the local Grand Prix HTML in a modern browser. Select **Car** to see the assembled body or **Body study** to isolate a part, compare a local photograph, change finishes or export the visible selection. The standalone build starts on the sedan. A mixed private build accepts the fragment `#grand-prix`. Explicitly choosing a different trim, year or the coupe cannot select this body. Without a pack the existing components or dimension record remain available. A failed load shows an error and never substitutes a placeholder. The normal source build has no Grand Prix exterior assets.

- The opening configuration uses the Bright Red sedan and high-polished wheels on [US brochure page 4](https://xr793.com/wp-content/uploads/2017/02/1997-Pontiac-Grand-Prix.pdf#page=4). Six GT paint codes and three wheel finishes are illustrative. Paint matching and valid factory combinations remain unresolved.
- **Assembled dimensions** reads axis-aligned extrema of the selected native vertices, including all materials. Isolating a part changes what is measured. Spreading it on screen never changes the numbers. The 3D ruler requires reassembly. Empty space between selected parts counts toward a span.
- **Download full sized version** saves the original-resolution ZIP with all choices. **Export visible parts · GLB** saves the current selection in its assembled positions, with material and evidence labels. The optional [local input](model-downloads.md#optional-grand-prix-study) is independent of published models, stock pins and Windows installation.
- The separate offline **Grand Prix inspection** page needs no 3D context. Select one of 76 part groups, follow a cross-section, zoom, snap the ruler or inspect the camera residuals. Ruler exports include part, material, zero-based source row and triangle. The left profile is a simplified navigation diagram. Only the original triangle intersections feed the ruler. Pointer placement and the chosen section affect the result.
- The optional **Front frame** is a separate provisional reference. The hub flange overlaps the rotor study. Do not combine them to judge stock or swap fit.

## Sources and coverage

[US owner's manual, p. 6-73](https://www.buick.com/ownercenter/content/dam/gmownercenter/gmna/dynamic/manuals/1997/pontiac/grand_prix/1997_pontiac_grand_prix_owners.pdf#page=343) gives the principal body dimensions, tracks and blade length. [US sales brochure, pp. 15–16](https://xr793.com/wp-content/uploads/2017/02/1997-Pontiac-Grand-Prix.pdf#page=15) establishes B4S on the GT, QVG tires, wheel choices C and D, the wet-arm system, mirror choices, gearing and paint codes 16, 35, 41, 53, 81 and 89. Its 196.5, 72.7, 54.7 and 110.5 in figures are rounded. The matching fleet record retains the engine and gearbox identity. No engine mesh or plumbing is transplanted into the exterior.

The preserved [drawing and landmark readings](../vehicles/gp97/evidence.json) use the [1998 Canadian brochure](https://xr793.com/wp-content/uploads/2022/07/1998-Pontiac-Grand-Prix-CN.pdf). PDF page 3 identifies a GTP sedan, page 4 shows four doors, page 2 does not identify the body, and page 5 shows a coupe. Only the front end and wheelbase of that coupe inform the source. The side drawing controls most of the silhouette, door seams, glass, rocker, arches and moldings. Photographs constrain lamp outlines, grilles, pillars, bumper openings, rear glass, deck and mirrors. The five-spoke contour follows page 12. Shared dimensions alone cannot establish complete 1997–98 interchangeability.

[Datums](../vehicles/gp97/datums.py) define millimetres from the midpoint between the front hubs. X is left, Y aft and Z up. The estimated road plane is Z = −330.8 mm. The [camera solution](../vehicles/gp97/cameras.py) feeds the [outer surface](../vehicles/gp97/shape.py), [panel cuts](../vehicles/gp97/parts.py), [lamps](../vehicles/gp97/lamps.py), [trim](../vehicles/gp97/trim.py) and [wheels](../vehicles/gp97/wheels.py). Most of the original exterior mirrors the driver side. The fuel door is on the left. The new mirror glass, lettering, emblems and wiper paths account for side-specific differences. The top windshield edge was read at a shallow angle and may be off by 25 mm. Grille depth, door handles, spoiler section, tips and gap widths are estimates. Reference photos, scans and manual pages stay outside the packages.

## Differences and independent checks

The current reference is source `c32ceefb3deb` with overlays `518c3aaba400`. All values below are millimetres unless otherwise marked. Extra digits report numerical results on these files only. No manufacturing tolerance or physical measurement uncertainty has been established.

| Assembled extent | Model | US manual, converted from cm | Interpretation |
| --- | ---: | ---: | --- |
| Overall length | 4991.0 | 4991 | Includes front lettering |
| Body width | 1846.0 | 1845 | Inherited Canadian width |
| Width with mirrors | 2096.6 | — | Estimated housing, glass and pose |
| Roof height above estimated road | 1389.9 | 1390 | Based on drawn hub height |
| Wheelbase | 2807 | 2807 | Constrained |
| Front and rear track | 1568 / 1552 | 1568 / 1552 | Constrained |

The bare source was 4990.6 mm long. The end points above include the independent exterior additions. Agreement with a constraint checks the build. The accuracy of the freeform shell requires independent evidence.

### Comparison with Canadian survey landmarks

[Canadian Vehicle Specifications](https://carsp.ca/en/news-and-resources/safety-sources/canadian-vehicle-specifications/), 1997 row 490, groups four-door SE, GT and GTD labels. GTP coverage is uncertain. The source rounds to whole centimetres. The [measurement guide, sections 4.6–4.10](https://open.canada.ca/data/dataset/913f8940-036a-45f2-a5f2-19bde76c1252/resource/15dd7a58-f8c1-4ff0-84bf-200198ea17fb/download/guide_to_the_canadian_vehicle_specifications_databaseen.pdf) distinguishes panels, black bands and glass openings. [Measurement code](../vehicles/gp97/review/measure.py) applies the definitions to assembled triangles.

The [fleet records](../packs/gm-3800.json) include the 1998–2003 four-door GT/GTP rows 501, 544, 510, 512, 582 and 612. All repeat the 1997 A through G values with 1997 in the compilation field. The [guide, section 3](https://manuals.plus/m/02647196cbe11f0af0220cbe7feba99d694071146f06792d2b99ab327839543b) explains the carryover rule and [NHTSA’s CVS data dictionary](https://vpic.nhtsa.dot.gov/api/) defines MYR. These rows represent one set of landmarks. They cannot settle the trim or add six independent measurements.

| Landmark | Model | Survey | Model minus survey |
| --- | ---: | ---: | ---: |
| A · hood continuation at windshield | unresolved | 1270 | — |
| B · rear bumper center to top of lower dark band | 816.5 | 740 | +76.5 |
| C · tallest unobstructed vertical side opening | 368.7 | 380 | −11.3 |
| D · lower rocker to glass at the same Y | 762.2 | 750 | +12.2 |
| E · maximum outside span of the two roof moldings | 1182.9 | 1200 | −17.1 |
| F · nose to front axle | 1087.3 | 1090 | −2.7 |
| G · rear axle to tail | 1096.4 | 1100 | −3.6 |

F and G located the axles. Their rounded residual against overall length was split evenly, giving nominal overhangs of 1087 and 1097. A through E were excluded from shape fitting. The old checks at 1325, 785, 370, 764 and 1259 used different proxies. They must not be compared as a before-and-after accuracy score.

- A line fitted to the last 60 mm of hood crown and an extension of the first glass band intersect 1350.4 mm from the painted bumper center. That point lies 15.0 mm **ahead** of the actual glass. Using 30 to 100 mm of crown leaves it 14.4 to 15.4 mm ahead. The outer seal, bottom and top of the band are 1357.0, 1365.4 and 1386.4 mm from the same bumper.
- B changes to 787.0 at the outer seal or 795.5 at the band bottom. Neither explains the whole difference. C and D use Y = 1506.5. E uses Y = 1121.9. The roof finishing strips follow the 1997 drawing and a service width. Their endpoints and relationship to the survey car remain estimates.
- The [1997 crash report](https://nrd-static.nhtsa.dot.gov/reports/vehdb/v00000/v02800/v02855R001.pdf#page=4) identifies a 3.1 L sedan. It does not resolve the GTP bumper positions.

The [centerline detail](../vehicles/gp97/review/glass_edges.py) cuts the native triangles at X = 0. Choose **A · Cowl** or **B · Deck** in the worksheet. The bumper, twelve panel and glazing points, and all 115 displayed edges are checked against their original vertex and triangle records. Measurements run parallel to Y. The saved file includes the source indices, front projection cases and the seven annual row references.

At the front, the painted hood crown and leading cowl trim are 1321.8 and 1328.7 mm aft of the nose. Neither supplies the missing hood-to-glass intersection. At the rear, the decklid’s turned edge and nearby crest are 746.9 and 742.3 mm forward of the rear bumper. The latter is within 2.3 mm of the survey distance, on a different panel. Changing the endpoint to this crest would hide the discrepancy at the actual glass. The 76.5 mm residual stays open.

### Glass and sight lines

[NAGS 1999, p. 135](https://www.scribd.com/document/668415912/Catalogo-Nags-1990-1999-Stob) and [the later listing for related years, pp. 120–121](https://www.citsa.com.mx/admin/NAGS/Catalogo_NAGS_2000-2005_%28STOB%29.pdf#page=120) give replacement sizes. Read the catalog numbers as inches for these comparisons. The [Industria de Cristal Templado Pontiac table, p. 9](https://cdn.website-editor.net/e453b89d304b4e0da83b85de49360c62/files/uploaded/PONTIAC..pdf#page=9) differs on the windshield. The endpoints, treatment of curves and hidden sealing areas remain unknown.

| Pane | NAGS | Other listing | Exposed center arc / chord | Width at half arc, curved / straight | Maximum straight lateral span |
| --- | --- | --- | ---: | ---: | ---: |
| DW01288 / DW01289 with HUD alternative | 40.4 × 61.8 | 37.4 × 53.7 | 901.0 / 900.0 | 1513.0 / 1499.8 | 1632.4 |
| DB09114 / DB09115 | 36.8 × 55.0 | 36.8 × 55.0 | 1029.9 / 1026.3 | 1355.3 / 1341.5 | 1376.3 |

[Coach Glass](https://coachglass.com/how-to-measure-a-windshield/) describes edge-to-edge curved measurements through the center. To examine sensitivity, the worksheet cuts the exposed glass and dark band square to the center chord at 15%, 25%, 50%, 75% and 85% of center arc, measured from the forward edge. It also shows the straight chord. This comparison cannot establish the NAGS method. The replacement side-door figures include glass outside the clear opening. Do not stretch the model to these numbers.

### Brochure checks

1. The original reconstruction used 66 fitted landmarks. The 57 better-conditioned points had a median 3.4 mm distance to the fitted surface and a worst case near 20 mm. The nine weak points had a median 19.8 mm. Omitting the coupe view moved one better-conditioned point by 15 mm and the others by under 10 mm. These are fit residuals.
2. For an additional check, [project the exterior](../app/coach/grand-prix-photo.mjs) into the US page 4 scan, 1660 × 992 pixels. Front and rear wheel centers are (557.5, 727) and (1403.5, 709). The outer rim spans are 143 × 158 and 125 × 148 pixels. [The search](../vehicles/gp97/review/camera-check.mjs) projects the original 144-segment lip at radius 218 mm and X offset 85.55. It minimizes squared diameter residuals plus squared roll divided by 0.25° squared. Horizontal field of view 8–27° in 0.5° steps, yaw 21–36° and pitch −1–1.5° in 0.25° steps give one alignment at 13.5°, 29.25°, 0.25°, roll 0.041°. Projected spans are 141.1 × 158.3 and 123.0 × 147.7 pixels.
3. No body landmark determined that camera. At 31 columns from 100 to 1600, the median unsigned top-contour difference is 3.4 pixels and the largest is 9.5. The nose differs by −18.3 pixels and the tail by −0.8. A ±2° yaw change at fixed hubs changes the nose difference from roughly +4 to −42. The fold, lens, cropping and possible retouching limit inference.
4. At seven front, six rear and two fixed side-window columns, mean clear-height differences are +0.6, +2.3 and +9.6 pixels. The model sits higher in the image. Fixed-pane evidence is weak. At 19 windshield rows and 16 backlight rows, mean absolute **horizontal** differences at the rightmost projected seal are 3.7 and 4.5 pixels. The largest are 13.0 and 5.9. The outermost corner alone differs by under one pixel in each sample. Reflections and shallow slope limit the comparison. Use the worksheet or save the complete set from Body study.
5. [Page 13](https://xr793.com/wp-content/uploads/2017/02/1997-Pontiac-Grand-Prix.pdf#page=13) is a cutaway. [Plan readings](../vehicles/gp97/review/plan.py) use the 842 × 992 scan, nominal ends at 103 and 684.5, midline at 127.5 and outer side at 18.5. At 21 mm from center the modeled hood rear, roof front, roof rear and trunk front are respectively +59, +109, −100 and +36 mm aft of the scaled paint boundaries. At 605 mm from center the differences are +36, +59, +113 and −14. The roof edge difference even reverses sign. This drawing informed the joint trim. It cannot independently validate that trim or justify a single roof translation.

For reproducibility the US brochure PDF used for these readings had SHA-256 `bc16fb17d1136fe401314121ca303d010a5744d3ebd233fa242c0948078fec53`. Pixel coordinates refer to the full embedded spreads. No reference image is embedded in REVision.

## Where the sources disagree

| Feature | What the sources say | Used in the model |
| --- | --- | --- |
| Front edge of the hood | The photographs put it about 25 mm further forward than the drawing | Halfway |
| Rear edge of the hood | The sedan photograph puts it about 9 mm above the drawing, the front photograph about 13 mm | 7 mm above the drawing |
| Front edge of the roof | Slightly higher in the photographs | The drawing, lowered 2.9 mm to the published height |
| Middle of the spoiler | The rear photograph puts it about 20 mm above the drawing | Halfway |
| Exhaust tips | About 148 × 78 mm in the photograph, 162 × 51 mm in the drawing | 148 × 66 mm |
| Grooves in the front bumper | The drawing ends them at the corner. The front photograph shows them continuing toward the plate | The photograph |
| Body width at the front wheel opening | The sedan photograph puts one point 17 mm outside the published width, with a reading error of about 12 mm | The published width |
| Pillar between the doors | The sedan photograph puts it about 35 mm further back than the drawing | The drawing |
| Track, front and rear | 1568 and 1552 mm in the 1997 US manual, 1550 and 1562 mm for the sedan in the 1998 brochure | The US manual |

## Editable additions and evidence

The [review layer](../vehicles/gp97/review/pack.py) applies changes to an in-memory copy. The saved sections and earlier revisions remain available. The assemblies below are visual references. Geometry specified as an estimate is not a measured production surface.

### Body and glass details

- [Wiper catalog](https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/windshield_wiper_mirrors_instrument_panel_console_doors/wiper_system_windshield.html) lists two 22 in inserts, 22155433. The owner’s manual specifies 20 in. Default blade paths are 508.0 mm. The service alternative is 558.8 mm. Both pairs have estimated arm, hose, bridge, claw and parked geometry. No swept-area claim.
- [Roof joint listing](https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/body_moldings_sheet_metal_rear_compartment_hardware_roof_hardware/moldings_body_above_belt.html) and [GM 22743310](https://parts.chevrolet.com/product/gm-genuine-parts-roof-panel-joint-finish-molding-22743310) give a service blank approximately 56.33 in long and 26.27 mm wide. Only the width informs the section. The estimated 1062.8 mm path per side follows five positions on page 13. The supplied length is not an installed roof length.
- [Body moldings](https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/body_moldings_sheet_metal_rear_compartment_hardware_roof_hardware/moldings_body_below_belt.html) and the [emblem list](https://www.gmpartsoutlet.net/v/1997/pontiac/grand-prix/accessories--decals-and-emblems) identify the crest 20696860, door nameplate 10246507 and deck references 10246503 / 10255617. Letter shapes, relief and sizes are reconstructed estimates. The nose lettering references the shared front treatment on US pp. 3 and 6. The painted front pad remains. No personal plate is modeled.
- The [door badge check](../vehicles/gp97/review/registration.py) measures fractions between seams and horizontal trim. The local estimates are Y/Z 723.3/145.2 on US p. 4 and 716.2/147.7 on Canadian p. 3. The overlay uses 720/146. These two observations helped place the emblem.
- [Rear lamps](https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/starter_generator_ignition_electrical_lamps/lamps_rear.html) list 5978326 and 5978571/72. [TYC 11-5924-01 / 11-5923-01 replacements](https://www.autopartsprime.com/p/1997-pontiac-grand-prix-tail-light) and the US daylight photo support red and clear. The earlier amber rear highlight becomes red, keeping all lens cuts. Front indicators stay amber. The estimated high stop lamp projects to columns 669–707, rows 209–218 against roughly 669–705 and 208–215 on Canadian page 4. A [2001 service photo sequence](https://paulstravelpictures.com/GM-Pontiac-Grand-Prix-Third-Brake-Light-Bulb-Replacement-Guide/) is a secondary reference for the two positions only. Reflectors, flute depths and bulb details remain estimates.
- [Rear glass catalog](https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/rear_glass_seat_parts_adjuster/quarter_window_back_glass.html) distinguishes heated/antenna applications including 10402865 / 10402866. The optional 18-line heater diagram stays off by default. Its count and routing are illustrative. [The inside mirror listing](https://www.chevypartsdeal.com/parts-list/1997-pontiac-grand-prix/body-hardware/reveal-moldings) and [GM 13524917](https://parts.chevrolet.com/product/gm-genuine-parts-inside-rearview-mirror-13524917) support the manual service reference for 25603373. The 257.25 mm length comes from the successor. Pose, stem, housing and mount are estimated. The mirror starts hidden. The automatic alternative 10277770 is excluded.
- [Outside mirror listing](https://www.chevypartsdeal.com/parts-list/1997-pontiac-grand-prix/body-hardware/outside-mirrors) distinguishes assemblies 10312053/52 and glass 12530001/02. [1997 Burco application](https://www.thewrenchmonkey.ca/auto-parts/pontiac/grand-prix/1997/door-mirror-glass), [replacement reference](https://burcoinc.com/products/redi-cuts/side-view-mirror-1040) and [Dorman 56056](https://www.dormanproducts.com/p-67727-56056.aspx) inform the separate shapes. LH 2668 is flat, 6.75 × 4.875 in. RH 3573 is convex, 7.25 × 4.875 in. The modeled diagonals differ from 7.875 / 8.25 in by −1.54 / −0.32 mm. [Another catalog, rows 3124–3125](https://importglasscorp.com/pdf/SVR%20Mirror%20Application%20Chart%20Fall%202007.pdf#page=162) lists different extents. The [manual](https://www.buick.com/ownercenter/content/dam/gmownercenter/gmna/dynamic/manuals/1997/pontiac/grand_prix/1997_pontiac_grand_prix_owners.pdf#page=128) supports the passenger convex shape. Its illustrative 1270 mm radius is the midpoint of a [35–65 in range discussed by NHTSA](https://www.nhtsa.gov/interpretations/kesler23584). The warning is illustrative. No radius measurement, field-of-view or compliance test has been made.
- Each original pod had 14 nonmanifold edges and 28 opposing faces. The overlay retains 6526 vertices per forward pod and all 4828 mount vertices across both sides. At Y = 846 the retained surface meets the revised cup. Both checked shells have 19,319 vertices, 38,638 triangles and no unmatched or nonmanifold edges. Housing thickness, pose and adjustment remain unresolved.

### Wheels, tires and brakes

- The [1997 GM wheel list](https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/brakes_rear_axle_propeller_shaft_wheels_tires/wheels_wheel_covers.html) distinguishes QD1 silver 9592276 / cap 9592277, white 12362296 / cap 9592393 and V2C polished 9592642. The polished cap identity remains uncertain. The ABS mark, valve, sidewall size relief and finish are visual estimates. The [wheel listing](https://www.originalwheels.com/pontiac-wheels/grandprix1997rims.php) gives the 5 × 115 mm pattern. [Taz Wheels](https://tazwheels.com/1997-2002-grand-prix-wheel-16x6-5-5x115-6529/) and [All Used Rims](https://allusedrims.com/products/afwrpn511516sp20-0007-pontiac-wheels) inform the estimated +52 mm offset. Confirm by measuring the actual wheel.
- The catalog lists valve 274288 at 1.25 in. [TR-413 reference](https://miltonindustries.com/products/tr-413-tubeless-tire-valve) supports the visual family. Angle and position at radius 197 mm are approximate. No stem hole, air seal or compatibility claim. The [period GTP test](https://www.motortrend.com/reviews/american-car-faceoff) also describes 225/60HR16 tires. The nominal tire envelope is 676.4 mm in diameter, derived from 16 × 25.4 + 2 × 225 × 0.60. The modeled contact patch and tread are estimates. No brand, mold or date is inferred.
- The same GM wheel catalog specifies 20 black 10028614 covers, M24 × 2 internal, length 29 mm. [Dorman 611-605](https://www.dormanproducts.com/p-16028-611-605.aspx) provides a replacement 19 mm hex and 29 mm depth. The [cover master](../vehicles/gp97/review/cover.py) uses a smooth nominal opening and six flats. Its 13.9 mm barrel radius, internal relief, edge breaks and clocking are illustrative. The base is at the former 59 mm return, giving an outer station of 88 mm. The new master replaces the small rounded buttons while retaining the first 18 of 33 profile rings per pocket. [Dorman 98953.1](https://www.dormanproducts.com/p-16791-989531.aspx) is a separate replacement for steel nut 9594683. No steel nut, functional thread, seat or engagement is modeled.
- The [1997 supercharged service dimensions](https://charm.li/Pontiac/1997/Grand%20Prix%20V6-3.8L%20SC%20VIN%201/Repair%20and%20Diagnosis/Brakes%20and%20Traction%20Control/Specifications/Dimension%20Specifications/) support the 278 mm diameter on both axles, new thicknesses 32.2 / 11 mm and piston reference diameters 63.5 / 38 mm. The [front](https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/brakes/brake_caliper_front.html) and [rear](https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/brakes/brake_caliper_rear.html) caliper lists distinguish 18046200/201 and 88965666/667. The open channel, boss, wall thickness and orientation are schematic. Pads, pins and brackets are absent.
- [R1 Concepts front WDWH1-52004](https://www.r1concepts.com/product-details/1997-Pontiac-Grand-Prix-Geospec-Rotors-Ceramic-Series/2030411) gives height 52, bore 70.7, holes 16.2 on 118. [Rear WDWH1-52003](https://www.r1concepts.com/product-details/1997-Pontiac-Grand-Prix-Geospec-Rotors-Ceramic-Series/2030408) gives 50.5, 70.6 and 16.3 on 118. Their 32.3 / 11.04 thicknesses are recorded separately. [AYD front 10-50687, p. 10](https://www.aydtr.com/Uploads/media/NewtoRange/Passenger_Vehicles/2022/08/revise-newtorangeaugust-discs-2022.pdf#page=10) also lists 118. [Rear 10-50653, p. 7](https://www.aydtr.com/Uploads/media/NewtoRange/Light_Commercial/2022/06/ayd-newtorangejune-discs-2022.pdf#page=7) lists 115. The wheel circle remains 115. A different opening circle does not establish a different stud pattern.
- The [rotor recipe](../vehicles/gp97/review/rotor_specs.py) reuses the [brake library](../packs/brakes.json) inside references [BR55036](https://www.allrotors.com/part-1223-BR55036) and [BR55039](https://www.allrotors.com/part-1225-BR55039), 169.8 / 175.3 mm. Casting contours, 36 radial vanes, 32% front plate ratio, 7 mm web, wall gauge and edge breaks are estimates. One editable master per axle supplies both sides. Rotor Z = 0 is the wheel face. Cover Z = 0 is the opening. Local positive Z points outboard. Placement lives in [running gear](../vehicles/gp97/review/running_gear.py).

### Intersections and front frame

The old solid caliper wedges and deep cutout walls pass through the replacement discs. The revised channel and wheel returns preserve the projected spoke outline and the first 4 mm of roll at each opening. Only depth changes, with the corresponding inverse-transpose normal correction. On the left, the original number of vertices inside the test annulus was 224 / 138 on the front / rear calipers and 510 / 400 on the alloys. All four revised samples are zero.

[Targeted crossing checks](../vehicles/gp97/review/intersections.py) cover 64 mesh comparisons. Six comparisons have crossings, all where emblem or lettering relief meets a surface (9112 triangle pairs in total). The checks exclude coplanar contact, edge contact, complete containment and untested interfaces. Neither a zero count nor a projected silhouette proves clearance.

[Timken application catalog, p. 384, PDF p. 421](https://7000765.fs1.hubspotusercontent-na1.net/hubfs/7000765/Knowledge%20Base/Timken/Timken%201990%20and%20Newer%20Bearing%20and%20Seal%20Application%20Catalog%20For%20Automotive%20and%20Light%20Truck.pdf#page=421) lists 513121 front and 512150 rear for the 1997 front-drive car. The [existing 513121 reference](../packs/riviera-front-hub.json) lists flange diameter 145.5 and pilots 70.6 / 70.1. These are comparison values only. No Riviera mounting stack was copied.

The independent cradle reference is on a 0.1 mm grid. [The datum check](../vehicles/gp97/review/verify.mjs) removes its storage offset and samples the assembled display meshes without exploded transforms. The maximum front hub center deviation is 0.028 mm. The stud circle differs from 115 mm by at most 0.054 mm. At radii 42, 47 and 68 mm, twelve axial lines per radius per side give **about 7 mm of modeled overlap on all 72 lines**. From the wheel center plane outward, the flange spans 38 to 52 and the estimated rotor web spans 45 to 52. The nominal radial difference between the rotor holes and studs is 1.5 mm. The modeled studs end at 81.5, the covers at 88. None of these figures establishes thread engagement, interference on a physical car or a corrected wheel offset. Keep Front frame and the exterior separate until the stock stack is measured.

## Resolution and validation

The [five original sections](../vehicles/gp97/pack.py) share source `c32ceefb3deb8d5362c7a316e176643f379e63c30f139c31bb886f7a2aa07fc8` and 9 mm sampling. They contain 1,295,489 vertices and 2,270,641 triangles in 129 material and section batches. The maximum deviations at the four section joins are approximately 0, 0.060, 0 and 0.071 mm. The previous 87-row viewer pack rounded positions to a 0.1 mm grid. Its decoder reported dropping 30,653 collapsed or repeated triangles. The new input starts from the saved double-precision sections. Do not run the old `join` command for the native build.

[Independent source checks](../vehicles/gp97/review/source_check.py) account for every original vertex and triangle. This review retains 1,262,171 original vertices and 2,206,413 triangles. It changes only X on 67,020 wheel return vertices and corrects the tire winding and normals on 39,240 vertices without moving them. Four rear lamp rows change finish. The check counted 181 unchanged batches. The 33,318 superseded vertices and 64,228 triangles are preserved in the original files. Replacements and additions appear in 57 detail batches.

| Scope | Groups | Mesh batches | Vertices | Triangles |
| --- | ---: | ---: | ---: | ---: |
| Native package including options | 76 | 250 | 1,600,337 | 2,636,917 |
| Assembled default | 72 | 243 | 1,576,950 | 2,600,813 |

- [Packaging](../vehicles/gp97/review/pack.py) uses a reversible axis change to X left, Y up, Z forward. The native streams store 64-bit millimetres and normals, integer indices and eight-bit display brightness. Brightness is rounded and excluded from measurements. Each group can be restored to its authored order using the local proof. Decoded coordinates, normals, indices and brightness matched their pre-pack hashes. A dedicated material store avoids 13 conflicts with the Riviera.
- The default GLB uses 32-bit metres, normalized normals and 26 materials in the same right-handed scene axes, with the hub midpoint as origin. No triangle collapsed. The largest coordinate change from 64-bit millimetres to the display representation, across all layers, was under 0.000120 mm per axis. [Reimport](../vehicles/gp97/review/reopen.mjs) checked the file with GLTFLoader. [Khronos glTF Validator](https://github.com/KhronosGroup/glTF-Validator) 2.0.0-dev.3.10 found no errors, warnings, informational messages or hints. These are file checks.
- The [rotor](../vehicles/gp97/review/rotors.py) and [cover](../vehicles/gp97/review/cover.py) builds check one valid solid before and after STEP export, volume, scale, the five hole axes or six flats and key dimensions. Meshing the reopened solids at 0.018 mm and 0.08 rad produced 14,072 front rotor triangles, 9462 rear rotor triangles and 4468 cover triangles. Relative to the solids, the tessellated volumes differ by −0.00533%, −0.00642% and −0.00664% respectively. These numbers quantify conversion error only.
- The [section check](../vehicles/gp97/review/section_check.py) traced all 73,148 transverse and 3444 oblique glass segments to the source triangles. Maximum endpoint deviation was under 0.000000001 mm in these arithmetic checks. The worksheet includes 29 transverse planes, ten glass cuts and 44 plan comparisons. The section ruler measures the model, with no compensation for physical uncertainty.
- The default source build, local builds with and without the cradle, the Garage download and the control layouts were checked. A clean copy of the listed shared sources, the three files from the downloaded ZIP and the checked cradle reproduced the entire local HTML byte for byte with the same build tools and hardware inputs. The corresponding Core kit retained the two original Grand Prix profile drawings and no native sedan geometry.
- The browser control tests use an asset-stripped copy of REVision with WebGL disabled. The full payload was decoded separately with the app code and exercised without a renderer. The complete 2D worksheet was tested offline at 320 through 1360 pixels wide. **Live 3D appearance, performance and physical correspondence still need review.**

## Reproduce a private review

Use a fresh local directory three levels below the checkout root for `REVIEW` so the worksheet link to these notes resolves. Set `PACK` to a new input directory, `SECTIONS` to the matching five saved sections and `CRADLE` to the checked independent chassis folder. Replace the names in each command with the actual paths. Use Python with NumPy, SciPy and Shapely 2.1, the locked JavaScript dependencies, and a CAD interpreter with [the OCP dependency](../hardware/requirements.txt). The last two checks also use Playwright and local Chrome. See [validation](validation.md) for the general source tests.

Run one command at a time. Keep the outputs local and retain previous versions. Without saved sections, first run `python -m vehicles.gp97.pack SECTIONS N` once for each N from 0 through 4.

Run `python tests/grand_prix_surface.py` with the authoring dependencies to check signed distance, finite off-edge sampling and rejection of invalid positions. The [viewer input checks](grand-prix-viewer.md) need no scientific Python stack.

~~~text
python -m vehicles.gp97.check SECTIONS
CAD_PYTHON -m vehicles.gp97.review.rotors REVIEW/CAD-02
CAD_PYTHON -m vehicles.gp97.review.cover REVIEW/Cap-01
python -m vehicles.gp97.review.pack SECTIONS PACK --rotors REVIEW/CAD-02 --covers REVIEW/Cap-01
python -m vehicles.gp97.review.source_check SECTIONS PACK REVIEW/CAD-02 --covers REVIEW/Cap-01
python tests/grand_prix_inputs.py PACK
node vehicles/gp97/review/verify.mjs PACK CRADLE REVIEW/1997-Grand-Prix-GTP-sedan.glb REVIEW/Inspection.json
node vehicles/gp97/review/reopen.mjs REVIEW/1997-Grand-Prix-GTP-sedan.glb REVIEW/Inspection.json
python tools/build_app.py build REVIEW/REVision-Grand-Prix.html --grand-prix PACK --grand-prix-cradle CRADLE
node vehicles/gp97/review/download.mjs REVIEW/REVision-Grand-Prix.html REVIEW REVIEW/Inspection.json
python -m vehicles.gp97.review.intersections PACK --report REVIEW/Intersections.json
python -m vehicles.gp97.review.sections PACK REVIEW/sections.json
python -m vehicles.gp97.review.inspection PACK REVIEW/sections.json REVIEW/Inspection.json REVIEW/Grand-Prix-Inspection.html
python -m vehicles.gp97.review.section_check PACK REVIEW/Grand-Prix-Inspection.html
python -m vehicles.gp97.review.controls REVIEW/REVision-Grand-Prix.html REVIEW/Inspection.json --cradle
python -m vehicles.gp97.review.controls REVIEW/Grand-Prix-Inspection.html REVIEW/Inspection.json --worksheet
~~~

For a review without Front frame, pass `-` instead of `CRADLE` to the Node verifier, omit `--grand-prix-cradle CRADLE` and omit `--cradle`. Keep the checked model files together. The ZIP download excludes the local proof, chassis, CAD files and references.

Only when the workstation permits a full rebuild, an edit to the original photographic readings requires `python -m vehicles.gp97.cameras` before rebuilding. For any original geometry change, run `python -m vehicles.gp97.pack SECTIONS N` once for each N from 0 through 4 in a fresh folder. Mixed source fingerprints or steps fail validation. Overlay changes use the saved sections directly.

## Measurements that would help most

Use a known US 1997 GTP four-door first. Follow the [modeling guide](modeling.md), record the build and option codes, note repairs and replacements, and preserve the measurement setup, uncertainty and source units.

1. Measure centerline bumper to windshield and backlight at the actual seals, dark bands and guide-defined sight lines. Record hood crown and spoiler height relative to the hubs.
2. Measure both roof joint moldings edge to edge at several known stations. Record clear side opening height, lower rocker height and body width over the front arches.
3. Read the actual QD1 casting and finish codes and measure wheel center to mounting plane, hub pilots, rotor hat and web thicknesses, opening circle, flange and stud reach. Photograph both faces square to the axle with a scale.
4. Check both mirror outlines and their pose, blade inserts, emblem locations and lens markings on the same application. Retain a second independent angle or measurement for validation.
