# Model accuracy and confidence

Choose **Accuracy** under the model name to see what the current view represents, which evidence supports it and where it may be wrong. The numbers on a diagram can be documented even when the surrounding shape is unknown.

**Accuracy** describes the type of check or approximation. **Confidence** describes the strength of the evidence for the named feature or view. Both are qualitative. A percentage for a whole vehicle would require a defined sample of real measurements, tolerances and a way to combine the errors. REVision has no such vehicle-wide result.

| Confidence | How to read it |
| --- | --- |
| High | A specific comparison passed, such as axle spacing against published numbers or STEP dimensions against their recipe. |
| Moderate | References support the general proportions or diagram values. Surface deviations or measuring points may still be unknown. |
| Low | Important shapes or placements rely on estimates, or the view borrows a different application. |
| Unrated | There is no applicable check, for example for a local layout or a new model without an assessment. |

## Example from the US 1997 Buick Riviera

The original-resolution Supercharged model and its Base application use the same reference body. Garage reads the tire coordinates of the loaded stock model. It finds the midpoint of each tire's left and right extents and its front and rear extents, in the assembled frame. From those centers it compares the wheelbase on **each side** and the track at **each axle**. It ignores display offsets and never changes the mesh to make a check pass.

| Dimension | Owner manual | Buick brochure | Loaded stock model at table precision |
| --- | ---: | ---: | ---: |
| Wheelbase | 113.8 in | 113.8 in | 113.8 in on both sides |
| Front track | 62.5 in | 62.5 in | 62.5 in |
| Rear track | 62.6 in | 62.6 in | 62.6 in |
| Height | 55.2 in | 54.6 in | Unresolved |

See the [1997 owner manual, p. 6-72](https://www.buick.com/ownercenter/content/dam/gmownercenter/gmna/dynamic/manuals/1997/buick/riviera/1997_buick_riviera_owners.pdf#page=309) and [Buick's 1997 specifications](https://xr793.com/wp-content/uploads/2024/02/1997-Buick-Full-Line-Prestige.pdf#page=26). The numerical comparison checks the model against its own design references. These are nominal values at the precision of the printed inch tables. They cannot establish production tolerances, the actual height of a specific car or an independent surface error.

When these checks agree, **Scale checked** means high confidence in those three dimensions. Overall exterior proportions have moderate support. Mounts, clearance, interior dimensions and individual routes remain estimates. The sources disagree on height by 0.6 in. A failed scale comparison shows **Mismatch** and low confidence. If the checks cannot be made, the scale claim is omitted. Other years using the same mesh retain the shared-reference warning.

## Other views and saved files

- Car and Body study use the same assessment. Isolation and layer changes narrow its scope. Opening a panel or separating parts never improves the assessment. Photo alignment uses the assembled model.
- Emergency placeholders and the provisional Grand Prix front cradle carry low confidence. A schematic outline in the picker or a comparison is separate from the model opened in Garage.
- For standard hardware, a high rating covers the checked nominal CAD envelope. The STEP reimport limit of 0.0001 mm is a numerical check against a recipe. Verify real threads, seats, tolerances and mating surfaces independently. The partial wheel hardware references and example stacks have lower confidence.
- The engine studies include estimated surfaces and routes. Local edits and layouts have no assigned confidence. A cabin view with your own STL parts is unrated, and the rating of the whole car says that these parts are not covered. A display gap cannot establish physical fit.
- Saved views include both labels. Assembled GLB studies carry an `assessment` in `asset.extras`. Emergency GLBs use the existing root node extras. Original model packages and component STEP files stay unchanged.

## Adding and checking a view

Return a scoped assessment from the view's `assess` callback or use a fixed entry in `app/accuracy.mjs`. An unrecognized view is unrated. Keep unknowns explicit, link evidence for the exact application and test both correct and deliberately incorrect inputs. Do not derive confidence from triangle counts, file size or how convincing a render looks.

Run `node tests/accuracy.mjs` for the source-only checks. To repeat the three scale comparisons and both engine checks against a local full stock pack, extract its geometry directory and run the following commands.

~~~text
node tests/accuracy.mjs path/to/geometry
node tests/engines.mjs path/to/geometry --stock-only
~~~

Omitting `--stock-only` from the packed engine test also checks the optional local body kits and requires those files. Follow [validation](validation.md) for browser checks, including switching applications, a failed load and a successful retry.
