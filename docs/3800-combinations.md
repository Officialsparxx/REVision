# Comparing 3800 engines and parts

**The L67 with a Gen V blower and a complete L32 can look similar at the top.** Both studies use a Gen V Eaton M90 and its lower intake. The first keeps the L67 long block, cable controls and return fuel layout. The second represents an L32 donor with electronic throttle, a separate air meter, returnless fuel and different pressure sensors. A cable-converted L32 is a third choice. The vehicle, its electronics and transmission still need their own integration study.

## Find an application

In Garage, **3800 guide** groups the US catalog by engine and generation. LN3, L27 and the early L67 have catalog records only. The Series I L67 uses an M62. The Series II L67 uses a Gen III M90. A shared L67 code cannot select the later geometry on a 1995 car. The [engine family tables](https://www.gmtuners.com/gminfo.htm) and the [vehicle library](fleet.md) describe that distinction.

The optional comparison supports ten presets based on the Series II L36 and L67 and the Series III L26 and L32. The model year below identifies the **base engine**. Selecting a modification does not create another factory trim.

| US Grand Prix sedan | L26 · VIN 2 | L32 · VIN 4 |
| --- | --- | --- |
| 2004 | GT1, GT2 | GTP, GTP with Competition Group |
| 2005 | Base, GT | GTP, GTP with Competition Group |
| 2006–07 | Base | GT |
| 2008 | Base | None |

[GM’s 2004 diagnostics index](https://service-info.gm.com/gsi/mode6/2004eparms.html) maps the engine codes to VIN digits. See the equipment tables on page 2 of the [2005](https://xr793.com/wp-content/uploads/2017/02/2005-Pontiac-Grand-Prix-Web.pdf#page=2) and [2007](https://xr793.com/wp-content/uploads/2017/02/2007-Pontiac-Grand-Prix-Web.pdf#page=2) Pontiac sheets, [year-by-year trim changes](https://consumerguide.com/used/2004-08-pontiac-grand-prix/) and the engine tables in the [2007](https://assets.gm.com/manuals/pontiac/2007_pontiac_grand_prix_owners.pdf#page=467) and [2008](https://assets.gm.com/manuals/pontiac/2008_pontiac_grand_prix_owners.pdf#page=399) manuals. The GXP V8 is outside this table. A catalog year, VIN digit or RPO alone cannot identify a replacement engine.

## Try the comparison

1. In a private build with the study installed, choose **Engine → Compare 3800 builds** or **Study L32 donor parts** on a matching Grand Prix. Garage keeps its existing stock model or dimension diagram.
2. Start with **A** and **B**. Set the engine preset before choosing options. A preset resets that slot. To study one change, use **Copy A to B**, switch to B and change one part. You can undo a copy before editing its destination.
3. Use **Side by side** to frame both models at the same scale. Choose **Throttle and meter**, **Top end**, **Six injectors** or **Pulley assembly**. **Highlight changes** marks different model parts and changes in assembled position. Expand **Model changes** to read the list. A shared mesh can represent different real parts. Some routes exist only in the reference assembly.
4. **Save comparison** creates a labeled PNG. Close the comparison to orbit, pick, search by part or number, isolate and measure. Separation disables the ruler.
5. In **Your builds**, **Save build** stores the active slot and **Save pair** keeps both configurations. **Open pair** checks both sets of choices and model fingerprints before changing either slot. **Restore previous pair** undoes that load before you edit. These JSON files contain no meshes, camera views or personal paths.
6. **Export visible parts** saves an assembled GLB and a separate evidence file. Only the chosen parts are exported. Keep these files together. Exploded offsets, highlighting and the other build stay out of the GLB. The mesh uses metres. Source datums use millimetres and follow the [Series II coordinate frame](series-ii.md).

### Three comparisons to try

| Question | A | B | Compare system |
| --- | --- | --- | --- |
| What does the Gen V change on the L67? | L67 · Gen III | L67 · Gen V swap | Blower and lower intake |
| What changes with the donor? | L67 · Gen V swap | L32 · donor engine | Top end, then Throttle and meter. Turn on Highlight changes. |
| Which Northstar plate is shown? | L67 · Gen III with Northstar | L67 · Gen V swap with Northstar | Throttle adapter. Switch to Throttle and meter to see the rest of the inlet. |

## Reading rail surface checks

Where the selected model has a matching review, **Rail surface check** isolates the sampled fuel and intake groups. Cyan dots mark locations where edges cross triangles, including locations behind visible surfaces. Rotate the engine or use **Side by side**. Separating parts hides the marks. The ruler and GLB use the actual meshes. The evidence file records the affected groups and the review method.

The original L67 reference already has crossings between its rail and blower. Some modeled mounting features overlap. On a Gen V L67 with a 1 in core and the rail left down, additional crossings appear near the upper crossover. Compare the same core with the rail lifted to see the change. **Neither configuration has verified clearance.** The source surfaces are estimates, the models are open, and the stock reference fails a clean separation check.

The review tests selected groups at their assembled positions. It excludes unrelated parts, the vehicle and operating motion. A cyan dot can indicate an intentional interface, a modeling error or a location worth measuring on the actual parts. A surface fully inside another can produce no crossing. Marker count and apparent spacing depend on tessellation and sampling. Never use them to rank fit or infer a depth.

## What changes

| Starting point | Available studies | Important boundary |
| --- | --- | --- |
| L67 | Gen III reference or Gen V conversion | Keep the L67 short block and heads. Change the lower intake and inlet hardware for Gen V. Verify PCV, EVAP, bypass, gasket, alternator and bracket clearances. |
| L32 | Donor controls or proposed Series II controls | Check pedal, electronics, metering, injector plugs, fuel pressure, return plumbing and calibration. The cable conversion changes the fuel and control layout. |
| L36 | Original composite upper, L26 aluminum upper, Gen III or Gen V top swap | The aluminum upper retains the L36 lower intake. The blower options use supercharged head and injector layouts while retaining the naturally aspirated short block. |
| L26 | Aluminum upper or Gen V top swap | The swap keeps the naturally aspirated short block and changes the heads, injector location, induction, pressure sensors and blower drive. |

[The 2004 service views](https://gm.saturn.team/Pontiac/Grand_Prix/2004/30/5/2826/79558) and [fuel rail catalog](https://www.gmpartsgiant.com/parts-list/2004-pontiac-grand_prix/fuel_system_exhaust_emission_system/fuel_injector_rail.html) identify different systems. [Top swaps](https://wbodytech.com/3800-na-to-supercharged-top-swap-guide/) and the [Gen V conversion discussion](https://grandprixforums.com/threads/the-eaton-gen-v-supercharger-faq-swap-thread-genv-gen-five-gen-5.49039/) supply builder observations. Neither establishes clearances in a particular car.

## Evidence behind the comparison

- **Long block.** The [1997 Riviera](https://www.gmpartsgiant.com/parts-list/1997-buick-riviera/engine/engine_assembly_cylinder_block_related_parts.html), [2004 Grand Prix](https://www.gmpartsgiant.com/parts-list/2004-pontiac-grand_prix/engine/engine_assembly_cylinder_block_and_related_parts.html) and [2007 Grand Prix](https://www.gmpartsgiant.com/parts-list/2007-pontiac-grand_prix/engine/engine_assembly_cylinder_block_and_related_parts.html) service catalogs cross-list piston 12539085 and rod [12593375](https://www.gmpartsgiant.com/parts/gm-rod-12593375.html) for supercharged applications, and piston 19299371 and rod [12593374](https://www.gmpartsgiant.com/parts/gm-rod-12593374.html) for naturally aspirated applications. The replacement rods supersede earlier numbers. A [2005 L32 technical overview](https://www.fastfieros.com/enginesavailable/new_for_the_l32l67.htm) describes powder-metal rods and a cast pan replacing the 2004 stamped one. Check the individual engine, pan seal and mounting provisions. The displayed Series II internals, heads and accessories are references on the donor.
- **Induction.** The [2004 application catalog](https://www.gmpartsgiant.com/parts-list/2004-pontiac-grand_prix/engine/engine_assembly_manifolds_fuel_related_parts.html) and [2007 listings](https://www.gmpartsgiant.com/parts-list/2007-pontiac-grand_prix/engine/engine_assembly_manifolds_fuel_related_parts.html) distinguish the lower intake, supercharger, aluminum upper and throttle. Verify the early 12582615 and later [19420718](https://www.gmpartsgiant.com/parts/gm-body-asm-throt-w-throt-actr-19420718.html) actuator listings separately. One exterior study covers both. The Gen V housing uses a Gen III rotor reference. Rotor clearance, discharge, gasket passages and mounting holes remain unresolved.
- **Fuel.** The [Bosch L32 reference](https://www.injectorplanet.com/products/bosch-0280156201-general-motors-12574393-1) differs from the [Delphi L26 reference](https://www.injectorplanet.com/products/general-motors-12573427). The [service rail catalog](https://www.gmpartsgiant.com/parts-list/2005-pontiac-grand_prix/fuel_system_exhaust_emission_system/fuel_injector_rail.html) calls out jumper 88988814 with replacement kit 19421334. Seal spacing and connector clearance still need measurements. The study does not simulate fuel flow or injector calibration.
- **Cable throttle.** The [ZZPerformance Northstar plate](https://zzperformance.com/products/northstar-adapter-plate) has separate Gen III and V choices. The nominal bore is 75 mm. The supplier lists a 72 mm Gen III inlet, left unchanged here. The [Northstar body](https://zzperformance.com/products/zzp-northstar-throttle-body) requires a cable setup. The [kit](https://zzperformance.com/products/northstar-throttle-body-kit) and [Series II cable adapter](https://zzperformance.com/collections/3800-air-intake/products/gen-5-to-l67-l36-throttle-body-adapter-plate) use different parts. The model leaves porting, electrical conversion and calibration open.
- **Drive.** Compare the 3.8 in press-fit reference with fourteen [modular sizes](https://zzperformance.com/collections/3800-pulleys-belts/products/3800-modular-pulley-system) from 3.8 to 2.55 in. Hub, rim, screws and belt are separate from the original. The supplier flags [snout machining below 2.8 in](https://zzperformance.com/collections/3800/products/snout-machining-tool). The study keeps the snout intact. The guide positions, effective pitch and tensioner position are assumptions. Belt path and wrap describe the model only.
- **Stack and rail.** Compare [phenolic spacers](https://zzperformance.com/collections/3800/products/m90-phenolic-spacer), the [1 in Short Stack](https://zzperformance.com/collections/3800/products/intercooler-cores) and the [2.25 in Full Stack](https://zzperformance.com/products/zzp-stage-2-5-intercooler-cores). Raising the blower moves the inlet and drive. The factory rail stays down unless the 1 in [spacer study](https://zzperformance.com/products/injector-spacers.html) is selected. The [fuel logs](https://zzperformance.com/collections/3800-fueling/products/zzp-billet-fuel-logs-gen2) mention a 2 in core. Fit with 2.25 in remains unresolved. The upper covers appear only on original-layout presets.

## Scope and review

Keep the personal study outside the tracked source and Community inputs. The optional loader validates the stock pair, Series II metadata and geometry fingerprints, component identities, source records, CAD axes and drive choices. A mismatched revision must fail openly. Follow the [validation guide](validation.md) to check a matching local build.

These are standalone visual studies. A complete donor installation still needs host-specific mounts, brackets, gearbox, pedal and controller decisions, harnesses, plumbing, accessory and hood clearances, calibration and physical checks. No pulley choice is an operating recommendation. The displayed CAD surfaces and nominal sizes cannot establish machining dimensions, interchange or safety.
