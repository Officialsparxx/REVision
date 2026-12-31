# 2014 Chevrolet Malibu

**Local visual study · Low confidence · Awaiting evidence review.** Begin with the US 1LS four-door sedan. This is the eighth-generation North American facelift, front-wheel drive, with a six-speed automatic. The [editable source](../vehicles/mal14/) describes the closed body and static cabin. It supports visual comparisons and experimenting with finishes and proportions. No scan, production body sections, verified joints or physical fit test are available.

## Using the model

- Open the local `REVision-Malibu.html` offline. Use **Trim** for the other selections. **Car** and **Body study** use the same native geometry. **Dimensions** intentionally shows a diagram. No emergency shell is supplied. On a load failure, return to the diagram or retry the same model.
- In **Body study**, isolate a layer, change paint, hide parts, separate or reassemble them. A 2.5L car without the green emblem can be illustrated by hiding **ECO or Turbo badge**. Photo alignment uses the assembled reference. An isolated GLB retains its original coordinates even when separated on screen. Measurements of a display separation are disabled.
- The all-scenes Blender file opens on the LS. Choose the scene by trim. The Outliner collections match the Garage layers. Wheel controls are empties at the four nominal centers. Local X rotates a wheel and Z turns its group. The static contact patch rotates too. A pose has no kinematic or steering meaning.
- **Save a working copy first.** The separate LS file is convenient for an independent design. In the all-scenes file, object poses and body paint belong to each scene. Mesh data and other materials are shared. Make the object data single-user before changing only one version. Read **Start here** in the Blender Text Editor. The ten named GLBs are separate triangle exports of the assembled selections.

## Applications

[GM's August 2013 car VIN card, p. 21](https://gsi.ext.gm.com/dealerworld/vincards/pdf/vincard14%20car%2008-13-13%20r1.4.pdf#page=21) lists eight US series. The [US sales brochure, pp. 13–17](https://xr793.com/wp-content/uploads/2017/07/2014-Chevrolet-Malibu.pdf#page=13) covers the ordinary retail range, dimensions, wheel faces, colors and packages. The last two selections below illustrate options. They are not additional trims. No other year, market, special-order combination or dealer accessory is implied.

| Selection | GM series | Engine / transmission reference | Tire and wheel appearance | Distinctions or limits |
| --- | --- | --- | --- | --- |
| LS 1LS | 1B | 2.5 L LKW / MNH | P215/60R16, R1H | Black mirrors, reflector lamps, corner blanks |
| LS 1FL Fleet | 1A | 2.5 L LKW / MNH | P215/60R16, LS face reference | Fleet guide projector lamps, wheel identity and mirror finish open |
| LT 1LT | 1C | 2.5 L LKW / MNH | P215/60R16, R1H | Body-color signal mirrors, projector lamps |
| LT 2LT | 1E | 2.5 L LKW / MNH | P235/50R18, Q48 | Painted ten-spoke wheels, fog lamps |
| LT 3LT | 1G | 2.0 L turbo LTG / M7W | P235/50R18, Q48 | Turbo lettering, plain lower rear cover |
| LTZ 1LZ | 1H | 2.5 L LKW / MNH | P235/50R18, PZJ | Machined faces, bright handles and outlets, LED-style rear lamps |
| LTZ 2LZ | 1J | 2.0 L turbo LTG / M7W | P235/50R18, PZJ | Closed sunroof and turbo lettering |
| ECO 2SA | 1F | 2.4 L eAssist LUK / MHH | P225/55R17, R1U reference | Limited-run illustration. Confirm actual equipment |
| 1LT Power Convenience | 1C | 2.5 L LKW / MNH | P225/55R17, R1U | Signal mirrors, side moldings and camera |
| 2LZ Electronics and Entertainment | 1J | 2.0 L turbo LTG / M7W | P245/45R19, Q68 | Five-spoke machined wheels and camera |

The [base record](../vehicles/mal14/evidence.json) lists locators and native units. The builder writes a separate evidence file for each row above. Equipment follows the [application table](../vehicles/mal14/applications.py). The review confidence stays low on every selection.

- **Fleet.** The [GM fleet guide, pp. 34–35](https://xr793.com/wp-content/uploads/2020/03/2014-GM-Fleet-Car-Truck-Guide.pdf#page=34) gives an earlier length of 191.3 in. The retail drawing says 191.5 in. No separate bumper geometry was established. The guide's 2013 image was excluded. A [1FL equipment record](https://s3.amazonaws.com/cdn.autoipacket.com/data/137/1987/2047967876/vehbuildspecs/2047967876.20230707.010742-VBS-01.pdf#page=1) leaves a QW0 wheel question. A halogen code alone does not settle the optics.
- **ECO.** [Edmunds](https://www.edmunds.com/chevrolet/malibu/2014/review/) describes a small eAssist run. Read the [cancellation report](https://www.greencarreports.com/news/1087614_2014-chevrolet-malibu-eco-mild-hybrid-canceled-base-model-equals-it-in-mpg) alongside the [2SA listing](https://www.thecarconnection.com/specifications/chevrolet_malibu_2014). The latter's 8.5 in width conflicts with the shared 8 in 17-inch appearance reference. The still-unconfirmed eAssist equipment is labeled separately. [GM PI1134](https://static.nhtsa.gov/odi/tsbs/2013/MC-10133101-9999.pdf#page=1) puts the eAssist emblem on the right and the LKW emblem on the left. Some LKW cars shipped without it. The service illustration's 38 and 10 mm dimensions constrain a drawing relative to estimated edges on the LKW only. The original part number is 22951191. [Later listing 84674415](https://www.tascaparts.com/oem-parts/gm-plate-driver-s-side-lh-84674415) is a service substitution. No replacement shape or individual as-built part is asserted.
- **Running gear.** The [GM service bulletin](https://static.nhtsa.gov/odi/tsbs/2015/SB-10057277-2361.pdf#page=1) identifies LKW with MNH 6T40. The [earlier press table](https://manuals.plus/m/3d43aace14a79b4d6c9d827e71840268791d32af1f4930b551499b19afc37233.pdf#page=6) says 6T45. The [gearbox catalog](https://www.gmpartsgiant.com/parts-list/2014-chevrolet-malibu/transmission_automatic/automatic_transmission_assembly.html) helps identify the codes. Powertrain codes identify the application only. No engine, gearbox, wiring, plumbing, brakes or suspension has been placed. No Series II or other car's fit result transfers.
- **Wheels.** The [2014 catalog](https://www.gmpartsgiant.com/parts-list/2014-chevrolet-malibu/brakes_rear_axle_propeller_shaft_wheels_tires/wheels_wheel_covers.html) and [wheel images and sizes](https://www.originalwheels.com/chevrolet-wheels/malibu2014rims.php) guide the visible faces. Candidate numbers in the application table do not identify the wheels on a particular car. No tread pattern, load, inflation, offset, bore, installed revision, seat, brake package or fastener is established. The five visible recess axes follow a 120 mm circle. The center and covers are cosmetic. The dark backing is a display mask.
- **Paint.** Names follow the retail book. RGB, gloss and metal response are estimates. Butte Red is a spring offering. The premium color packages for 1LT are excluded. Check Silver Ice against interior choice. The six fleet and eAssist swatches illustrate appearance only. No paint code or physical match is inferred.

## Cabin in Visual 2.0

With the whole car visible, open the Garage view menu. Choose **Dashboard**, **Steering wheel**, **Instrument cluster**, **Radio and climate**, **Center console**, **Left front door**, **Rear bench** or **Headliner**. The camera locations are inspection views. They carry no driver sightline or occupant claims. Use **Body study** to isolate and export any of the 21 cabin layers or 30 exterior layers. The GLBs and Blender scenes include the same selected parts.

| Selections | Upholstery illustration | Audio and climate | Seat controls shown |
| --- | --- | --- | --- |
| 1LS, 1FL | Cloth | Base CD, single zone | Power height, manual levers |
| 1LT | Premium cloth with leatherette bolsters | MyLink, single zone | Power height, manual levers |
| 1LT Power Convenience | Premium cloth with leatherette bolsters | MyLink, single zone | Power driver |
| 2LT, 3LT, 2SA | Premium cloth with leatherette bolsters | MyLink, dual zone | Power driver |
| 1LZ, 2LZ and 2LZ Electronics and Entertainment | Leather-appointed | MyLink, dual zone, heated-seat keys | Power driver and passenger |

The [US brochure, pp. 5–7 and 15–17](https://xr793.com/wp-content/uploads/2017/07/2014-Chevrolet-Malibu.pdf#page=5) and [LS interior photos, gallery 15–21, 23, 25 and 27](https://www.victorymotorsofcolorado.com/inventory/2014-chevrolet-malibu-ls/612900) guide the contours, trim and parked controls. The photographed LS has an aftermarket audio unit. The stock face follows the [GM manual, p. 7-3](https://assets.gm.com/manuals/chevrolet/2014_chevrolet_malibu_owners.pdf#page=165). See also pp. 5-8 to 5-9 for the US cluster and 8-1 and 8-4 for the two climate layouts. The [2014 instrument guide, p. 10](https://www.chevrolet.com/ownercenter/content/dam/gmownercenter/gmna/dynamic/manuals/2014/chevrolet/malibu/GTK_2014_Malibu_22898657_A.pdf#page=10) gives a 7 in diagonal for MyLink. Screen aspect, control placement and finishes are estimates. Screens are blank. The [ECO listing](https://www.caranddriver.com/chevrolet/malibu/specs/2014/chevrolet_malibu_chevrolet-malibu-eco_2014) supports the 2.4 L cabin example. Verify individual fleet and eAssist builds.

The [steering wheel listing](https://www.carspecs.org/steering-wheel-size/chevrolet/malibu/) gives 14½ in outside and 4 in grip circumference for this model year. The drawing uses a round grip and an estimated tilt. [Passenger dimensions](https://www.edmunds.com/chevrolet/malibu/2014/st-200484299/features-specs/) guide the scale of the trim. Seat rails, H-points, airbag and belt anchors, pedal travel, column interfaces, roof clearances and production part numbers remain unknown. No occupant or safety assessment is possible.

## Geometry and checks

The initial inventory found no matching Malibu master in this workspace. The 1997 Regal, Grand Prix, Riviera, Series II and existing hardware are separate applications. This work reuses their project conventions, native codec, Garage and exporter. A single editable loft, independently clipped skins, shared lighting apertures and per-face wheel masters cover all ten selections. The two 18-inch finishes share one visual shape. Retain the distinction if later part drawings reveal different sections. Keep any modifications in their own layers.

The drawing origin is midway between the front wheel centers. X points left, Y aft and Z up. Source millimetres become X left, Y up, Z forward millimetres in the Garage package and metres in GLB. Blender uses the drawing axes and stores float32 metres. The fixed reference height from road to axle is estimated at 320 mm. Section shape, roof, antenna height convention, shut lines, glazing, optical details, wheel dish and depth are estimates. The dark floor is only a visual backing. There are no native mechanical solids, drilled interfaces or claimed tolerances in this study.

| Reference | Input | Check |
| --- | --- | --- |
| Body envelope without mirrors | 191.5 × 73.0 × 57.6 in | Exterior 1.2 model spans about 4864.10 × 1854.19 × 1463.04 mm |
| Wheelbase | 107.8 in | 2738.12 mm on both sides |
| Front and rear track | 62.2 and 62.0 in | 1579.88 and 1574.80 mm at the tire center planes |
| Overhangs | 99 and 114 cm in the Canadian table | Split the −4.02 mm closure difference evenly, yielding drawing stations 987.99 and 1137.99 mm |
| Side opening | Canadian C 37 cm, D 80 cm | Maximum pane span 353.63 mm, base to rocker 803.61 mm at the same station. Differences −16.37 and +3.61 mm |

The decimals describe the numerical check. Manufacturing tolerances, measurement uncertainty and real model error are unknown. [Transport Canada's CVS](https://carsp.ca/en/news-and-resources/safety-sources/canadian-vehicle-specifications/) record 178 groups Canadian 2014 LS/LT/LTZ sedans. A and B guide lower glass stations. E guides the roof channels. C and D were held out, using guide p. 17 and actual native panel boundaries. The difference remains open. Body-year transfer, edge definition and the effect of trim on the exposed opening have not been resolved.

[Pixel landmarks](../vehicles/mal14/photo-checks.json) register the [LS photographs](https://www.victorymotorsofcolorado.com/inventory/2014-chevrolet-malibu-ls/612900) using wheel centers, outer lip bounds and an approximate horizon. Under the first focal assumptions the right and left views have median absolute component differences of 2.47 and 3.57 px. Both informed the shape. The [held-out LTZ side photograph](https://www.a-1autoinc.com/uploads/2/2/7/8/2278695/20260306-135251-resized_orig.jpg) has a median difference of 3.11 px and a 29.81 px nose discrepancy. Its former listing is unavailable, and the exact package is unconfirmed. The nose discrepancy ranges from 24.58 to 38.32 px over the tested lenses. These are image comparisons, with no calibrated focal length, lens correction, ground slope or survey. No physical error bound follows from them.

Exterior 1.2 has 938 native rows, 4,325,020 vertices and 5,321,640 polygons across the union of choices. The LS uses 423 named parts, 2,841,886 vertices and 3,601,915 polygons. The Garage triangulation produces 5,312,191 LS triangles. Byte-lane encoding, integer deltas and gzip are reversible. Each row carries hashes of the original float64 points and ordered polygon indices. No master was decimated, quantized or sourced from a third-party mesh. Display and GLB use float32 metres and split each quad along the first diagonal. The observed maximum numerical axis change was 0.000120 mm or less.

Visual 2.0 preserves the original 938 exterior rows and their decoded bytes. The builder checks their hashes before writing the table. The glass material lets more light through. The separate cabin raises the union to 1,879 rows, 5,619,082 vertices and 6,699,810 polygons. The LS uses 917 mesh parts, 4,058,734 vertices, 4,891,125 polygons and 7,518,841 display triangles. These counts describe resolution only. The ten-scene Blender file shares 1,277 mesh masters. Native control dimensions, the unmodified exterior, trim selection and every isolated layer are covered by the checks below.

## Rebuilding a local edition

Use Python 3.12 with [the authoring dependencies](../vehicles/mal14/requirements.txt), the repository's locked Node packages and Blender 4.5. The browser test also needs Playwright and Chromium. The first Garage argument is the parent of the normal Core hardware output described in [validation](validation.md). Choose new destinations to preserve earlier work. No online access is needed for generation.

```powershell
python -m pip install -r vehicles/mal14/requirements.txt
npm ci
$dest = "build/Malibu-local"
python -m vehicles.mal14.export $dest
python -m vehicles.mal14.garage build $dest "$dest/REVision-Malibu.html"
blender -b --factory-startup --python-exit-code 1 --python vehicles/mal14/blender.py -- $dest
blender -b --factory-startup --python-exit-code 1 --python vehicles/mal14/blender.py -- $dest --only 1LS
blender -b --factory-startup --python-exit-code 1 --python vehicles/mal14/render.py -- $dest "$dest/LS.png" --code 1LS
```

```powershell
$records = Get-ChildItem "$dest/Evidence" -Filter '*.json' | Where-Object Name -Match '^[123]' | Select-Object -ExpandProperty FullName
node tools/check.mjs examples/riviera-wheel-nut.json vehicles/mal14/evidence.json $records
python tests/malibu.py $dest
node tests/malibu.mjs $dest "$dest/REVision-Malibu.html"
python tests/malibu_garage.py "$dest/REVision-Malibu.html"
blender -b --factory-startup --python-exit-code 1 --python tests/malibu_import.py -- $dest
npm run lint
npm test
```

Tests rebuild the source, check both native readers, verify all axes, recess locations and sizes, and reject collapsed or folded display triangles. The Node test compares each entire export and each separate layer with its original data. The browser test checks all selections, capture, restored separation, photo alignment, vehicle changes, narrow layouts, missing data and retry. Browser and command-line shading normals can differ in the last bits. Positions, indices, material parameters and metadata must match exactly. Blender reopens each saved master and checks the exported GLBs independently.

No change to public packs, Community fingerprints, private designs, licenses or maintainer decisions. Next evidence priorities are control-point surveys, wheel identification by option, verified eAssist and fleet examples, calibrated multi-angle views and direct aperture measurements.
