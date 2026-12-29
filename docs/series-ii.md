# 3800 Series II integration notes

Use the 1997 Buick Riviera as the first reference car. Keep the naturally aspirated L36 (VIN K) and supercharged L67 (VIN 1) as distinct combinations. A vehicle listing, similar year or shared engine name does not establish installation fit.

For the L67 Gen V conversion, a Series III donor or an intake and pulley comparison, see [Comparing 3800 engines and parts](3800-combinations.md). These standalone studies leave the installed host selection unchanged.

## Assembly contract

- Use one detailed engine asset named `series`. Reuse its common parts and select the exact engine variant, pulley and optional parts. Keep transaxle variants, host connections, mounts and clearance results separate. A standalone engine is useful even when its host installation has not been established.
- A matching detailed stock body has a pack identifier and omits the older engine. Include the corresponding engine pack when assembling the matching car. A legacy detailed body already contains its original engine. Do not draw two engines or drop the original from a legacy build.
- The installed datum uses millimetres, positive X toward the vehicle's left, positive Y aft and positive Z up. The origin is the pavement midpoint between the axles. The viewer uses metres in (x, z, −y) order. Convert exactly once. Host placement, display motion, subdivision and exploded offsets must not change the master.
- Keep existing hood and trunk controls, named parts, photo comparison and variants working. Use the same selection logic for Garage, Body study, engine isolation, route inspection and export. Export assembled coordinates by default, even with panels open.
- If detailed geometry is absent, show the available evidence and dimensions. Allow an estimated guide only after the user explicitly chooses it. Keep its placeholder label in the library, view, capture and export.
- Make upgrades reversible and keep local parts private by default. Never promote a user edit, fit claim, asset, license or build to the public project without maintainer review.

## Evidence

Component identity, nominal dimensions, installed position, connections and geometric path are separate claims. Store the source of each documented claim and label estimates. An illustrated connection does not validate the position of a fitting, a harness length, a pin assignment or a vehicle clearance. Mark the end of a modeled run when it reaches the boundary of the assembly.

Engine and body packages are generated inputs. Do not include private paths, photographs, original scans, third-party drawings, binaries or personal data in a contribution. Keep the source-only build usable without local assets. Test a matched set in a separate output directory before replacing a shared build.

## Stock package integration

A paired US 1997 Riviera body declares `packId = riviera-1997-series-ii-r1` and `requires = ["series"]`. Package only the named files. The stock builder checks the engine metadata against SHA-256 of the exact stock table, stock blob and Series II blob before embedding. [REVision for Windows](desktop.md) verifies the complete ZIP and installs it once for both trims. The offline stock viewer embeds the same model. A self-contained legacy body continues to use its own engine. Core omits the model files. Community keeps its independent revision list.

The matched preview includes a **separate Engine workspace**. The Garage trim controls the installed stock engine. Opening Engine from a car starts that reference study. Changing the engine in the study leaves the Garage trim intact.

- **Car and Body study** share the same filtered components. Exact US 1997 L67 and L36 records add their respective engine. The [driveline revision](riviera-driveline.md) selects the standard MN3 or HD MN7 transmission and the applicable half-shafts. The first paired revision has an HD gearbox only. Other shared years use the exterior and interior reference without this installation.
- **Engine** includes the selected long block, breathing system, drive and engine-side runs. **Riviera bay** adds the supported vehicle hardware and connections. Body, rack and chassis remain in Garage. Consider the host-specific estimate before transplanting a common component.
- **Inspect** filters by system, search, part or a picked surface. The connected view follows explicit owners, junctions and selected mechanical relationships. The orange line is visible through surrounding surfaces so a covered branch can be followed. A and B name the two modeled ends. Neither denotes flow direction. Boundary markers indicate continuations beyond this study.
- **Export** writes assembled positions and normals. The visible GLB includes the selected components with their identifiers and evidence links. The accompanying reference JSON supplies the selected run curves, endpoints and claim notes. Graph owners can be outside the exported subset. Display offsets, highlighting and handle markers never enter these surfaces.

The two smaller supercharger drive options compare nominal outside diameters and revised belt paths. These are illustrative modular faces. Bolt patterns, operating speeds, belt selection, engine calibration and supplier interchange remain open.

## Private route edits

Select a modeled run and choose **Try another route**. Select a sample and enter offsets in millimetres. The cyan outer surface previews the draft. Source coordinates, ends and branches stay fixed. Each edit is held in the current tab by engine and run. Save the JSON before closing the tab. Use **Open route** on that same engine and part to resume it. An optional assistant prompt describes the permitted fields.

A `revision-series-route/1` file records the exact base curve, its two end identifiers, the reference diameter, engine, model and coordinate frame. The editable fields are `odMM` and `changes`. Each change names a free zero-based sample index and a three-component `deltaMM`. Cubic interpolation of offsets uses the original cumulative arc length. The code locks the terminal sample pairs and samples near branch points. Revisions using different curves are rejected. The file and handle limits protect the editor. They do not prescribe a fabrication range.

**Export route GLB** saves just the local open outer surface. The stock car and reference exports exclude the edit. A saved open envelope has no connectors, wall thickness, proof of bend radius, heat rating or interference assessment.

## Checks

Run the normal JavaScript tests and `python tests/series_pack.py` in a source-only checkout. The following optional checks take an existing matched private input or preview and do not publish anything.

- `node tests/engines.mjs <geometry-directory>` checks layers, each drive selection, owner relationships, assembly coordinates and exports.
- `node tests/routes.mjs <geometry-directory>` tests one edit per route against its fixed points, diameter and sampled centerline.
- `node tests/panels.mjs <geometry-directory>` checks all panel positions with the two stock engines, shared body and any local styling options.
- `node tests/riviera-cabin.mjs <geometry-directory>` checks named interior groups, finishes and exported coordinates.
- `python tests/garage.py <preview.html> --private` and `python tests/engine-view.py <preview.html>` exercise a self-contained preview offline. The latter accepts `--shots <output-directory>`.
