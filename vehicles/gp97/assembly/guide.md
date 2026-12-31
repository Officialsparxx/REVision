# REVision · 1997 Pontiac Grand Prix GTP sedan

**Private visual study for review.** This is the US GT four-door with B4S, L67, MN7 and front-wheel drive. The equipment combination is a reconstruction. There is no measured donor, verified bill of materials or installation approval. Preserve the earlier exterior separately.

## Start here

Extract the whole review to one folder. Open [Evidence.html](Evidence.html) or [Grand-Prix-Inspection.html](Grand-Prix-Inspection.html) in a current desktop browser. Both pages work offline. The evidence page includes source links, a searchable index, limits, checks, ten separate hub STEP files and both research records. The external references require a connection.

- **See the car.** The [inspection sheet](Inspection.png) shows the assembled sedan and underside, selected cabin parts, engine bay and left front hub. The four detail views hide parts or crop the view to expose the controls and mechanical assemblies. Lighting, reflections and glass appearance are illustrative. Use the section inspector for dimensions.
- **Inspect without loading 3D.** Keep the `Sections` folder alongside the inspector. Use the arrows or choose a cut. Click a line to identify its component. Drag to pan, scroll to zoom, and press F with the drawing focused to fit. Reset retries a cut if its companion file is missing or mismatched.
- **Measure.** Choose a feature or press M and click two visible edges. Use Isolate for a single component. The JSON includes the assembly revision, plane, part, material, source row, polygon, triangle half and both installed points. Source indices are zero-based. The cut selector is one-based. “Also on” identifies coincident visible geometry in this plane. It cannot determine how physical parts fit.
- **Review the whole car.** [REVision-Grand-Prix.html](REVision-Grand-Prix.html) starts on this sedan. This is the full model. Use it only with sufficient memory and a working WebGL environment. Under Body study, choose Glass and roof, Front hubs and rotors, Front wheels and hubs, Cabin, Dashboard and controls, Engine bay, the uncovered powertrain or Underbody. Gauges is a close inspection view. Reassemble before using the 3D ruler.
- **Compare a photo.** In Body study, mark the center of each wheel cap, front first. The live overlay uses the installed cap faces. The brochure preset retains its original registration to compare body revisions. Lens, load, trim and perspective can dominate small differences.

## Choose the data

- [Native ZIP](Grand-Prix-1997-GTP-Assembly-Native.zip) retains 6,468,630 vertices and 7,312,831 source polygons across 311 parts. It includes both blade sets, hidden backing pieces, the optional comparison harness and original powertrain corners. Use the included guide when reading the streams. Positions are stored as 64-bit millimetres. Some donor coordinates arrived at 32-bit precision and cannot gain information from wider storage.
- [Assembled GLB](1997-Grand-Prix-GTP.glb) contains 275 active parts and 10,899,739 triangles. The right-handed GLB uses 32-bit metres, X left, Y up and Z forward. Its display triangles skip 73 original zero-area halves. It is a separate viewing and interchange copy.
- The inspector and measurement records use X left, Y aft and Z up in millimetres. Zero is the nominal midpoint between the front wheel centers. The ground reference is Z = −330.8. Native series positions require the one stored translation in `assembly.series.translationMM`. The GLB and inspector have already applied it.
- [Review-files.sha256](Review-files.sha256) lists the portable files. [Evidence/proof.json](Evidence/proof.json) records the originating sections, transformations and individual geometry checks. Model downloads and local bytes stay separate from the published library. No installation or network account is needed.

## Read the limits

The glass study uses grouped survey marks and photographs. Hood intersection A remains unresolved. The revised front side opening is closer in the brochure and farther from one independent side view. Hub pilot reach and wheel offset are estimates. The Timken 513121 study supplies the installed front assembly. GM 12429204 is an independent comparison. The hidden wheel pad, lug seats and tolerance stack are unmeasured.

The [seal correction](Evidence.html#returns) preserves the original samples and records 60 reversed triangle windings. Transverse triangle intersections within the eight pane groups dropped from 17,428 to zero. The [seam table](Evidence.html#seams) still lists 18 overlapping component pairs. Separate checks found existing paint folds in the hood and rear body. The cross sections describe the modeled returns. Actual molding and adhesive depths are unknown.

The [joint comparison](Evidence.html#stud-seats) covers both lower ball studs and both outer tie-rod studs. Sections 68–71 pass through them in the corresponding spindle frame. The revised axes share the modeled bores. Readings 14–17 follow exposed edges. Each lower stud measures 27.09 mm along its side and 27.00 mm along its axis. Each outer tie stud measures 22.48 mm along its side and 22.40 mm along its axis. The [arm and rack comparison](Evidence/host-22b.json) checks the revised pressings, three-hole flanges, rivet references and socket necks. The production tapers, seat depths, fasteners and exact socket shapes remain unknown.

The cabin transfers some datums from a different 1997 sedan. The installed L67 and MN7 are partial. The frame, suspension, wiring, mounting, hoses, fuel system and exhaust include estimated or schematic surfaces. Selected checks find one crossing pair at the right output seal. Faceting is a plausible explanation from the related solid check. The original geometry remains. See [the checks](Evidence.html#results).

The review was checked by decoding geometry and topology, reopening the GLB, exercising offline controls and inspecting numerical cuts. A full interactive WebGL inspection remains outstanding. No model measurements establish safety, service fit, roadworthiness or machining limits.
