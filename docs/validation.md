# Checking a contribution

## What “checked” means

Each result belongs to a particular part, pose, source set and version. Record all four. A model can pass an export check while a joint is still unresolved.

| Decision | Minimum evidence | What can still be unknown |
| --- | --- | --- |
| Accept a research note | Identifiable scope, relevant observation and limitations. Include a usable source or the missing source you need. | All dimensions |
| Accept a visual study | Correct application, a drawing or photo, scale basis and an explicit purpose | Hidden geometry, mating surfaces and tolerance |
| Accept a part as dimensioned | Native editable source, supported critical dimensions, datums, limits where known, visual reference and a round-trip test | Unmeasured details outside the claimed scope |
| Use a part in a clearance study | Applicable host and donor revisions, assembled transforms, stock controls and an uncertainty assessment | Intersections that cannot be resolved from current evidence stay open |
| Record a physical result | Actual parts and application, setup, test method, operating range, observations, repeatability and deviations from stock | Other vehicles, tolerance extremes and untested conditions |

The reviewer may accept a useful note and decline a higher claim in the same submission. Approving the record does not approve a physical modification.

## Without development tools

1. Select the year and variant in Garage. Confirm the title of the current vehicle. The swap module has its own vehicle selector.
2. Use **Contribute → Review a wheel nut example**. Notice how the manufacturer measurement, interpreted feature and unknown installed position are different claims.
3. Enter your observation. If you have a number, add one dimension with its original unit, endpoints and method. If you don't have a number, report the question.
4. Choose **Review & save**. Review the warnings, credit choice and links, then save the file. Reopen it with **Open evidence file**. Saving does not send it.
5. If a part must fit, ask someone to check the constraints in the editable drawing. An attractive render or a successful file check cannot do that.

## Source checks

Run `node tests/accuracy.mjs` to check [model ratings](accuracy.md), including a single displaced wheel, a missing tire, conflicting references and an unknown model. Supply the full stock ZIP's extracted geometry folder as the optional argument to check the actual assembly. In Garage, verify that the rating follows isolation, shared years and the emergency selection, clears on load failure and appears in the saved view and GLB.

For the [model library](library.md), run `node tests/model-library.mjs` and `python tools/model_catalog.py --check`. Verify that one package serves both stock trims and that shell references, component studies and personal records receive no extra package. With Playwright and Chromium available, run `python tests/library_browser.py REVision-Stock.html` on a stock browser build. This check loads the controls offline with model binaries omitted and WebGL disabled.

For the lightweight browser build, run `python tests/library_browser.py REVision-Core.html --core`. Check for a catalog with no embedded vehicle packages, no requests during browsing, a direct ZIP link and access to dimensions without installation. The packaged Windows check also inspects the embedded assets before first launch.

For [model downloads](model-downloads.md), run `python tests/download_packages.py` and `node tests/model-downloads.mjs`. Pass the matching native HTML and stock ZIP as two additional arguments to the Node check for byte comparison. In a browser, check the selected trim, shared reference label, offline saving, file size, clear handling of unavailable models and a switch to an unrelated car. Confirm the STEP and GLB actions keep their original scope.

For [Windows installations](desktop.md), run `python tests/desktop.py Riviera-1997-Full.zip` against the reviewed package. Verify one live download, a second startup with no download, both trims, a damaged file, a failed replacement and a successful offline repair. Exercise the packaged window in a temporary profile with `tests/desktop_window.py`. Check a separate graphics-capable system before making rendering claims.

For restored or newly packaged surfaces, use the [original-resolution checks](native-geometry.md). Compare decoded millimetres and local polygons to pre-reduction data and check the visible assembly separately. Verify newer cabin, powertrain and running gear replacements before and after integration.

Run the commands from the repository root. Use a supported recent Node runtime. The tested toolchain uses Node 25.3.0, Python 3.12 and the CAD package pinned in hardware/requirements.txt. The browser app itself needs none of these.

~~~text
npm ci --ignore-scripts
npm run lint
npm test
node tools/check.mjs examples/riviera-wheel-nut.json
~~~

A record with format errors fails the command. An unresolved check is kept as an explicit review item. The reviewer must check source validity, relevance, physical plausibility, rights and unknowns. Links are never downloaded automatically.

### Software licensing

Check [NOTICE](../NOTICE) and [LICENSE](../LICENSE) in source and software packages. Open **About → Software credits** offline and check the REVision scope, GPL and Three.js notice. Keep the WebView2 notices in the Windows ZIP.

For public builds, provide the complete corresponding software source for that exact build alongside the download, including build scripts and instructions. Verify a rebuild from those inputs. A link to the moving main branch alone is insufficient. Check rights for model content and other assets separately before distributing any bundle.

### CAD round trip

Use a separate Python environment for the CAD build. Run these commands with that environment active.

~~~text
python -m pip install -r hardware/requirements.txt
python hardware/build.py build/hardware
python tests/hardware.py build/hardware
python tools/package.py build/hardware build
~~~

The build checks each Open CASCADE solid, analytic surfaces, datum-relative extents, relevant flats, bores, radii or seat angles and the re-imported volume. The second command after generation checks every catalog recipe against its STEP data and the signed volume of the triangles shown in the viewer. Ten intentionally wrong dimensions must be rejected.

The 0.0001 mm numerical threshold catches differences between the recipe and CAD output. The 0.6% volume threshold catches gross tessellation or winding errors. Neither is a manufacturing tolerance, a deviation bound for every surface, a thread specification or a field validation result. Read [the hardware guide](../hardware/README.md) for the omitted geometry.

### Build Core

~~~text
python tools/build_app.py build build/REVision-Core.html
python tools/release.py build/hardware build
python tests/packages.py build
~~~

The build is offline once dependencies are present. It includes the documented vehicle records, hardware and contributor tools. No private geometry, photo data or catalog extracts are needed. The project uses a locked package manifest. Keep dependency changes separate from dimensional changes.

For changes to the interface, `python tests/appearance.py build/REVision-Core.html` exercises the local file in Chromium with networking disabled. It checks theme changes and storage restrictions, the camera and ruler, unit switching, SVG and PNG downloads, and navigation at desktop and phone sizes. The optional Playwright setup is listed in the test file.

### Check the detailed models and private designs

For the optional [local Grand Prix study](model-downloads.md#optional-grand-prix-study), run `node tests/grand-prix.mjs` and `python tests/grand_prix_inputs.py`. Pass the extracted geometry directory to the Python command to include actual table validation. Without it the private-data test is skipped. Check that a normal Core build contains no exterior input or local assignment. With the pack, exercise both blade lengths, wheel finishes, isolated part extents, photo comparison, GLB and the native ZIP. Confirm the coupe, other trims and other years cannot select the study. A failed load must keep the error visible. Authoring and photo files stay outside the Community source.

Use the [Community build guide](community-build.md) for the two separate model inputs. With the Core files already built, run the following in the extracted source folder.

~~~text
node tests/panels.mjs models
python tools/build_app.py build build/REVision-Community.html --community-models models
python tools/release.py build/hardware build --community
python tests/packages.py build --community
python tests/garage.py build/REVision-Community.html
python tests/plates.py
~~~

The Garage check uses the same offline Playwright setup as the Core appearance check. For a full local study, run `python tests/garage.py path/to/REVision.html --private` and check the original model directory with `node tests/panels.mjs path/to/geometry`. The latter also tests Cut and GT Wide when their separate files exist. Run the Python plate tests in the hardware CAD environment. The JavaScript tests use synthetic dimensions and do not require any private assets.

## Check the 3800 comparison

The source tests check generation and trim boundaries and selection rules for both individual builds and pairs without a private model. Use `python tests/series_pack.py` to check the optional package boundary. Run `python tests/combination-view.py path/to/edition.html --catalog-only` on both Core and Community. Each should show the family guide and omit private parts and donor study controls.

With a matching private study, replace the example paths below. The paired geometry folder contains the existing stock body, Series II, chassis and modification inputs. The study folder contains only its own `study.json` and `study.gz`. See [the 3800 guide](3800-combinations.md) for the application limits.

~~~text
node tests/engines.mjs path/to/geometry
node tests/combinations.mjs path/to/geometry path/to/study
python tools/build_app.py path/to/assets path/to/preview.html --bench path/to/bench.html --engine-study path/to/study
python tests/combination-view.py path/to/preview.html --shots path/to/review --exports path/to/local-examples
python tests/engine-view.py path/to/preview.html
python tests/garage.py path/to/preview.html --private
~~~

Verify the unmodified L36 and L67 first. Review the selected donor and each control, fuel and drive change. Check the two camera frames, part highlights, mobile captions, local save and reload, hidden parts, raised and rotated components, and export coordinates with the assembly separated. Import a sample GLB independently and compare its units, part count, triangle count, bounds and mounting axes against the corresponding evidence. Keep review files local.

For an optional rail review, reject an unmatched revision, part set, pose or invalid site. Check the original L67 and L36 before comparing raised inlets. Review the direct and raised rails at the same angle. Crossing indicators must track the assembled meshes, disappear on separation and stay out of picking, measurement and exported geometry. An older comparison without review data should omit the control.

## Verify placements

Run `node tests/cabin-slots.mjs`, `node tests/finishes.mjs` and `node tests/riviera-modules.mjs` for the synthetic cabin, color and door checks. With the native Riviera package, pass its extracted geometry directory to `node tests/riviera-modules.mjs`. An optional second directory supplies the separate Cut pair. The test streams only the relevant rows into the viewer decoder, checks every partitioned triangle, 101 left/right poses, assembled GLB identity, isolation, column retention and disposal. These checks cannot measure actual hinge travel.

Run `node tests/riviera-trim.mjs` for the texture, storage and availability checks. Pass the extracted geometry directory to test the original console, selector, inserts, dashboard trim, both bezels, media suppression, door motion, unmodified attributes and assembled export. Check the Silver Arrow details against the donor mesh, then switch back to the regular trim and verify stock materials. The sample distances describe the model only.

Run `python tests/garage_controls.py REVision-Stock.html` on a freshly built stock viewer to check both door sliders, paint and leather feedback, rejected and accepted STL and texture files, placement, stock restoration, year changes, Silver Arrow, front plates, the 1995 console CD and three viewport widths offline. It strips binary resources and disables WebGL. On a graphics-capable system also check both sides from above, mirror and glass motion, steering switches, the seat and door grain, quarter emblems, plaque, embroidery and saved views. See [the cabin notes](riviera-cabin.md#opening-the-doors).

Use the [layout guide](parts-layout.md) with a known local test mesh. Confirm dimensions, rotation order, retained origin and scale. Reopen the saved layout after a reload. A different file must fail the fingerprint check. Compare exported assembly coordinates with display separation set to 0 and 100 percent. The files should be identical. Test a source change and confirm a stale CAD revision is rejected.

## Checks before merging

- Verify part number, side, option, market and revision against the original source. Check native units before conversion. Keep conflicting readings separate. Do not give two units from the same manual independent votes.
- Inspect the source sketch and coordinate frame. Reopen the export in another tool. Check scales, handedness, datums, bolt-axis orientation, hole pattern and mating seats. Check at least one reference that did not control the model.
- Restore the original assembly, including wheel and suspension state. Confirm the same stock geometry is still visible in each affected host. Separate display-only transforms from assembly coordinates. Test hide, isolate, explode and reassemble. A failed stock check blocks an affirmative fit statement about the affected region.
- Identify differences in the measured region. State the signed gap or penetration convention, the material, permitted motion and the missing uncertainty data. If two plausible models straddle zero, report the outcome as unresolved.
- Open the app locally and exercise the relevant controls on wide and narrow screens. Check file downloads and re-imports. Check the failure state for unsupported vehicles, unknown dimensions and missing sources.
- Inspect new files, manifests, filenames and screenshots. Exclude personal scans, images, coordinates, private source paths, secrets and material with unclear rights. Review external code in isolation. Do not run unreviewed generators from a submission.
- Record the contributor’s requested attribution, decision, reviewed revision, limitations and remaining work. Keep maintainer approval separate from automated validation.

See the [modeling guide](modeling.md), [evidence format](evidence.md) and [governance](../GOVERNANCE.md).
