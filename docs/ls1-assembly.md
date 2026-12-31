# LS1 casting and clutch housing

**Estimated geometry with low confidence in physical placement and fit.** The reference is a US 2002 Chevrolet Camaro Z28 coupe, fourth generation, rear drive, VIN G, with the Gen III 5.7 L LS1 and MM6 T56. This is a separate, opt-in study. The [factory application list](../engines/ls1/applications.json) stays independent. No Corvette, GTO, Holden, automatic, host-car or swap arrangement inherits these placements.

The model has 26 solids from 13 designs. [One placement table](../engines/ls1/casting/layout.py) drives the native assembly, STEP, GLB and section cuts. Eight instances reuse the liner, five main caps use three patterns, and two mounts use one set of four parts. A rigid turn places the second mount without reflecting it. The block, bellhousing, oil pan, baffle and service fitting have individual definitions. All assembly positions are unloaded.

![Longitudinal section through the LS1 crank and cam axes, with pan and housing dimensions](ls1-section.svg)

*Cut through the assembled STEP at X = 0 mm, with the front at left. The viewer exports this same section. Green dimensions follow construction references and orange dimensions show estimates.*

## Inspect the study

Open `LS1.html` locally in a current browser. WebGL 2 enables the 3D view. The page embeds its data and both complete model downloads. Only the external evidence links need a connection. A load failure is explicit. The user can still inspect the separate sections and coordinate table. In a local review with a matching inspection sheet, choose **Export → View inspection sheet** for a static image of the same GLB. Without WebGL you can also open it explicitly from the status panel.

- **3D model** — Orbit, pan, zoom or change views. Pick a part on the model or by name. Use **Block & liners** for the group and **Aluminum cylinder block** for the bare casting. Isolate, hide or spread the parts. A spread liner illustrates construction, not a service removal procedure. The liners are cast in.
- **Measure** — Pick two locations or one of 16 presets. For direct selection in 3D, use **Pick on model** and choose a point group. Click a dot to set the active end. Selection alternates between A and B. Rotate to separate overlapping dots. The lists work with or without 3D. Both the coordinates and signed difference use the assembled engine frame. The straight-line distance includes all three axes. Markers show through the geometry. Changing modes restores the original display selection and spread. The CSV carries the point status, unit vector, record key and unverified scope. The unit vector gives an axis, without implying an insertion direction.
- **Sections** — Ten cuts through the reopened STEP. Inspect the crank and cam, barrel, main bearing, right deck, both housing interfaces, filter pad, pan rail and two mount views. Zoom and drag, then export the complete sheet as SVG. Measure from the model or the labels. A printed sheet can be scaled by the printer.
- **Evidence** — Select a component to see the application, revision, source locators, catalog values, estimates and gaps. Each link describes what that source supports.
- **Export** — The complete, assembled STEP and GLB never include a camera transform, selection color, exploded offset or measurement glyph.

The origin lies on the crank axis in the transverse plane of cylinder 1. CAD and reports use millimetres. **+X** is vehicle left, **+Y** aft, **+Z** up. The glTF conversion is `(X, Z, −Y) / 1000` in metres. A selected envelope is measured in the engine frame. An individual master can use local manufacturing axes. Use the named assembly or its saved placement matrix to recover the posed coordinates.

## How to interpret the geometry

The editable [datums](../engines/ls1/casting/datums.py) use the existing [core](../engines/ls1/core.json). The 99 mm bore, 92 mm stroke, 90° bank angle, 4.400 in spacing and 9.240 in deck establish the basic construction. The 0.9488 in bank stagger and the station of the end faces relative to cylinder 1 remain provisional. The diagram in [the original study](ls1.md) is a separate reference, including the nominal strokes and schematic crank motion.

### Cylinder block

The [casting record](../engines/ls1/casting/block.json) and [feature program](../engines/ls1/casting/block.py) describe the 12559378 family. The [photographed block](https://www.ebay.com/itm/286268761734) identifies the casting by its mark. No date code on a particular 2002 donor was verified. The [earlier GM specification](https://news.chevrolet.com/content/dam/company/no_search/heritage-archive-docs/vehicle-information-kits/chevrolet/1999-Chevrolet-Camaro.pdf#page=50) gives the 519 mm length. Its centering about the bank mean is a modeling choice. A [Gen III comparison](https://www.motortrend.com/how-to/0603tr-chevy-gen-3-small-block-tech) gives a 460 mm width without endpoints. Assignment of that width to the two front lugs is estimated.

The [2002 service tables](https://manuals.plus/m/57e4c84ec6d2b1ab8b087c99ba51dcf482488247814e2da1af1a5b51e3259004.pdf#page=53) give 69.871–69.889 mm at the main housings and 21.417–21.443 mm for the lifter bores. The 69.880 and 21.430 mm CAD sizes are arithmetic midpoints. The [MAHLE first-design cam bearing data](https://www.mahle-aftermarket.com/media/local-media-north-america/pdfs-%26-thumbnails/catalogs-and-literature/engine-bearings/eb-20-18.pdf#page=513) inform the stepped cam tunnel. The [EM69ATC](https://www.epartrade.com/uploads/contents/377767a1-6414-11e8-be4b-560001755c9c/2019/01/EM69ATC-Manual-011019.pdf#page=102) and [F79A](https://rottlerdynamics.com/wp-content/uploads/legacy/F79A-Manual-050919.pdf#page=105) machine tables give 4.885 in to the cam. A [second source](https://www.onallcylinders.com/2017/10/12/ls1-engine-specs-performance-bore-stroke-cylinder-heads-cam-specs/) gives 4.914 in, about 0.74 mm different. The latter discrepancy remains open. The machine tables also differ on lifter entries. The repeated local lifter pattern is inferred.

The [H75 example](https://d27kz3h5jc94vh.cloudfront.net/1779291922H75-Manual-082521.pdf#page=68) puts the rail 2.60 in or about 66 mm below the crank. This model uses 66 mm. The [racing pan listing](https://www.cantonracingproducts.com/canton-11-280-oil-pan-for-gm-ls1-open-chassis-steel-circle-track-rear-sump-pan/) implies a different datum from its two heights and was excluded. Main-web and cap forms, liner OD and length, heat-treatment details, thread depths, gallery exits, coolant cores and wall variation require physical evidence. The cast-looking material colors only distinguish surfaces and components.

### Bellhousing

The [housing evidence](../engines/ls1/casting/housing.json) distinguishes GM [12453263](https://www.gmpartsgiant.com/parts/gm-housing-12453263.html) from the [photographed casting](https://www.ebay.com/p/676107265) with a mark ending in 905. The [TREMEC catalog](https://www.canadawideparts.com/fr/downloads/2009%20Tremec%20Mini%20Catalogue.pdf#page=6) lists 1386-212-005 for the 1998–2002 F-body T56. The 1993–97 row lists 1386-212-001. The [model](../engines/ls1/casting/bell.py) uses open, separately machined lips and a shaped RH starter recess. The top bolt replaces one of the shoulders in the traditional [Chevrolet layout](https://www.teambuick.com/reference/images/SBCbell.png). Those inherited dimensions and the [reported 5.5 in depth](https://ls1tech.com/forums/manual-transmission/1275553-stock-ls1-t56-bellhousing-height.html) are provisional. A [separate report](https://ls1tech.com/forums/manual-transmission/1421493-ls1-input-shaft-length-after-bellhousing.html) gives 140 mm, 0.3 mm more than the CAD. Neither report documents a tolerance. The nominal 0.621 in [service pin size](https://www.michiganmotorsports.com/engine-block-and-rotating-assembly/bellhousing-dowel-pin-pair-for-ls1-sbc-bbc-ls-genuine-gm-12720455-11605268-qty2-engine-block-transmission-dowel/) does not specify two mating bore diameters or their fits.

Three photographs in the same listing locate the eight gearbox fasteners, two pilots and two low pan ears. The depth between flange planes is 139.7 mm in this model. The ear surface is estimated at 16 mm from the front. For the two side rows, 1.88 in above the dowel line gave 1.60 px component RMS, compared with 2.67 px using 1.68 in. Those are comparisons of photographic hypotheses. Each changes the pose solution. No input shaft, clutch cover, flywheel or concentricity check follows from these observations.

### Engine mounts

The [Camaro diagram](https://www.gmpartsgiant.com/parts-list/2002-chevrolet-camaro/engine/engine_transmission_mounting.html) lists two 22179268 mounts. A [GM part view](https://parts.gmparts.com/product/gm-genuine-parts-engine-mount-22179268) and [replacement isolator photos](https://www.ebay.com/itm/135231228045) support the black cover, stepped pressing and rubber profile. The [mount geometry](../engines/ls1/casting/mount.py) has separate backplate, shell, rubber and tube. Its [record](../engines/ls1/casting/mount.json) identifies the [reported 112 × 78 mm pattern](https://ls1tech.com/forums/conversions-swaps/1131961-holes-block-5-3-iron-ls1-same.html) and the [earlier 12550592 block photos](https://www.ebay.com/itm/800005067295) used to infer its location. The transfer to this casting remains unverified. Catalog lengths with unspecified endpoints were excluded.

The plate angle, sleeve diameter, hole clearances and axial position are estimated. The engine-side parts stop at the sleeve. Left and right K-member brackets, isolator preload, bolt heads, threads and installed motion require separate evidence. The distance between sleeve centers is a property of this unloaded study.

### Oil pan

The [pan model](../engines/ls1/casting/pan.py) represents the GM **12628771 replacement**, including the tray over the sump and a separate filter fitting. It does not identify the as-installed pan on a 2002 car. The [service listing](https://www.gmpartsgiant.com/parts/gm-pan-oil-12628771.html) supersedes 12558762 and 12598151. The [GM catalog](https://parts.gmparts.com/product/gm-genuine-parts-engine-oil-pan-12628771) gives 552.32 × 332.1 × 162.25 mm. The CAD casting spans about 545.7 × 320.0 × 142.7 mm in length, width and depth. GM does not specify which accessories or faces set every extent. The discrepancy is unresolved. No artificial allowance was added to reach the catalog box.

The [replacement profile](https://teamcpp.com/wp-content/uploads/2022/11/Sec-9-LS.pdf#page=5), [kit plan and underside views](https://www.ebay.com/itm/164898260697) and [comparison](https://s3-us-west-2.amazonaws.com/eventsquid/Eventsquid/squid3-user_uploads-filename-ca7b4122-a9e0-e31d-4a0a8bccb1b015de.pdf#page=83) give the provisional section. The approximate runs are 4.30, 5.04 and 11.71 in from shallow end to rear. The 21.03 in plan callout starts at the front attachment row. The two chains have different starting datums. The 5.62 in deep section and 5.63 in comparison differ by 0.254 mm. The shallow oval is a visual estimate formed into both sides of the wall.

There are fourteen upright attachment holes, including four at the covers. The apparent LH blank at the fourth web stays unpierced. Reconcile the [Camaro fastener list](https://www.gmpartsgiant.com/parts-list/2002-chevrolet-camaro/engine/engine_assembly_oil_pump_pan_related_parts.html) and the [gasket](https://www.gmpartsgiant.com/parts/gm-gasket-12612350.html) with a dated donor before using this row pattern. The [F-body filter chart](https://www.improvedracing.com/4th-gen-f-body-camaro-firebird-ls1-oil-pan-dimensions) distinguishes the earlier 13/16 in, 16 TPI filter from the newer M22 × 1.50. The M20 × 1.50 pan end is supported by [replacement fittings](https://allstarperformance.com/content/ALL92000.pdf#page=1). The study shows nominal smooth envelopes, with the hex and reach explicitly estimated. The [pan record](../engines/ls1/casting/sump.json) separates this service configuration from the earlier 12552357. No pickup, crankshaft windage tray, sender, drain plug, installed filter, flow or capacity is modeled.

The survey registers the [gasket](https://www.gmpartsgiant.com/parts/gm-gasket-12612350.html) and [kit](https://www.ebay.com/itm/164898260697) independently on the ten block attachments. It excludes the cover points, ports and apparent extra pad from both fits. Both views put the gallery openings farther forward than the preliminary model by about 23 and 16 mm. The new pair sits **119 mm left of center, 91 and 59 mm forward of the rear face**. These coordinates are estimates shared by the block and pan. The last crank bay leaves a local wall around both ports. Its depth and blend are modeling choices. The internal oil route is unknown.

The upper rail views suggest the two rear cover holes lie about 85 mm either side of center and 16 mm ahead of the flange. The underside diagram suggests a shorter axial offset. The model uses the upper rail estimate, keeps both long columns continuous and relieves the nearby baffle edge. It locates the front cover holes roughly 89 mm right and 73 mm left of center. The front row retains the 21.03 in dimension. The covers themselves are absent.

## Photo checks and remaining uncertainty

The optional [survey](../engines/ls1/survey.py) takes only the [hand-picked image coordinates](../engines/ls1/landmarks.py). It neither fetches images nor modifies geometry. Image positions use the uncropped frames listed in the landmark file. The early block registration uses a 1600-pixel long edge. The separate rail check uses a 375 × 500 px view of the same underside. Rescaling a thumbnail does not add detail. The results below use NumPy 2.4.4 and SciPy 1.18.1.

| View | Constraints used | Result |
| --- | --- | --- |
| RH deck of 12559378 | Projective fit of four circular 99 mm rims on 111.76 mm centers | RMS radial deviations of 1.53, 1.53, 1.35 and 1.82 mm. Omitting bore 6 from the fit gave 1.67 mm at that rim. |
| End faces in the same deck view | Relative to cylinder 2, independently of the centered block envelope | Both observed ends were farther aft than the CAD, by about 3.6 and 3.1 mm. The fixed 519 mm length alone does not locate the block. |
| Early block and RH pad | Fit camera poses with main pitch, rail height, rail half-spacing, cap plane and reported mount pattern constrained | 4.23 px RMS per image component. With the four pad centers in the last view excluded, their Euclidean misses ranged from 1.77 to 14.31 px. |
| T56 clutch housing | Three 1600 × 1066 views, with independent camera poses and the selected engine pattern | 1.60 px RMS per image component. Three centers excluded on a second pass missed by 2.27, 0.14 and 3.62 px. |

The omitted points test the reconstruction method within the same photo set. These are neither independent physical measurements nor error bounds on a donor. The right-bank mount solution assumes a 119 mm rail half-spacing and a cap reference 63 mm below crank. It puts the pad near 167.1 mm from center, 56.3 mm forward of the block midpoint and 41.0 mm above the crank, at about 44.9°. The construction uses 168.3, 55.8, 39.6 mm and 45° respectively. Keep those differences visible when checking a donor.

### Bellhousing contour check

The [contour test](../tests/ls1_cast_profile.py) compares registered photo points to the nearest remaining section edge after excluding small drill loops. It uses one section 5 mm inside the engine flange and another 6 mm in from the gearbox. The same registrations were used for both revisions.

| Sampled contour | Points | Earlier RMS, mm | Current RMS, mm | Current maximum, mm |
| --- | ---: | ---: | ---: | ---: |
| Engine outline | 42 | 3.76 | 1.69 | 7.62 |
| Gearbox rim | 21 | 3.25 | 2.76 | 12.14 |
| Gearbox opening | 36 | 3.17 | 2.40 | 13.22 |

The largest two rear discrepancies lie at the upper hydraulic cutout, around X = 126–132 mm and Z = 60–69 mm. The opening peak increased slightly from 13.18 to 13.22 mm. Confirm that corner and the axial depth of the relief on a donor. The traces helped shape the model, and the section planes differ from the photographed lips. This one-way comparison includes draft, occlusion and camera error. It cannot check a clearance or give a manufacturing tolerance.

### Oil pan photo checks

Each image uses its own projective fit. All ten block holes locate the rail plane. The second error column repeats the fit ten times, leaving out one hole each time and measuring the difference at that hole. The gallery and cover centers never set the camera. All values below are approximate distances in millimetres on the model plane.

| View | Rail RMS | Omitted hole RMS | Forward and rear ports | RH and LH rear cover |
| --- | ---: | ---: | ---: | ---: |
| Gasket 12612350 | 0.89 | 1.77 | 1.3, 1.4 | 1.9, 2.3 |
| Replacement kit interior | 1.62 | 2.82 | 1.5, 0.6 | 2.2, 0.5 |
| Service pan catalog view | 2.37 | 4.82 | 4.0, 4.6 | 6.1, 21.1 |
| Earlier 12550592 underside | 0.67 | 0.97 | 3.1, 2.2 | Outside the block |

The gasket and replacement kit helped locate the model features. The service pan and earlier block give separate comparisons. The second rear hole in the small catalog image is ambiguous. At 400 × 300 pixels the suspected mark blends into a dark edge. Its 21.1 mm residual is reported for traceability. The hole center remains unresolved in that image, which did not control the design. The blank pad is within 1.3 mm of the estimated position in the gasket and earlier block views. Neither observation verifies drilling, gasket compression or interchangeability.

## Reproduce a checked local revision

Run in the project root. Use Python with the pinned [Open CASCADE binding](../hardware/requirements.txt) for the geometry and a Python environment with NumPy and SciPy for the optional photogrammetry. Use the repository's Three.js and esbuild versions. The browser test needs Playwright with Chromium. Run each command separately. The first argument is a new revision directory, never the previous output. The optional `inspection.mjs` command renders one 1560 × 1080 PNG on the CPU. Omit it to build the viewer without an inspection sheet. The source checkout uses Node 25 with the locked dependencies installed by `npm ci --ignore-scripts`.

```text
node tools/check.mjs engines/ls1/casting/block.json engines/ls1/casting/housing.json engines/ls1/casting/mount.json engines/ls1/casting/sump.json
python -B tests/ls1.py
python -B tests/ls1_cast.py
python -B engines/ls1/assembly.py build/ls1-cast block
python -B engines/ls1/assembly.py build/ls1-cast housing
python -B engines/ls1/assembly.py build/ls1-cast mount
python -B engines/ls1/assembly.py build/ls1-cast sump
python -B engines/ls1/assembly.py build/ls1-cast step
python -B engines/ls1/assembly.py build/ls1-cast contacts
python -B engines/ls1/assembly.py build/ls1-cast seats
python -B engines/ls1/assembly.py build/ls1-cast floor
python -B engines/ls1/assembly.py build/ls1-cast sections
python -B engines/ls1/assembly.py build/ls1-cast mesh
python -B tests/ls1_cast_glb.py build/ls1-cast
python -B tests/ls1_cast_seams.py build/ls1-cast
node tests/ls1_cast_camera.mjs build/ls1-cast
python -B engines/ls1/survey.py build/ls1-cast/survey.json
python -B tests/ls1_cast_profile.py build/ls1-cast
node engines/ls1/sheets.mjs build/ls1-cast
node engines/ls1/inspection.mjs build/ls1-cast
node engines/ls1/viewer.mjs build/ls1-cast
python -B tests/ls1_cast_view.py build/ls1-cast/LS1.html
```

When editing a single part, `python -B engines/ls1/assembly.py build/ls1-next sump --source build/ls1-cast` creates a sibling revision, validates and copies the unaffected groups, then builds the changed sump. Alternatively use the `carry` stage with `--source` to list all changed groups. Rebuild any skipped group separately, then run the assembly checks again. The copy guard compares the recipe and input hashes with those saved at export. A changed shared datum requires new part groups. An interrupted folder is evidence only. Never resume from a partial `verified.json`.

The native solids can be edited by changing the source sketches and rebuilding. BREP and STEP preserve the resulting boundaries. STEP does not preserve a procedural feature history. The GLB converts to 32-bit positions and normals in metres. The tessellation uses 0.075 mm linear and 0.135 radian angular deflection parameters. The export keeps every triangle and separates normal fields at hard edges. The GLB carries the scope, limitations and low confidence rating in `asset.extras.assessment`. No mesh decimation, quantization pass, display motion or host placement enters the CAD.

## What passed in the CAD study

The current drawing set uses the block, mounts, 12628771 service pan and F-body manual housing. Its assembled envelope in the engine frame is about **685.4 mm long × 479.0 mm wide × 456.7 mm high**. That is the extent of the modeled parts only. The timing cover, heads, exhaust, bolt heads, accessories, transmission, wiring, plumbing, isolator travel and car would change the required space.

- All 13 individual BREP and STEP definitions reopened. The assembled STEP retained 26 instances, the shared definitions and all 26 intended placement matrices. Tests measured 253 cylindrical features and 36 planar references, counting repeats. The largest relative solid volume change on STEP readback was about 0.0083 parts per million. The numerical limits are 0.0001 mm for envelope coordinates and one part per million for volume. These apply to file transfer only.
- The first two smooth bell wall exports exceeded the volume limit. The discrepancy came from the large curved faces in the STEP representation. Segmenting the identical periodic spline at 30° intervals kept each trimmed section local. The final housing retains 349 faces, 20 cylindrical checks and both flange planes.
- Of 325 part pairs, 52 required direct CAD intersection tests for each of the native and imported assemblies. Maximum reported positive common volume was zero. The acceptance threshold was 0.0001 mm³. This rules out detected solid overlap within this study. It says nothing about the unmodeled bolts or surrounding parts.
- Each of 78 model joints was tested on the imported STEP with a central line and a ring of 16 parallel lines. All 1,326 paths were clear over the tested intervals. Each separate 16-point seating ring touched both parts at 14 or more samples. Four main-bearing and ten cross-bolt rings were incomplete at reliefs or edges. No preload, bearing crush, thread engagement or bolt seating follows from these samples.
- The first image check exposed an opening in the shallow pan. Both sides now include the ellipsoidal relief. Each solid, native and STEP, passed 10,332 vertical probes across the central floor and 7,128 near the transition. The smallest sampled vertical material span was 5 mm. The model gives no minimum normal wall specification. No oil retention test was made.
- Four cover bores were checked with 24 rays in each opening and 24 through the surrounding material. Two transfer ports on each mating face were sampled at a 10.5 mm radius, at 32 angles per port. The first reconstruction had a thin edge on the pan and a block return that stopped short of the bore depth. The revised wall samples stay in material from 3 to 13 mm below the rail on the pan and 1 to 30 mm above it on the block. These checks ran against the original solids and the STEP. The unit test includes deliberate narrow and short walls to check that the probes detect both failure modes.
- Ten planar cuts from the assembled STEP were compared with their SVG outlines. The largest summed absolute section-area difference relative to the corresponding CAD area was about 0.081% at the right deck. Use the solid or coordinate table for dimensions. The drawings include labels and display margins.
- The 510,502 assembled triangles retain all faces of the specified tessellation. Readback checked 57 data streams, orientations, indices, normals, materials and unit conversion. Each of the 13 source meshes has exactly one opposite directed edge per facet edge when compared at identical float32 coordinates within that design, including across material boundaries. No welding or smoothing was applied to those positions. No triangle collapsed or had reversed normals. Maximum per-part bounds difference from the native solids was about 0.0291 mm. Relative volume differences were under 0.075%. These are mesh conversion checks.
- Loading the GLB in Three.js without a renderer checked 69 camera frames, 26 individual part picks and 68 projected datum positions. Offline Chromium with WebGL disabled passed controls, presets, section bounds and download checks from 320 to 1360 px wide. The downloaded STEP and GLB matched the source bytes. A separate CPU rasterization of the checked GLB supplied the inspection sheet. The live WebGL display still needs a graphics-capable review.
