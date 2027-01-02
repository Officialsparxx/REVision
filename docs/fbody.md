# 2002 Chevrolet Camaro Z28 coupe

![Left elevation of the 2002 US Z28 with removable roof panels and silver ten-spoke wheels](../vehicles/fbody/camaro.svg)

[Open the editable elevation](../vehicles/fbody/camaro.svg) · [Vehicle evidence](../vehicles/fbody/camaro.json) · [Front disc evidence](../vehicles/fbody/rotor.json) · [LS1 casting study](ls1-assembly.md)

**Visual study, low confidence in surface positions and fit.** This is the US fourth-generation, rear-drive Z28 coupe with the 5.7 L LS1 (VIN G), MM6 T56, closed removable roof panels and N96 wheels. It excludes SS, the Sport Appearance Package, convertibles and special-service equipment. The orange finish, side moldings, fog lamps and spoiler refer to [this six-speed coupe](https://bringatrailer.com/listing/2002-chevrolet-camaro-z28-28/). The color is illustrative.

**Source study in progress.** Open the [drawing and ruler](../vehicles/fbody/review.html) locally with the adjacent SVG, script and stylesheet. The ruler measures the YZ drawing. It cannot recover depth. Under **Evidence**, choose a Chassis Atlas JSON file to read it locally. The [section index](../vehicles/fbody/study.py) covers an exterior, four-seat cabin, partial underbody and wheels. Separate service studies cover selected mechanical parts. No new verified 3D output, host installation or Garage assignment is claimed.

This maintainer study contains original modeling routines, editable drawing data and public-source observations. See [NOTICE](../NOTICE) for the distinction between software and model content. The references are links. No source photographs, scanned drawings, manuals, donor meshes or built model archives are included.

## What sets the scale

The [2002 Chevrolet kit, printed pp. 3–6](https://manuals.plus/m/57e4c84ec6d2b1ab8b087c99ba51dcf482488247814e2da1af1a5b51e3259004.pdf#page=13) gives both unit systems. The [US brochure, PDF pp. 18–19](https://autocatalogarchive.com/wp-content/uploads/2016/05/Chevrolet-Camaro-2002.pdf#page=18) gives the inch dimensions, roof and wheel choices. Use the kit's millimetres without converting the rounded sales figures into new controls.

| Feature | Kit, mm | Published inches | Metric value rounded to 0.1 in |
| --- | ---: | ---: | ---: |
| Wheelbase | 2566 | 101.1 | **101.0** |
| Length | 4914 | 193.5 | 193.5 |
| Width | 1881 | 74.1 | 74.1 |
| Height | 1300 | 51.2 | 51.2 |
| Front track | 1542 | 60.7 | 60.7 |
| Rear track | 1540 | 60.6 | 60.6 |

**Wheelbase comparison failed.** The inch figure converts to 2567.94 mm. Keep the 1.94 mm discrepancy visible. The [1999 Camaro sheet 22](https://news.chevrolet.com/content/dam/company/no_search/heritage-archive-docs/vehicle-information-kits/chevrolet/1999-Chevrolet-Camaro.pdf#page=83) gives a provisional split of the remaining length. The earlier 1156 mm front and 1192 mm rear overhangs close against 4914 mm with the 2566 mm wheelbase. That equation checks their sum only. Do not carry over the 1999 roof height or tires.

In the vehicle frame the origin is midway between front wheel centers. X is left, Y aft and Z up. The nominal centers are (±771, 0, 0) and (±770, 2566, 0) mm, with zero steer, toe and camber for the drawing. The SVG uses (Y, −Z) in millimetres. Its estimated road plane clips the tire outline at 305 mm below the axle. A P245/50ZR16 gives a nominal unloaded radius of 16 × 25.4 / 2 + 245 × 0.50 = 325.7 mm. The 3D wheel retains that free envelope. Its extra 20.7 mm below the illustrative road is **not** a measured deflection.

### Reading the curves

The [left view](https://bringatrailer.com/wp-content/uploads/2024/03/2002_chevrolet_camaro-z28_20240312_064801-91733.jpg?w=620) is 620 × 413 pixels. Starting at the upper left, the wheel centers are roughly (128, 296) and (486, 292). Their separation suggests about 7.2 mm per pixel near the axle line. The apparent nose and tail span roughly 605 pixels, which gives only about 4.34 m with that same conversion. Perspective and depth matter. The ends of the car therefore follow the provisional overhangs. The photograph informs the side openings and contours. It cannot serve as a flat, calibrated side projection.

The [right rear](https://bringatrailer.com/wp-content/uploads/2024/03/2002_chevrolet_camaro-z28_20240312_065323-91750.jpg?w=620) and [overhead oblique](https://bringatrailer.com/wp-content/uploads/2025/10/2002_chevrolet_camaro-z28_DSC_2997-copy-08761-scaled.jpg?w=620) views inform the sail panel, roof strip, windshield sweep and wraparound hatch glass. The [later listing](https://bringatrailer.com/listing/2002-chevrolet-camaro-z28-62/) reports left-side damage. These views of one car cannot establish independent production geometry.

Edit the seven untransformed cubic paths in the SVG definitions. The [reader](../vehicles/fbody/design.py) takes one absolute move and explicit absolute cubic segments. Keep the decorative shading aligned manually. The crown and rail share the same four longitudinal spans. The belt defines the lower boundary of the side glass. The span across the car, roof camber, seams, reveals, seal radii and glass returns are estimates. The panes represent only outer surfaces. The two rim windows repeat at 72° with a 36° offset. The front and rear wheel openings are independent master curves for the body cuts, rolled lips and wheelhouse returns.

## Which parts can carry over

| Master | Supported reuse | Limit |
| --- | --- | --- |
| [LS1](../engines/ls1/casting/layout.py) | The existing block, liner, mount, clutch housing and service pan study has this exact application. The car references its source records. | Its origin stays on the crank at cylinder 1. Both mounts are unloaded. The 12628771 pan is a replacement. No transmission internals or host transform. The [other LS1 applications](ls1.md) inherit no installation. |
| [N96](https://www.gmpartsgiant.com/parts/gm-wheel-9594564.html) | Four placements use one wheel design. The 9594564 service listing covers 2000–02 Camaros. Require the same silver N96 option before considering another car. | [Sucher 5089A](https://www.suchertire.com/Detail/560/5089A) shows alternating windows and lists other wheel numbers. Check the casting, finish and [55 mm outside callout](https://www.gmpartsgiant.com/parts-list/2002-chevrolet-camaro/brakes_rear_axle_propeller_shaft_wheels_tires/wheels_wheel_covers.html). The Eagle RS-A tread family, silver cap, covered nuts and valve positions are estimates. The rim pad, valve hole and seats have no survey. |
| [BR55034](../packs/brakes.json) | [AllRotors](https://www.allrotors.com/part-1222-BR55034) references 18060640. The [existing catalog](../packs/gm-3800.json) links it to [GM 19202731](https://www.gmpartsgiant.com/parts/gm-rotor-19202731.html). Service coverage includes 1997–99 Riviera and 1998–2002 Camaro and [Firebird](https://www.gmpartsgiant.com/parts/pontiac-rotor~19202731.html). | Reuse the [Grand Prix solid construction](../vehicles/gp97/review/rotors.py) with the larger disc's own dimensions. No transfer of the Grand Prix rotor, studs, hubs, knuckles, calipers or installation. |

The wheel circle of 4¾ in is 120.65 mm. The disc has its own **estimated** 118 mm clearance-hole circle, informed by [Pronto](https://www.finditparts.com/products/6958709/pronto-rotor-br55034) and [ACDelco](https://parts.gmparts.com/product/acdelco-silver-non-coated-front-disc-brake-rotor-19241868). The replacement record gives 32.3 mm thickness. The [VIN G service table](https://charm.li/Chevrolet/2002/Camaro%20V8-5.7L%20VIN%20G/Repair%20and%20Diagnosis/Specifications/Mechanical%20Specifications/Brakes%20and%20Traction%20Control/Disc%20Brake%20System/System%20Specifications/) gives 1.26 in new. The difference is about 0.3 mm. Keep the replacement off the car. No seat, contact, interchange or safety conclusion follows from the sketches.

A second [type sheet for the Swiss application](https://www.dauto.ch/de/typenscheine/1ca613-chevrolet-camaro-z28) agrees on the wheelbase, both tracks and rear overhang. Its front overhang is 1150 mm, total length 4908 mm, width 1883 mm and height 1322 mm. Keep those market differences separate. The earlier cowl and glass-angle values reference specific points and visible openings. A slope between two outer panel ends is a different measurement.

## Shape, trim and reuse

| Area | Editing and evidence | Scope of the comparison |
| --- | --- | --- |
| Skin | [Sections](../vehicles/fbody/shape.py), [canopy](../vehicles/fbody/canopy.py), [lids](../vehicles/fbody/lids.py), [doors and quarters](../vehicles/fbody/sides.py), [panel tools](../vehicles/fbody/panels.py) | Continuous sections follow the elevation. The quarter carries the fuel door on the left. Only the right side carries the antenna. Examine the estimated curled rear glass at the belt. No inner sealing section or opening motion. |
| Lighting and aero | [Front](../vehicles/fbody/front.py), [rear](../vehicles/fbody/rear.py), [lamp optics](../vehicles/fbody/optics.py), [under-nose panels](../vehicles/fbody/airflow.py) | Facelift-specific fascia, recessed lamps, black grille, fog lamps, lower dam, vented side pans, separate rear colors and low spoiler. Lamp textures and reflectors convey appearance only. Exhaust ends are visible without an invented pipe path. |
| Glass and equipment | [Body evidence](../vehicles/fbody/body.json), [equipment](../vehicles/fbody/equipment.py) | [NAGS](https://www.scribd.com/document/668415912/Catalogo-Nags-1990-1999-Stob) and [CV1155](https://doczz.net/doc/1473221/windscreen---national-auto-glass-supplies) give different windshield size pairs. No inferred bonding aperture. [Burco 2623](https://mirrorglassplus.com/2623/) and [3522](https://mirrorglassplus.com/3522/) guide the handed mirrors. The wiper study uses 24 in. The 60.1 cm printed alongside it is inconsistent. |
| Cabin | [Dimension and option record](../vehicles/fbody/cabin.json), [roof and seating frame](../vehicles/fbody/cabin.py), [seats](../vehicles/fbody/seating.py), [trim section checks](../vehicles/fbody/sections.py) | Grand Prix patch and upholstery routines and Riviera lettering, with Camaro-specific controls. The prior [upper pad application](https://www.gmpartsgiant.com/parts/gm-panel-asm-10410583.html) overlaps 2000–02 Firebird. This says nothing about center bezels or the entire instrument panel. |
| Controls | [Instruments and wheel](../vehicles/fbody/controls.py), [dashboard](../vehicles/fbody/dashboard.py), [stack](../vehicles/fbody/stack.py), [console](../vehicles/fbody/console.py) | V8 cluster, four-spoke wheel, audio controls, manual pedals and Hurst knob. The [reported bezel opening](https://ls1tech.com/forums/wiring-stereo-electronics/1667419-97-02-camaro-radio-opening-dimension.html#post17601156) sets the [dial drawing](../vehicles/fbody/receiver.py). Exact donor trim, error and case depth are unresolved. Do not use the white replacement knob seen on M4907. |
| Rear cabin | [Doors](../vehicles/fbody/doors.py), [carpet and quarter](../vehicles/fbody/interior.py), [liner](../vehicles/fbody/overhead.py), [cargo trim](../vehicles/fbody/luggage.py) | Left and right switch sets differ. The CC1 panels remain closed. The deep well and removable covering have no second set of panels. Seat belts are visual guides without restraint or travel claims. |
| Underbody | [Wheelhouses](../vehicles/fbody/wheelhouses.py), [lower floor](../vehicles/fbody/underbody.py), [chassis record](../vehicles/fbody/chassis.json) | [Front liner numbers](https://www.gmpartsgiant.com/parts-list/2002-chevrolet-camaro/front_end_sheet_metal_heater/sheet_metal_front_end.html) agree across the 1998 and 2002 catalogs. The [RH rear inner panel](https://www.gmpartsgiant.com/parts/gm-panel-12532484.html) has Firebird coverage. No inferred LH part number. Compare the [MM6 hardtop floor](https://bringatrailer.com/wp-content/uploads/2018/11/2002_chevrolet_camaro_15423861178764daIMG_8832.jpg?crop=1&h=413&w=620) with the [CC1 underside](https://bringatrailer.com/wp-content/uploads/2024/03/2002_chevrolet_camaro-z28_20240312_074323-91827.jpg?w=620). Exclude [10292668](https://www.gmpartsgiant.com/parts/gm-reinforcement-asm-flr-pnl-ctr-use-1c1j-10292668.html) from this coupe. |

The [service register](../vehicles/fbody/exterior.json) tracks part numbers, side, option boundaries and candidates for reuse. Shared source does not authorize simultaneous vehicle assignments. Match each part, revision, market and condition first. One design can have separate mounting or trim studies. Do not copy a master to add a year.

### Three checks that remain open

1. **Occupant space.** The 2002 headroom targets of 944 and 894 mm influence the constructed seat levels. Matching them again would be circular. The earlier front seat grid gives 3050 mm and 124 in, which differ by 99.6 mm. The drawing uses the metric station. The earlier seat-adjuster mark and compartment rail project to Y 1116 and 3243 mm after subtracting the earlier front-axle grid. Keep these as comparison points. The conflicting 49.5 in rear hip figure also remains visible beside 1165 mm. The door and quarter tests measure the illustrated widths within height bands, without certifying occupant clearance.
2. **Wheels.** [Tread](../vehicles/fbody/tire.py) follows [another RS-A pattern view](https://www.bestonetire.com/tiredetail/?brand=goodyear&product_code=732333182) and uses the shared casing. Four longitudinal grooves and 60 repeats are a styling study. The [cap and valve](../vehicles/fbody/wheel_trim.py) reference the existing [274288 design](../vehicles/gp97/review/running_gear.py) using a rigid pose change. The [Camaro listing](https://www.gmpartsgiant.com/parts-list/2002-chevrolet-camaro/brakes_rear_axle_propeller_shaft_wheels_tires/wheels_wheel_covers.html) supports that part. No substitution of the complete Grand Prix wheel. The arch check projects all three vertices of each triangle against two separating directions on a nominal cylinder. A nonpositive bound is inconclusive. No steer, travel, tire bulge or loaded position is established.
3. **Floor.** The [passenger carpet](https://www.dmautosales.com/galleria_images/613/613_p15_l.jpg) and the lower pan share one [profile](../vehicles/fbody/floor.py), including a provisional right-side rise. Four traced channels use an approximate plane in the 620 × 413 image. Their positions depend on the assumed stations and rocker span. The brace is a visible surface. No fitted fasteners. The [wheel liner retainer](https://parts.gmparts.com/product/gm-genuine-parts-multi-purpose-push-pin-11589290) has an 18 mm head. Its 6.5 mm hole and 4.5–7 mm combined panel range do not establish liner gauge or placement.

## Mechanical references outside the car

- **Discs and friction parts.** [Front](../vehicles/fbody/rotor.json) and [rear](../vehicles/fbody/rear-disc.json) compare BR55034 and BR55050 using the existing rotor recipe. The latter adds an estimated parking drum. In [braking evidence](../vehicles/fbody/braking.json), distinguish earlier swept diameters from physical disc diameters. Four annular faces per axle give areas of about 1539.4 and 1093.6 cm², close to the [later kit](https://manuals.plus/m/57e4c84ec6d2b1ab8b087c99ba51dcf482488247814e2da1af1a5b51e3259004.pdf#page=12). Two right-side caliper and pad studies combine replacement illustrations with the earlier GM checks. Bracket, sliding, wheel and piston fit are unresolved.
- **FE2.** The [suspension record](../vehicles/fbody/suspension.json) uses the [245/50 row](https://charm.li/Chevrolet/2002/Camaro%20V8-5.7L%20VIN%20G/Repair%20and%20Diagnosis/Specifications/Mechanical%20Specifications/Alignment/Ride%2FTrim%20Height%20Specifications/). Z 37 and D 125 mm describe differences between specified suspension references. Neither is height above the road. Treat the [10164173 dimensions](https://parts.gmparts.com/product/gm-genuine-parts-rear-suspension-jounce-bumper-10164173) as a product envelope with a separate photographic check. Pitch, inserts and compression remain provisional. The [link](../vehicles/fbody/suspension.py) retains one design for four application positions with no host pose.
- **Propeller shaft.** The [driveline record](../vehicles/fbody/driveline.json) tracks the [aluminum six-speed application](https://www.yearone.com/Product/1982-02-firebird/d988) and two candidate spans with different slip yokes. [AAM 12479126](https://aamaftermarket.s3.amazonaws.com/resources/pdf/file-20160701132837.pdf#page=10) gives a 28.58 mm bearing OD and a 94.43 mm outer span. Its 65.71 mm lockup conflicts with older data and the nominal fractional inch width. The [joint and retainer](../vehicles/fbody/driveline_cad.py) stay separate from both yokes. No installed length, clip selection or wheel torque is implied.

- **Six-speed.** [GM application rows](https://www.gmpartsgiant.com/parts-list/2002-chevrolet-camaro/transmission_manual/manual_transmission.html) and [Auto Gear’s tag list](https://www.autogear.net/wp-content/uploads/2015/03/T56_Camaro_93_2002.pdf#page=1) distinguish the BBS 12561561 DXA (1386-000-020) from the standard-shifter DAX. The [gearbox study](../vehicles/fbody/gearbox.py) uses the existing [clutch housing](../engines/ls1/casting/housing.json) depth and face pattern. [TREMEC’s installation drawing](https://www.canadawideparts.com/fr/downloads/2009%20Tremec%20Mini%20Catalogue.pdf#page=6) gives 29.4, 26.6 and 31.9 in to the shift, mount and output stations. The [older TTC sketch](https://www.thirdgen.org/forums/attachments/transmissions-drivetrain-19/t56-swap-question-759261/information-tremec-t56-457281d1595598782#page=1) is a separate comparison. Its dimension B appears to use different endpoints. A [removed DXA assembly](https://www.ebay.com/itm/366074227794) guides the cover, case, extension and fittings. The uninstalled selector is separate from the in-car knob and gaiter. No clocking or installed shift position follows.
- **Pilot.** [Bearing study](../vehicles/fbody/pilot_cad.py) uses a provisional 15 × 27.68 × 18.2 mm envelope. Two partial end views in the [CT1078 listing](https://www.michiganmotorsports.com/transmission-and-converters/gm-14061685-small-pilot-bearing-98-02-camaro-97-04-corvette-04-06-gto-many-1999-earlier-gm-vehicles-ct1078/) guide the estimated 17-needle array. The count, retainer, races and seal have no factory section. The [transmission record](../vehicles/fbody/transmission.json) retains competing dimensions. No crank, clutch, hydraulic release or spline fit follows from the input projection.

### Open cooling-system question

The [GM assembly list](https://www.gmpartsgiant.com/parts-list/2002-chevrolet-camaro/cooling_system_grille_oil_system/radiator_assembly.html) identifies 52487149 with a 24⅞ × 17⅛ × ⅞ in core and outlet tank 52487850 for LS1 MM6. The automatic uses 52487150 with a different tank. The [2002 kit, printed p. 58](https://manuals.plus/m/57e4c84ec6d2b1ab8b087c99ba51dcf482488247814e2da1af1a5b51e3259004.pdf) describes two 312 mm five-blade fans. The [listed service blade](https://www.gmpartsgiant.com/parts/gm-fan-kit-e-22098787.html) has six blades in photos 2 and 4. Confirm the original revision, shroud offsets and tank mounts before modeling. These are research notes only.

## Camera checks

[Hand readings](../vehicles/fbody/photos.json) use pixels from the upper left of the exact linked crop. No photo or plate is included. The [survey](../vehicles/fbody/survey.py) estimates point positions and cameras with scale constraints on the wheel axes. Its initial positions, prior widths and lens model are assumptions. Points with no development readings are marked as seeds.

The [mesh comparison](../vehicles/fbody/compare.py) samples saved native sections. Only the camera moves during scoring. The registration list, omitted points and signed errors travel with each image. The development set uses lot 150495 and M4907. Reserve lot 59087 and the later lot 221283 for checking the fixed version. The latter is the same orange car with reported damage and carries less weight. Scores are pixels in individual images. No conversion to physical tolerances. If a reserved image is used to redraw a feature, record that change and identify another comparison.

## Reproduce one section at a time

Use fresh output folders and run one command at a time. The checks below work on files without starting a renderer. On a managed workstation, also follow its local workload handoff.

Use the repository's Node environment. Scientific Python needs NumPy, SciPy and Shapely 2.1. For commands marked `CAD_PYTHON`, select an isolated interpreter with the [project CAD binding](../hardware/requirements.txt).

```text
node tools/check.mjs vehicles/fbody/camaro.json vehicles/fbody/body.json vehicles/fbody/cabin.json vehicles/fbody/chassis.json vehicles/fbody/rotor.json vehicles/fbody/rear-disc.json vehicles/fbody/braking.json vehicles/fbody/suspension.json vehicles/fbody/driveline.json vehicles/fbody/transmission.json
python -B tests/fbody.py
python -B tests/fbody_survey.py
python -B tests/fbody_join.py
python -B tests/fbody_rotor.py
python -B tests/fbody_rear_disc.py
python -B tests/fbody_braking.py
python -B tests/fbody_suspension.py
python -B tests/fbody_driveline.py
python -B tests/fbody_transmission.py
python -B -m vehicles.fbody.survey build/fbody-01/survey.json
python -B tests/fbody.py canopy --save build/fbody-01/sections
```

Replace `canopy` with one section key at a time from [DEPENDENCIES](../vehicles/fbody/study.py). The test stages a compressed NPZ in float64 mm with ordered indices, original patch faces where available, labels and metadata. The GLB uses float32 metres (X, Z, −Y), preserving the original triangle order. Its four wheel roots share one definition set, with a half-turn about Z on the right. A failed load or stale source requires investigation. No substitute mesh.

Only after the relevant sections have passed, inspect the development views. Freeze the shape before checking the reserved views. The join reads the saved pairs, remaps references and rechecks streams without re-tessellation. Use a separate quiet turn for each command. Replace `LS1_DIR` with the existing checked [casting output](ls1-assembly.md).

```text
python -B -m vehicles.fbody.compare build/fbody-01/sections build/fbody-01/development.json
python -B -m vehicles.fbody.compare build/fbody-01/sections build/fbody-01/check.json --holdout
python -B -m vehicles.fbody.join build/fbody-01/sections build/fbody-01/review
node tests/fbody-viewer.mjs car build/fbody-01/review
node tests/fbody-viewer.mjs engine LS1_DIR
node vehicles/fbody/viewer.mjs build/fbody-01/review build/fbody-01/sections build/fbody-01/development.json build/fbody-01/check.json LS1_DIR build/fbody-01/Camaro.html
node tests/fbody-viewer.mjs packed build/fbody-01/Camaro.html
```

The standalone review starts on the drawing. In **Photo checks**, open a reference from its link or select an exact-size local crop to compare the observations and mesh projections. The file stays local. **3D study** requires an explicit load on a machine where rendering is permitted. Isolate a section or part, select a view or cut axis, or pick two triangle points. Every result refers to one frame. Changing assemblies clears the picks. **Files** has the unchanged car GLB, individual native archives, the independent LS1 GLB and STEP, evidence and camera data.

### Independent component examples

```text
CAD_PYTHON -B -m vehicles.fbody.rotor build/fbody-01/front-disc
python -B tests/fbody_rotor.py build/fbody-01/front-disc
CAD_PYTHON -B -m vehicles.fbody.rear_disc build/fbody-01/rear-disc
python -B tests/fbody_rear_disc.py build/fbody-01/rear-disc
python -B tests/fbody_braking.py front --save build/fbody-01/front-brake
CAD_PYTHON -B -m vehicles.fbody.suspension_cad jounce build/fbody-01/jounce
python -B tests/fbody_suspension.py jounce build/fbody-01/jounce --save build/fbody-01/jounce-mesh
CAD_PYTHON -B -m vehicles.fbody.driveline_cad joint build/fbody-01/joint
python -B tests/fbody_driveline.py joint build/fbody-01/joint --save build/fbody-01/joint-mesh
python -B tests/fbody_transmission.py gearbox
CAD_PYTHON -B -m vehicles.fbody.pilot_cad build/fbody-01/pilot
python -B tests/fbody_transmission.py build/fbody-01/pilot
python -B -m vehicles.fbody.bench gearbox build/fbody-01/dxa
node tests/fbody-viewer.mjs part build/fbody-01/dxa
python -B -m vehicles.fbody.bench pilot build/fbody-01/bearing --cad build/fbody-01/pilot
node tests/fbody-viewer.mjs part build/fbody-01/bearing
```

Repeat the applicable single-part procedure for `rear`, `link` and `clip`, changing the group and destination names together. CAD checks cover reopened geometry at the declared datums. The models do not assert installed clearance or suitability for service.

[Bench](../vehicles/fbody/bench.py) prepares one part in a new folder. Choose `gearbox`, `frontBrake` or `rearBrake` for the original visual studies. Add `--cad ORIGINAL_FOLDER` for `frontDisc`, `rearDisc`, `pilot`, `joint`, `clip`, `link` or `jounce`. After the independent checks, append the corresponding `--part BENCH_FOLDER` and, for solids, `--cad ORIGINAL_FOLDER` after the HTML destination in the review builder. Repeat that argument pair for additional components. Each keeps its own origin and source resolution. The output includes the referenced STEP, native solid where saved and report alongside each mesh pair. The disc drawing maps the original STEP outboard axis to X.

**Review status.** Public references and source reviewed. Insufficient memory headroom prevented local test runs. The numerical section checks, native and CAD round trips, fixed-mesh camera errors, archive readback and visual inspection remain open. This source study adds no release, host fit claim or catalog assignment.
