# Shared REVision decisions

Read this before changing a shared model, the viewer, a build or the contribution workflow. Update the relevant entry when a decision changes. Identify the affected applications, the evidence or test and any unresolved question. Keep personal paths, account details, chat transcripts and unpublished design files outside these notes.

## Model selection and controls

- The owner sets the original-resolution Riviera as the quality standard across makes, years, cabins, engines and parts. Preserve the best supported authored surfaces and newer replacement assemblies. Reduce download size through reversible storage and selective installation. Any reduced representation must be separate, clearly labeled and explicitly chosen. Compare decoded coordinates and topology with the actual source, check the newer components independently and record any conversion for display or export. A lossless archive of an already simplified mesh does not recover its missing geometry.
- Start with the highest-quality supported stock assembly. Use one master across Car, Body study, isolated parts, photo projection and exports. Keep comparison diagrams explicitly schematic. A missing asset or failed load must never trigger a rough substitute.
- If no detailed exterior exists, default to the supported component study, dimensions or catalog entry. A rough body requires an explicit emergency choice. Clear that choice on vehicle, year, trim or body changes. Identify the placeholder in the picker, viewer, PNG and GLB.
- The 1997 Riviera Supercharged is the detailed master. Matching 1995–99 applications may use the reference exterior under the profile rules. Exclude its powertrain on shared applications. Standard 1997 Grand Prix GTP builds retain their provisional front cradle where available. A separate local input supports the US sedan study. See [modeling](modeling.md) and [validation](validation.md).
- Keep independent hood and trunk controls where the assembly has motion data. Use the authored pivots and linkage poses. Reassemble must restore the original coordinates. Check the closed, partially open, fully open and separated states. Block mesh measurements while moving parts are displaced. Keep assembled exports independent of the displayed pose.

## Sharing and personal work

- The project aims to make high-quality tools and models open source. Publication, licensing and review remain with the maintainer under [governance](../GOVERNANCE.md). A local preview or a passing test does not grant distribution rights.
- Separate the stock models from optional kits, working research and personal designs. Keep Cut and GT Wide in the local study pending the owner's choice. Local creation, import, editing and saving must work without an account or upload. Never include a user's parts, photos or layout in a build by scanning a folder.
- Support links are optional. Empty settings hide the menu. Preserve offline use and check the built destinations before sharing. Keep credentials and personal payment information out of the project.
- For all editions, use either `support.paypalMe` or `support.paypalQrUrl` in `app/brand.json`. Preserve the exact public URL from a PayPal QR code and keep the source image out of builds. The support checks in `tests/packages.py` cover duplicate destinations, altered links and the combination with Cash App. Rebuild the HTML after any change. Recipient identity and payment completion need separate confirmation with the provider.

## Local builds and editing

- The separate original-resolution Riviera uses the [native surface layout](native-geometry.md). The 431 legacy stock batches account for 8,637,688 quads. The original hood lead (1,320) and optional display plate and carrier (13,168) complete the 8,652,176-quad source scene. The local integration keeps 5,977,997 body quads, 747,062 matched running-gear quads and the two restored assemblies. It replaces the earlier cabin and superseded hardware with the verified cabin review 5 transfer and engine-02 replay. All 2,606 rows round-tripped through the viewer decoder with identical coordinates, polygon order and visibility. Conversion to float32 metres changed any one axis by less than 0.00012 mm. The physical estimates, rail and mount limitations still apply.
- Keep the 23 original hood-lead poses with the matching hood pivot. The display blends two neighbouring frames and hides the lead during artificial separation. The body GLB includes the closed lead. The optional 1997 front carrier uses the original generic Riviera script. Start with it off, keep it off modified noses and never add a personal registration. The export orders the body, options and powertrain consistently regardless of load order.
- The complete stock model ZIP measures 50,759,979 bytes including both powertrain selections and cabin alternatives. Leave Community inputs, earlier comparison hashes, optional kits and private files unchanged. Future cars may refer to a separately versioned engine when it can be reused safely. The size of this car alone gives no reason to create one repository per vehicle or engine.
- The offline L67 browser download matched the command-line GLB byte for byte. Blender 4.5 imported the L67 with 20,107,527 triangles and the L36 with 19,944,354. Both retained 62 layers and the 2,890.52 mm modeled wheelbase. The stored polygons include 344 and 273 respective zero-area or repeated triangles excluded from those display counts. The local checks covered 101 hood and trunk positions, layer selection, the optional plate, cabin alternatives, camera projection and both powertrains. Physical fit and performance on actual phones remain untested.

- Use Community for the detailed stock viewer. Core runs without the model files. The full local app also includes the separate body kits, Swap Bench and private reference index. Follow the [Community build guide](community-build.md) before replacing any package. Review model revisions in `packs/community-models.json` and source paths in `tools/community-files.txt` explicitly.
- Keep the two close-up cameras fixed on the assembled panel bounds as the hood or trunk moves. Check the real packed mechanisms with `tests/panels.mjs` and exercise camera framing, recovery after a failed load, phone controls and assembled exports with `tests/garage.py`.
- A local plate recipe uses `revision-plate/1` and carries dimensions only. A layout that embeds one uses `revision-parts/2` and may also contain private notes and placements. Preserve existing `revision-parts/1` layouts. See [Parts layout](parts-layout.md) and test native and reopened solids with `tests/plates.py`.

## Handoffs

Record changes to shared interfaces here when they affect other work. Before replacing a local preview, confirm that the expected model revisions, package boundaries and tests still match. Keep earlier revisions recoverable. Leave any proposed model or unresolved fit question clearly marked until reviewed.

When another chat changes a dependency, read its handoff before combining revisions. Report back what you checked, which build you changed and which questions are still open. A reply or an entry here is enough. Keep the record useful to contributors without access to the original chat.

### Model accuracy and confidence

Show a scoped [accuracy and confidence assessment](accuracy.md) with each model, including isolated parts, diagrams, emergency placeholders, photo alignment and captures. Include the assessment in study GLBs. Clear it during loads and failures. A new view without evidence starts unrated. Keep geometry, fit decisions and the original model downloads independent of the label.

For the US 1997 Riviera, compare both wheelbases and both tracks from the assembled tire bounds to the owner manual and brochure at printed precision. Both sources agree at 113.8, 62.5 and 62.6 in. The height difference of 0.6 in remains open. Do not transfer those checks to another year, a modified body or hidden interfaces. Use `tests/accuracy.mjs` for wrong and missing geometry, and `tests/appearance.py` and `tests/garage.py` for transitions, captures and recovery. Independent body surface measurements and physical fit checks are still needed.

### Optional Grand Prix sedan reader

Only an explicitly supplied [local study](grand-prix-assembly.md) enables these controls. The US 1997 GTP sedan has two possible study inputs, the earlier exterior and the later assembly. Show the exact year and trim when grouping cars by their shared profile. Keep the provisional front frame separate. No new pack is assigned to the catalog or Windows installer.

In an isolated checkout, only one of 572 body choices qualified for either input. The two native ZIPs round-tripped through the Garage action. Assembled GLB geometry matched the independent exports. Check the study, displayed offsets and confidence separately. Wiper alternatives, grouped roof and glass dimensions, estimated hub depth, interior structure and mechanical fit still need application-specific evidence. Captures and exports must not inherit a scale check from another car.

### Regal GS exterior comparison

A dedicated Garage review build can attach a single native exterior to one application. Match market, year, model, trim, body, engine, transmission, profile and tire. Reject ambiguous targets and existing stock assets. Keep the authoring files and model payload out of default builds and downloads.

Revision 2.1 covers the US 1997½ Buick Regal GS sedan. Its brochure and manual agree on a 109 in wheelbase but differ on length by 1.7 in. The study uses the GS brochure. All 25 layer exports and the assembled model retained the original positions and triangle indices. Offline checks covered photo alignment, switching cars, missing data and retry. Surfaces, loaded height, wheel offset, hidden structure and engine placement still need measurements.

[Issue #3](https://github.com/Officialsparxx/REVision/issues/3) compares it with a separate 1998 GS study. Both studies use the front hub midpoint and the same drawing axes. The maintainer then asked for one coherent Regal built from the best of both, so that a chassis can serve both years.

The [shared exterior](https://github.com/Officialsparxx/REVision/blob/main/docs/regal.md) in `vehicles/regal` is now the master for the US 1997½ and 1998 GS sedans. Put new exterior work there, with differences between the years in `vehicles/regal/years.py`. `vehicles/common` holds the general surface, mesh and camera code. The [first 1997½ study](https://github.com/Officialsparxx/REVision/blob/main/docs/regal-1997.md) stays available with its Blender export. Neither study applies to the LS, coupes or other years.

A shared study lists its cars under `applications`. The loader binds each one to exactly one catalog selection and rejects repeated, unknown and occupied ones. Build a Regal chassis for both years on the datums in `vehicles/regal/datums.py`. GM parts lists name one front frame for both Regals and the 1997 Grand Prix, but different front lower arms, trailing arms, lateral rods and springs. Open questions are the suspension code of the GS, measured mounting positions and three Canadian survey sizes that differ from the model by 60 to 116 mm.

### LS1 engine reference

Keep the [LS1 application index and crank diagram](https://github.com/Officialsparxx/REVision/blob/main/docs/ls1.md) separate from the [casting study](https://github.com/Officialsparxx/REVision/blob/main/docs/ls1-assembly.md). The index’s 43 US year, trim and body records establish engine applications only. The casting study models a 2002 US Camaro Z28 coupe with MM6, two unloaded mounts and a 12628771 service pan. Preserve the original crank frame, the independent seal and facing references and the distinction between displacement space and solid material. No host placement, stock package, license or release changes.

The shared designs drive the STEP, full tessellation and offline viewer. Check the native solids and reopened STEP, including port walls, hole positions, mating faces, assembly contacts and export transforms. Retain the estimated geometry and low confidence labels. The right bank offset, flange positions, mounting height, pan dimensions and installed clearances still need physical evidence. No other car inherits the placement or a fit claim.

### Distribution planning

The owner requested **Download full sized version** for the selected model. [Model downloads](model-downloads.md) use an explicit per-body package ID. Both US 1997 Riviera trims share the same stock package with L67 and L36 alternatives. Other years can display a clearly named reference only when the shared exterior is actually in use. Cut, GT Wide, personal work, Swap Bench and the research index stay out of this ZIP. Hardware keeps the STEP solid and GLB remains a separate visible-layer export.

The owner authorized the public source and stock downloads, excluding the widebody. The [public source](https://github.com/Officialsparxx/REVision) uses a separate history. The [1997 stock ZIP](https://github.com/Officialsparxx/REVision/releases/tag/riviera-1997-v1) is pinned in the public catalog. Keep the combined optional kits, private archive, Swap Bench data, personal designs and working history out of public files. The Windows preview installs from a checked ZIP beside the executable or the versioned asset. Keep Community pins intact. License decisions remain with the owner.

The source checks rejected mixed, reduced and extra ZIP inputs. A non-rendering check invoked the download handler against a staged native app and compared the saved Blob byte for byte with the reviewed 50,759,979-byte ZIP. All 71 original embedded resources and the geometry metadata matched the previous app. The three extra ZIP segments use 575,091 bytes before base64.

The [Windows x64 preview](desktop.md) starts from Core. The native host installs a single reviewed ZIP per model revision and Windows account. Verify the file length, SHA-256, exact contents and paired stock and Series II metadata before use. Only the two US 1997 trims get their exact engine selection. Preserve existing revisions and never let an imported vehicle specify a URL or destination. The initial public release uses a single source repository and independent GitHub release assets.

The local and live Windows checks each used a clean profile, one install request and two startup checks. Both trims and the Engine tab opened. The test matched the installed ZIP against the release digest and made no 3D requests. The separate model store check exercised truncated transfers, changed bytes, offline reuse, repair and revision isolation. WebGL rendering, memory during repeated car changes and mobile use need separate verification.

The hosting study saw an ordinary release download succeed while a cross-origin JavaScript request failed in Chromium. The Windows host fetches the fixed release directly. The offline stock browser edition embeds the same stock ZIP data and the pinned provisional front cradle. Keep browser saves, Windows library installs and editable personal projects distinct.

The [first public preview](https://github.com/Officialsparxx/REVision/releases/tag/v0.2.0-preview.1) was built from the separate source checkout. The Windows ZIP was 2,844,893 bytes and the stock browser ZIP was 53,932,712 bytes. Both packages and the 50,759,979-byte model returned HTTP 200 without GitHub credentials. Every byte, SHA-256 and ZIP integrity check matched. The browser save handler reconstructed that exact model ZIP. Both viewers contained the same 65 hardware assets and app script.

Editable cabin and Grand Prix authoring code are independent source studies. They stay outside the Community file list and runtime downloads. The separate front seat changes and the Grand Prix exterior have no effect on the installed cabin or the provisional cradle. Keep local adapters, reference images, private body kits, working archives and personal support settings outside the public checkout.

### Series II and the 1997 Riviera

The paired stock pack in the Windows and browser previews declares `requires = ["series"]`. Use the [engine integration notes](series-ii.md) to check the matched pair before a change. Only this combination exposes the Engine workspace. The self-contained stock revision remains available for existing builds. A new body with a missing or mismatched engine dependency must fail validation, and an old body must keep its embedded engine. Community still uses its two pinned model pairs. Do not add assets through auto-discovery.

The first preview passed packed panel motion on stock and both local styles, cockpit, radio and engine GLB checks, private edits, the two exact US 1997 installations, and a body without its stock resource. Keep the new cabin finishes, named parts and textures with their matching loader. A refresh of the cabin must update the engine’s stock payload and table hashes only after bytewise checks of the other surfaces and mechanisms. Testing a local preview has no effect on review or distribution status.

The service views support different fuel, vacuum and ignition layouts for the L36 and L67. Check the selected parts, closed-panel exports and trace endpoints on both engines. Sensor placement, hose bends and bracket fit still need independent evidence.

### Riviera cabin staging

The 1997 US floor-shift interior is a visual reference for the same supported 1995–99 shell selections. Equipment differences remain open. The local candidate replaces the stock `all|body|inside` rows with named `all|cabin.<part>|inside` rows and sets `stock.cabin` to `riviera-1997-1`. The single solid-roof headliner previously packed under `all|body|shell` with material `lining` moves to the overhead group using the original loft. Check the source before applying that exception to another revision or roof. Keep all non-interior payloads, the original vehicle frame, motion and engine dependencies intact. Never layer both cabins or promote this candidate through a Community fingerprint change. Before combining revisions, verify the named groups, unchanged non-interior surfaces, restored poses and isolated GLB coordinates. The [cabin evidence and checks](riviera-cabin.md) are public-safe and explicitly listed for packaging. Model data stays in separate staging.

### Local trim selections for the 2014 Malibu

The [Malibu study](https://github.com/Officialsparxx/REVision/blob/main/docs/malibu.md) extends the local Garage exterior path with one list of exact applications. Start at US 1LS. GM's 2014 identification guide on page 21 lists eight US series including Fleet and Eco. Two additional package illustrations exercise the 17 and 19 inch wheels. Use a single native shell, explicit component alternatives and finish changes on shared meshes. The comparison profile is diagram-only. A conflicting stock asset, ambiguous identity or mismatched choice must never select a sibling. Keep the original single-application review and public Grand Prix controls intact.

Exterior 1.2 opened all ten selections offline. Both native readers preserved source coordinates and polygon indices. The assembled GLBs, 300 separate layers and ten Blender imports passed. A second build against the public Regal integration kept the Grand Prix gates intact. Long review palettes use a two-row layout at narrow widths. GM PI1134 places the 2.5L ECO emblem on the left when present and the eAssist emblem on the right.

The fleet guide length differs from the retail brochure by 0.2 in. The maximum exposed side glass is about 16 mm below the Canadian group measurement in the drawing. Fleet wheel and lamp details, the limited eAssist equipment, body sections and all fit questions remain open. This work does not change the public catalog, pinned downloads or review status.

Visual 2.0 adds a static cabin to the same ten local selections. A review table can supply named cabin cameras in the centered road frame and a study label. Existing exterior reviews keep their original views. GM's US brochure, owner's manual, instrument guide and LS photographs support the visible differences. Check the first 938 rows against Exterior 1.2 and test the cabin options separately, including the headliner, display and trim finishes. The glass shader changes for visibility. No H-point, seat rail, column or restraint fit has been established. Keep the native source frame independent of the inspection cameras.
