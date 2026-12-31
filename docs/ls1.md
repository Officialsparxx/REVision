# LS1 engine study

For the editable 3D block, T56 clutch housing, mount pair and F-body sump, see the [LS1 casting study](ls1-assembly.md). It has its own offline viewer and CAD files. The crank-motion study below remains available separately.

The first reference is the **US 2002 Chevrolet Camaro Z28 coupe**, fourth generation, rear drive, VIN code G, LS1 with the MM6 T56. The [editable source](../engines/ls1/study.py) builds a local engineering diagram and analytic STEP references. The [evidence](../engines/ls1/core.json) opens in REVision’s contribution editor. Nothing is installed in a car.

## What to inspect

Open `LS1.html` on its own. All six downloads are embedded. The engine page starts at cylinder 1 firing top dead center. Choose the cylinders in firing order, move the angle slider through two crank turns or drag the schematic horizontally. **Pair view** looks aft at just the chosen pair, so the shared throw is visible. Reset restores the reference view. Frame, selection and angle do not change the CAD downloads.

- `LS1-displacement-reference.step` contains eight positive volumes of nominal displacement. The top cap lies in the deck, the other cap one stroke below it. These volumes describe empty space. They are unsuitable for interference checks, liner depth, piston crown location or casting walls.
- `LS1-axes-TDC-reference.step` shares that frame. Its 25 straight edges and 16 circles show crank and cylinder axes, throws, rod centers and pin sections. Import as curves. A solids-only reader may hide this layer.
- `LS1-reference.json` preserves original evidence, converted parameters, deck centers, normals, stations and firing angles. `hostTransform` is null. `CAD-checks.json` records numerical results. The SVG uses the same parameters in an orthographic projection. It is a schematic, with colors and line weights for identification.

## Basis and unresolved dimensions

The [Camaro kit](https://manuals.plus/m/57e4c84ec6d2b1ab8b087c99ba51dcf482488247814e2da1af1a5b51e3259004.pdf#page=53) gives V8 limits on printed pp. 45–47 and a three-quarter assembly drawing on p. 51. Reference pictures identify the accessory end. They supply no hidden dimensions. The [Chevrolet Performance catalog](https://www.chevrolet.com/content/dam/chevrolet/na/us/english/index/performance/order-catalog/Chevrolet_Performance_Catalog.pdf#page=8) supplies the nominal Gen III architecture and the length of the press-fit service rod, 12568734, on printed p. 68. No service number identifies the original casting in a particular car.

| Feature | Input and method | Cross-check or limitation |
| --- | --- | --- |
| Bore and stroke | 99.00 × 92.00 mm. Volume in cc equals eight times π × bore² × stroke / 4000. | 5,665.498 cc before rounding. The kit lists 5,665 cc and a bore range of 99.000–99.018 mm. |
| Same-bank centers | 4.400 in × 25.4 = 111.76 mm | [Rottler EM69ATC](https://www.epartrade.com/uploads/contents/377767a1-6414-11e8-be4b-560001755c9c/2019/01/EM69ATC-Manual-011019.pdf#page=100), section 5-28, gives four matching stations from each bank’s own front dowel. No dowel height follows. |
| Crank to deck | 9.240 in × 25.4 = 234.696 mm | Within the 2002 limits, 234.57–234.82 mm. |
| Rod pin to pin | 6.098 in × 25.4 = 154.8892 mm | Rounds to the 154.9 mm in [GM's earlier Camaro tables](https://news.chevrolet.com/content/dam/company/no_search/heritage-archive-docs/vehicle-information-kits/chevrolet/1999-Chevrolet-Camaro.pdf#page=50), sheet 4A. Sheet 3A also matches the pitch and deck to 0.1 mm. |
| Journal and pin | 53.318–53.338 mm and 23.997–24.000 mm | Midpoint circles only. Widths, end float, bearing shells and offset remain outside this model. |

Place the origin at the crank axis in cylinder 1’s transverse plane, with X left, Y aft and Z up. Left cylinders 1, 3, 5 and 7 advance aft by one pitch each. Right cylinders 2, 4, 6 and 8 start **about 24.1 mm aft**, provisionally. [MOTOR, p. 24](https://www.motor.com/magazinepdfs/102010_07.pdf#page=1) and [Truckin’](https://www.motortrend.com/how-to/0603tr-chevy-gen-3-small-block-tech) give 0.9488 in. [Holley](https://www.holley.com/blog/post/gen_iii_gen_iv_ls_engine_specs_dimensions_and_engine_history/) identifies the left bank as forward but prints 0.0949 in. Verify with registered deck or bore centers on the actual block. All axial positions on the right bank depend on that decision.

At any crank angle subtract the cylinder’s nominal firing angle to get θ. For an ideal centered pin, the axial distance from the crank axis along the bore is `r cos θ + √(L² − r² sin² θ)`, with throw radius r = 46 mm and rod length L. A full cycle starts at number 1 and advances 1–8–7–2–6–5–4–3 at 90° intervals. Adjacent odd/even cylinders share a throw. This describes geometric phasing only. It does not specify ignition advance, valve events or real piston-to-head clearance.

## Independent parts

The three annular solids use one editable recipe. Each starts at its own face center with thickness along +Y. Neither the hole nor the outer diameter determines shaft fit or installed position.

| Part | OD × ID × thickness in mm | Scope |
| --- | --- | --- |
| [GM 12585673](https://parts.gmparts.com/product/gm-genuine-parts-engine-front-cover-seal-12585673) | 71.7 × 54.1 × 8.46 | [Front seal service envelope](../engines/ls1/front-seal.json) with supersessions. Lip and housing absent. |
| [GM 89060436](https://parts.gmparts.com/product/gm-genuine-parts-crankshaft-rear-main-seal-89060436) | 115 × 98 × 11 | [Rear main seal service envelope](../engines/ls1/rear-seal.json). Reverse lip and seating depth unresolved. |
| [1999 Valeo F-202](https://news.chevrolet.com/content/dam/company/no_search/heritage-archive-docs/vehicle-information-kits/chevrolet/1999-Chevrolet-Camaro.pdf#page=60) | 280 × 180 × 3.3 | One [MM6 clutch facing](../engines/ls1/clutch-facing.json) on the **1999** Z28 only. One continuous annulus gives 361.3 cm² to the precision of sheet 8A. This checks scale without establishing effective contact or compressed stack. |

## Factory cars and swaps

The [application index](../engines/ls1/applications.json) links each row to annual GM engine tables plus trim evidence. It covers US retail configurations, with no global or special-service coverage implied. The 43 year, trim and body choices are research records. They do not assign an engine asset or enable a vehicle in Garage.

| Model years | US application | Boundary |
| --- | --- | --- |
| 1997–2004 | Corvette C5 coupe, convertible from 1998, fixed hardtop only in 1999–2000 | The fixed hardtop has the six-speed only. Keep the rear transmission layout separate. Exclude LS6 Z06. |
| 1998–2002 | Camaro Z28 coupe and convertible | Includes SS at engine-family level. Verify package-specific intake, exhaust and accessories. |
| 1998–2002 | Firebird Formula coupe and Trans Am coupe or convertible | Exclude base V6 and verify Ram Air separately. |
| 2004 | Pontiac GTO coupe | Keep M30 and M12 distinct. Exclude the 2005 LS2. |

Start with the [F-body interface record](../engines/ls1/interfaces.json). The catalog note for [service engine 89017352](https://www.gmpartsgiant.com/parts-list/2001-pontiac-firebird/engine/engine_assembly_cylinder_block_related_parts.html) specifically calls for oil pan, pickup and balancer changes in 2001–02 F-cars. The [GM replacement pan](https://parts.gmparts.com/product/gm-genuine-parts-engine-oil-pan-12628771) has documented overall dimensions but no registered sump profile. The [six-bolt crank pattern](https://www.chevrolet.com/content/dam/chevrolet/na/us/english/index/performance/order-catalog/Chevrolet_Performance_Catalog.pdf#page=39) does not establish clocking or projection. For this crank-motion diagram, the flange, pilots, mount holes and sump surfaces stay open. The [separate 3D study](ls1-assembly.md) estimates the F-body mounting and sump geometry.

The next useful measurements share one setup. Record the crank axis and rear bellhousing plane on a known block, identify cylinder 1 and register both dowels. Measure each mount pad normal and bolt center, the pan rail, sump sections and accessory drive planes from that frame. Keep the original units, gauge, repeats, casting identification and pose with the readings. Check the unmodified car and transmission before testing any donor against a cradle, steering or hood. No fit, buying or fabrication decision follows from this study.

## Reproduce and check

Run from the repository root with the project's [CAD dependency](../hardware/requirements.txt). Use a new output folder. For the UI test use Python with Playwright and Chromium.

```text
node tools/check.mjs engines/ls1/core.json engines/ls1/interfaces.json engines/ls1/front-seal.json engines/ls1/rear-seal.json engines/ls1/clutch-facing.json
python -B tests/ls1.py
python -B engines/ls1/study.py build/ls1-review
python -B tests/ls1_view.py build/ls1-review/LS1.html
```

The model checks compare native and reopened analytic geometry, including both ends of each axis, circle locations and radii, solid volumes, STEP units and the application matrix. A deliberately mirrored station must fail. The 0.0001 mm numerical threshold checks interchange only. Both directions use Open CASCADE. There is no independent CAD-kernel or physical validation. The browser test checks 721 crank positions, stock selections, reset, download bytes and narrow layouts without WebGL. The viewer runs offline. No models, photos or manuals are fetched by the build.

## Local results for `ls1-datums-01`

All six model tests passed. The readback preserved eight displacement solids, 41 reference curves and three individual annuli. The largest tested linear difference was below 0.000001 mm. The initial browser check could not download a neighboring STEP file. The revised HTML carries the exact five STEP files and reference JSON in base64. Tested in a directory by itself, all six downloads matched the original bytes. Offline control checks passed at 1360, 375 and 320 pixels with graphics acceleration disabled. No existing vehicle, download package or release was rebuilt.
