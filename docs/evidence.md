# Evidence in REVision

The app and the command-line checker read the same JSON format. Its stable identifier is **chassis-atlas-evidence/1**, named for the vehicle library. A brand change does not invalidate a measurement.

Start with [the worked example](../examples/riviera-wheel-nut.json). Open it under Contribute or read it as text. For one quick note, the [observation template](../templates/observation.md) is enough.

## Fields

| Key | Meaning |
| --- | --- |
| schema | chassis-atlas-evidence/1 |
| vehicle | Integer year, make, model, market, trim, engine and transmission. Put special packages or body styles in trim. |
| part | Name, number, manufacturer, revision and side. Use unknown for a missing identifier. Do not use a VIN. |
| purpose | observation, styling, clearance or interface |
| method | note, sculpt, parametric or hybrid |
| datum | Reference plane, axis or endpoints. State the positive direction, measurement pose and coordinate convention when relevant. |
| scope | Exactly which feature and claim are under review |
| evidence | A list of unique source IDs, type, HTTPS address and locator. A diagram needs a callout or figure. A manual needs a section or page. For field measurements give the setup and tool. |
| dimensions | Each row has id, feature, value, unit, status, sources, note and critical. Optional tolerance and uncertainty are in that row’s units. |
| checks | Each row has name, outcome and note. Outcomes are pass, fail and unresolved. |
| limitations | Open questions and effects of unverified features |
| credit | Boolean public and a handle. Use an empty handle if public is false. This setting does not hide the identity associated with an external account. |

Use IDs starting with a letter followed by letters, digits, underscores or hyphens. Measurement IDs are unique within a record. Use a source ID in dimensions.sources instead of copying a URL into every measurement.

## Evidence and dimensions

- Source types are manufacturer, manual, diagram, photo, field, report, catalog and calculation. Include at least one photo or diagram for geometry. A proprietary drawing can stay private when authorized. For a local draft use an empty URL and a locator such as **private:ref07 drawing 3, section A**. A reviewer must still be able to check the evidence to substantiate the claim.
- Supported units are mm, cm, m, in, deg and count. Length conversions use exactly 25.4 mm per inch. A count must be a nonnegative integer. An angle is never treated as a length.
- A documented value needs an explicit manufacturer, manual, catalog or drawing source. A measured value needs a field source. Derived values need the actual inputs and calculation. Explain an estimate even if its only basis is a photograph. Unknown values are JSON null. No zero or fabricated uncertainty is inserted.
- Put limits in tolerance as **[absolute lower limit, absolute upper limit]**. Preserve the source and unit. Measurement uncertainty is a nonnegative magnitude with its method, repeat count and coverage explained in the note. Leave it out if unknown.
- A component can be constrained and still be uncertain. Only clearance and interface claims need the stricter geometric checks. Their method must be parametric or hybrid and there must be a documented, measured or derived critical dimension and at least one check. The checker does not certify what the geometry contains.
- Keep links free of account tokens, referral IDs and owner information. Do not include binary data or executable material. A submission is limited to 500 KiB, 100 evidence sources, 300 dimensions and 100 checks.

## Reviewer example

The listed replacement wheel nut has a nominal M12 × 1.5 thread and a 19 mm hex. A 60° included seat angle specifies a direction. It does not tell you how far the nut sits into an unidentified wheel. The CAD file can pass its dimensional check and the installed seating check can remain unresolved. Keep those two decisions separate.

The [Dorman specification](https://www.dormanproducts.com/p-103129-611-9641.aspx) and [1997 Riviera wheel parts listing](https://www.gmpartsgiant.com/parts-list/1997-buick-riviera/brakes_rear_axle_propeller_shaft_wheels_tires/wheels_wheel_covers.html) support different parts of that record.
