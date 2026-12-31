# Grand Prix exterior study

The editable code in [vehicles/gp97](../vehicles/gp97/parts.py) explores the 1997 US Pontiac Grand Prix GTP sedan. It is a work in progress. Default downloads keep the separate provisional front cradle where available. If you have a compatible native study, follow the [local viewer guide](grand-prix-assembly.md). The reader is independent of this authoring code, the installed Riviera package and swap calculations.

## Inputs and uncertainty

- The [datum table](../vehicles/gp97/datums.py) records nominal dimensions and uses source identifiers from the [vehicle catalog](../packs/gm-3800.json). The frame uses millimetres. The origin is midway between the front hub centres. Positive X points left, Y points aft and Z points up.
- [Control curves](../vehicles/gp97/controls.json) are estimated readings of the sedan drawing identified as `gp98Guide`, PDF page 12. This is an adjacent-year Canadian reference. Differences in year, market, bumper, body and trim remain open. The drawing supplies side and end views. The plan curvature is estimated.
- The front and rear overhangs share the rounding residual after applying the nominal overall length and wheelbase. This choice does not establish an error bound. Wheel offset, spoke sections, hidden surfaces and the brake installation still need measurements.

## Source map

The Python modules use NumPy, SciPy and Shapely. [Shape](../vehicles/gp97/shape.py) builds the underlying surface. [Mesh](../vehicles/gp97/mesh.py) cuts and joins panels. [Wheels](../vehicles/gp97/wheels.py) builds visual wheel, tire and brake references. The `assembled` function in `parts.py` returns meshes grouped by part and material. Sampling density affects the mesh. It does not increase the accuracy of an estimated curve.

Before integrating this study, verify the exact application, document differences to the source car, compare held-out dimensions, check the registration with the cradle and retain separate identities for the two studies. Follow the [modeling](modeling.md) and [validation](validation.md) guides. No physical fit or mechanical compatibility has been established.

Run `python tests/grand_prix_surface.py` with the authoring dependencies to check signed distance, finite off-edge sampling and rejection of invalid positions. The separate [viewer input checks](grand-prix-assembly.md) need no scientific Python stack.
