# Modeling and evidence guide

## Start from the question

A silhouette review, a collision screen and a hole-location drawing need different evidence. Identify which one you are doing. A detailed render can improve the first without adding confidence to the other two.

| Feature | Preferred source geometry | What to check |
| --- | --- | --- |
| Styling, paint, freeform sheet metal | Splines, controlled surfaces, subdivision or a sculpt | Sections and silhouettes from several angles. Keep the stock shape separate from damage and modifications. |
| Panel edges, flanges, cutouts and returns | Datum-controlled sections and dimensioned curves | Edge position, radii, thickness, gaps and mating surfaces. Preserve the interface while refining the visible skin. |
| Hardware, wheel seats, mounting brackets and holes | Editable constrained sketches, extrusions, revolutions, bores and patterns | Size, pitch, bolt circle, contact face, thread axis, clocking, spacing and tool access. Supply a solid interchange file when available. |
| Cast transmissions, steering and engine parts | Anchor a hybrid model to the joint faces, output centers and hole axes first. Build the casting around those constraints. | Validate each interface independently. A nearby casting alone cannot locate a threaded hole. |
| Hoses, rubber, suspension and movable assemblies | Controlled paths and actual pivots plus a range of motion | Identify intended contacts. Keep rigid, flexible and swept-volume results separate. Record the start pose, limits and assumptions. |
| Unidentified features and future parts | Separate proxy, bounding volume or unresolved point | Say exactly what is missing. Keep unverified substitutions out of the stock layer. |

**Do not smooth, sculpt or globally rescale away a failed fit.** Fix the upstream dimensional assumption, keep the old result and explain the evidence for the new one. Use dimensioned geometry in Blender if it holds the constraints. The brand of software is immaterial.

## Shared assemblies

Begin with an inventory of reusable parts. Separate application records from geometry. A new trim, year or host can reference an existing component without copying the mesh. Correct a shared defect once and test every reference. Check the effect on siblings and keep a separate design only where construction or evidence requires it.

- **Body.** Reuse a shell for the same supported body style. Document bumper, lamp, wheel, greenhouse or other differences as replacements. The 1995–99 Riviera uses the 1997 exterior as a named reference in the full build. Other years keep their own application data. The selection never grants access to another car’s swap result.
- **Engine.** Place a supported long block once. Record variant-specific internals, induction, fuel delivery, drive, sensors and accessory parts separately. Keep the routing between engine ports and vehicle equipment in the host. An L67 reference is insufficient evidence for L36 intake geometry or injector location.
- **Profile files.** Body records point to a profile ID. If only part is shared, supply a single base profile in `reuse.from`, an explicit `reuse.fields` list and a `reuse.reason`. Keep the child's identity, sources and changed controls in the child. Chained templates and inherited detail permissions are invalid. Use `detailFrom` only with an explicit application rule and an available master. Source coverage and a matching envelope are necessary checks. Neither proves attachment compatibility.
- **Quality.** Use the most detailed supported assembly throughout viewing, isolation, measurement, comparison and export. If it fails to load, report the problem. Reserve low-detail bodies for clearly marked placeholder previews. Label diagrams, concept routes and estimated castings independently. Do not promote a mesh solely because it looks smooth. Check distinctive features, local dimensions, independent views, axes and interfaces. Record unverified features separately.

## Identity and sources

1. Pin the year, market, option, transmission code and revision as far as the evidence permits. Verify that a supersession applies to the intended assembly. Two catalog numbers using one illustration are not two independent measurements.
2. Check original drawings, service dimensions and direct measurements. If measurements are missing, search public sources with the exact part number, variants and engineering terms. Review manufacturer data before retail descriptions. Use listings and build logs as leads. Reject box dimensions, unsourced generated values and measurements for a different variant.
3. Include a reference photo or technical drawing for the specific form. Use distinct views to constrain depth. Record the camera angle, likely distortion, scale anchors and any occlusion. Prefer a view or dimension that was not used to fit the model for testing. No visual reference means a concept or research note pending evidence.
4. Keep each native value and unit, conversion, feature endpoints, source locator, applicability and uncertainty. For measurements include the tool, registration, setup and repeats. For calculations record inputs and formula. Log contradictions explicitly. Do not treat the number of printed decimals as tolerance.
5. Preserve existing source and credit notices. Link copyrighted materials without redistributing them. Do not include private scan data, plates, addresses, personal file paths or capture metadata. For owner measurements a sanitized evidence ID is enough for a public draft.

## Coordinates and files

Use millimetres and degrees internally. State the axis, origin and face normal of every part. The standard installed vehicle frame uses X toward vehicle left as viewed by a forward-facing occupant, Y aft and Z up. Left and right stay fixed on right-hand-drive vehicles. The standard origin is the midpoint between the front hub centers. For a different frame keep its original definition and a rigid transform into the host. Existing Riviera viewer coordinates use a separate car frame with a surveyed or estimated transform per module. Do not infer an offset from an object name.

Reference the fastener library in the joint. Check thread designation, engagement, under-head length, flange, washer stack, seat type and head clearance. A match on nominal diameter permits a search, never an automatic swap. ISO and DIN wrench sizes can differ. Material strength, grade, torque, joint compliance and road safety cannot be decided from geometry alone.

Keep native sources, STEP solids, display meshes and installed transforms separate. Export triangles only for display. Check at least one known scale and one independent feature after export. Test assembled and exploded states, then reset and compare every original transform.

## Evidence by dimension

| Label | Meaning |
| --- | --- |
| Documented | A source explicitly gives this dimension for the identified part. |
| Measured | A person recorded this feature with a stated setup. |
| Derived | A reproducible formula or registration produces the value. The inputs and assumptions travel with it. |
| Estimated | A proxy, visual inference or simplifying choice. A smooth fit is still an estimate. |
| Unknown | No defensible number. Leave the value empty. Never fill it with zero. |

Every critical dimension gets a label. Record manufacturing limits only if sourced. Measurement uncertainty, image residual, numerical precision and real manufacturing variation are different quantities. A sample count is not a fit probability.

## A meaningful review

Compare the stock car first. Confirm the correct host geometry, engine and parts are visible. Test the same poses against each revision. Report regions, which surfaces touch, the closest points, range tested and what is missing. State meaningful negative evidence, such as a stock part that crosses a reconstructed rail or a real builder reporting a clash the model misses. Keep that interface unresolved until explained.

An example is the W-body 4T80-E study. A photo-based trial can tell us which direction to investigate while a remaining original 4T65-E side-cover intersection prevents a definitive rail conclusion. A clearance flag is not permission to cut the rail.

Accepting a reference into the catalog, accepting a geometric approximation and physically checking an installed assembly are different decisions. Preserve that distinction in the app and in release notes. The maintainer reviews changes and credits before publication.
