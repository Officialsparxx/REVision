# Riviera cabin authoring sources

The editable reference is the 1997 US Buick Riviera Supercharged with floor console and solid roof. See the [application and evidence notes](../docs/riviera-cabin.md) for the optional 1995 comparisons, reference measurements, image locators and known intersections. Read the [project handoff](../docs/project-decisions.md) before changing a shared component. Keep revisions independent of the installed model packs.

## Working on the center stack

The radio, climate panel and surrounds can be constructed independently in Python. These modules require Python 3.10 or newer, NumPy and Shapely 2.1 or newer with constrained Delaunay triangulation. Run from the repository root in an environment containing those libraries.

| Source | What it builds |
| --- | --- |
| `riviera97/stack.py` | 1997 wood surround, combined Delco CD and cassette radio, empty flap, loaded edge and climate unit |
| `riviera97/early.py` | 1995 surround, CD-only radio and early climate unit |
| `riviera97/tape.py` | 1995 cassette radio and separate console player. Pair with the early surround and climate unit |
| `riviera97/receiver.py` | Uninstalled 09375624 example, including sheet metal, heat sink, side ears and connector faces |
| `riviera97/surfaces.py` | Oriented face, rolled profiles, panels, lettering placement and control channels |
| `riviera97/typeface.py` and `riviera97/dial_numbers.py` | Drawn control legends, segmented digits and instrument numerals |

Each component generator yields a group name and an ordered list of patches. Each `Surface` has a name, finish, points, faces and an optional control channel. For example, the following selects the original 1997 receiver with an empty slot.

```python
from cabin.riviera97 import stack

assembly = dict(stack.components())
receiver = assembly["radio"] + assembly["flap"]
for patch in receiver:
    print(patch.name, patch.channel, patch.points.shape, patch.faces.shape)
```

Use either `flap` or `cartridge` with the 1997 face. Omit both on the 1995 layouts. The early cassette option replaces the four CD storage doors with its console player. Keep the cassette radio and remote unit together. The photographic examples do not justify installing the loose receiver case or using it as a panel drilling template.

For the independent layout check the module entry point is `python -m cabin.riviera97.check`. It compares the photographed proportions to 23 switch centres in the owner's book, using four registration points separate from the comparison. The output is in pixels. See the evidence notes before interpreting the differences. The viewer's option and interaction checks live in `tests/riviera-cabin.mjs`.

## Datum and surface ownership

Coordinates are millimetres from the ground point midway between the axles, with X left, Y aft and Z up. The local frame of each control reads right, up and out toward the occupants. A patch's face indices are zero-based and local to that patch. Preserve winding, channel, material and order across grouping. The native viewer frame is (X, Z, −Y) mm and the GLB frame uses the same orientation in metres. Preserve original triangles and quads before any display conversion.

- `cluster.py`, `panel.py`, `outlets.py`, `surround.py` and `column.py` cover instrument marks, recesses, vent returns, dash and column fittings.
- `seating.py`, `restraints.py`, `door.py`, `trim.py` and `quarters.py` build and refine the upholstered components, door hardware, belts and rear trim.
- `front_trim.py` provides the [separate front seat correction](../docs/riviera-cabin.md#separate-front-seat-correction) against the review 6 front bucket and belt patches. It requires the matching host. Its guide and boot shapes are visual estimates.
- `front_trim.py` is a separate revision for the two 1997 front buckets. `replacements(group, surface)` takes a single original patch in the review 6 body frame. Apply it once to the original ordered `bucketL`, `bucketR` and `belts` patches. An empty sequence retires a superseded part. Keep every patch in a nonempty result. The webbing, guide, upper shroud, lower boot and plate are replaced together. The revised stitching follows the revised skirt. Rear belts and all other groups stay unchanged.
- `selector.py`, `storage.py`, `footwell.py` and `roof.py` cover the shift gate, compartments, pedal pads, carpet details and roof fittings.
- `details.py` follows the host surfaces for several controls and trim returns. `finishes.py` creates procedural samples for the viewer and exports.

The full car depends on the original author's body, cabin base and its registration functions. These modules alone do not reproduce the complete host vehicle. The independent local assembly adapter and frozen source data stay outside distributable files. The user-facing viewer works from an existing matched pack. It does not import Python or fetch source photographs.

When making a revision, preserve the original, record what was measured and what was inferred, check the host first and compare the new parts separately. The [modeling](../docs/modeling.md) and [validation](../docs/validation.md) guides describe the evidence and review process.
