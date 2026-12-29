# 1997 Riviera transmission study

These are US front-wheel-drive Riviera coupe applications. Keep the standard and heavy-duty passenger-side components distinct. A badge or a shared case by itself cannot identify a donor.

## What the evidence supports

| 1997 reference | Base | Supercharged |
| --- | --- | --- |
| Engine and transmission | L36 · 4T65-E · MN3 | L67 · 4T65-E HD · MN7 |
| Secondary ID chart | 7BDB or 7FHB | 7BMB or 7FBB |
| Drive and driven sprockets | 35 and 35 | 37 and 33 |
| Case extension | 8651908 | 24205593 |
| Right CV reference | GSP NCV10028 | GSP NCV10216 |
| Right inboard end | 34 male splines | 39 male splines |
| Right compressed catalog length | 658 mm | 644 mm |

The [1997 identification chart](https://www.gmtuners.com/transmission/1997_4T65-E.pdf) distinguishes the four transmission tags. Both Riviera options list a JSFM converter. The chart gives the same 3.05 carrier and 35/35 sprockets for the two Base tags but differs on the overall ratio by 0.01. Retain that discrepancy. Compare the [case extension listings](https://www.gmpartsgiant.com/parts-list/1997-buick-riviera/transmission_automatic/automatic_transmission_case_related_parts.html), [final drive parts](https://www.gmpartsgiant.com/parts-list/1997-buick-riviera/transmission_automatic/automatic_transmission_internal_power_train_parts.html) and [case diagram](https://charm.li/Buick/1997/Riviera%20V6-3.8L%20SC%20VIN%201/Repair%20and%20Diagnosis/Transmission%20and%20Drivetrain/Automatic%20Transmission%2FTransaxle/Locations/Case%20and%20Associated%20Parts/) separately. The two housings share the mounting pattern in this reconstruction. The service numbers, internal bearing arrangements and shaft ends differ.

[Axle applications and spline counts](https://www.autopartsprime.com/p/1997-buick-riviera-axle-shaft) were compared with the [left axle](https://gspnorthamerica.com/products/ncv10235), [standard right](https://www.finditparts.com/products/4649890/gsp-auto-parts-north-america-inc-ncv10028) and [HD right](https://www.partzilla.com/product/automotive/GSP-NCV10216?app=d5a4d2a08869f491e8fb0d7e2520d47fc3a39679) listings. The shared left reference is NCV10235, 560 mm compressed with a female 34-spline inboard end. Each outer reference has 33 splines. Replacement lengths vary by supplier and measurement convention. The model adds an estimated 22 mm on the left and 21 mm on the right along the lateral axis. These are assumptions for one stationary view. The listed lengths cannot establish installed length, plunge margin or full-lock clearance.

[GM case seal](https://parts.gmparts.com/product/gm-genuine-parts-automatic-transmission-case-extension-seal-08651419), [shaft seal](https://parts.gmparts.com/product/gm-genuine-parts-automatic-transmission-front-axle-shaft-seal-24202835) and [sensor seal](https://parts.gmparts.com/product/gm-genuine-parts-multi-purpose-seal-%28o-ring%29-10475299) dimensions constrain selected details. They provide no factory tolerance for the reconstructed casting. The [brace service illustration](https://charm.li/Buick/1997/Riviera%20V6-3.8L%20SC%20VIN%201/Repair%20and%20Diagnosis/Transmission%20and%20Drivetrain/Automatic%20Transmission%2FTransaxle/Transmission%20Mount/Service%20and%20Repair/Transaxle%20Brace/) and the shared fastener arrangement support a mounting study. Pad location, bracket thickness, bolt seating and case threads remain open.

## Reference checks and limits

- The end housing uses [bushing-type](https://www.buffaloengine.com/catalog/p-104405/84770-4t60e-4t65e-used-extension-housing-bushing-type) and [bearing-type](https://www.buffaloengine.com/catalog/p-104457/84770d-4t65e-used-extension-housing-bearing-type) supplier views. Four refits each held out one flange-hole center in each of four end views. At 642 pixels wide the 16 projected discrepancies averaged 3.87 pixels and peaked at 6.44. These checks reuse views of the same parts. Lens, depth and scale remain uncertain. Do not convert the errors to a physical tolerance.
- [Case and connector diagrams](https://atracom.blob.core.windows.net/gears/1997/1997-09/gsep97p36.htm), the [1997 case plug](https://charm.li/Buick/1997/Riviera%20V6-3.8L%20SC%20VIN%201/Repair%20and%20Diagnosis/Transmission%20and%20Drivetrain/Automatic%20Transmission%2FTransaxle/Description%20and%20Operation/Electrical%20Connector/) and [floor selector](https://www.gmpartsgiant.com/parts-list/1997-buick-riviera/transmission_automatic/shift_control.html) guide separate service groups. The cable ends at a modeled cowl continuation. Pin shape, circuit routing, lever movement and switch adjustment are outside the verified scope.
- The [cooler pipe catalog](https://www.gmpartsgiant.com/parts-list/1997-buick-riviera/transmission_automatic/transmission_cooler_pipes_indicator.html) lists two 25606898 clips with a 7 mm service hole and two 11609989 screws. The study uses nominal shanks and uncompressed seal dimensions. Clip shape and locations are estimates. The separate 25631273 clamp, 25631274 bracket and support attachment need further evidence.
- Reopening the CAD solids, checking axes and comparing their transforms with the viewer verifies the files. No production drawing, drilling pattern, installation clearance, sealing performance or 4T80-E fit is established. Engine and cradle mounting envelopes still need independently located hard points and travel checks.

## How to inspect the option

Choose **Engine → Riviera bay**. Expand **Driveline** or use **System**. The case, right extension, rotating parts, axles, controls and cooler lines have separate filters. Use **Connected** for one step along a modeled relationship, including functional pairs such as the speed wheel and sensor. A link does not assert contact. Use **Garage → Body study** for installed layers. The GLB and reference JSON identify the selected transmission. An isolated export may contain only a subset of its components.

## Compatibility

The optional `series.transmissions` table requires both applications and the matching body without an embedded axle pair. The part group remains `s2.<engine>|transmission|<id>`. The engine field can be `both`, `L36` or `L67`. The existing host gate still applies. The viewer checks selection, counts, links and key component fields in addition to the builder's pair digests. The older paired preview without that table retains its original L67-only gearbox and embedded axle representation. Keep a self-contained legacy body independent. Never infer installed donor support from either preview.

For a new candidate run the real-pack checks in [Series II](series-ii.md#checks). In particular, reject a wrong housing, axle or drive pair before enabling a host. Check both directions of a trim change, the bare-engine view, isolated axle and cover exports and the named cabin groups. Keep revisions local until the maintainer makes a distribution decision.
