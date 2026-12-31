"""Named master shapes and rigid placements. No offsets for display or host fit."""

from dataclasses import dataclass
from functools import partial
from math import cos, pi, sin

from cad import require
from OCP.gp import gp_Trsf
from OCP.TopLoc import TopLoc_Location

from . import bell, block, mount, pan
from . import datums as d

RECIPES = {
    "block": {
        "block": block.casting,
        "liner": block.liner,
        **{"cap-" + style: partial(block.main_cap, style) for style in ("end", "inner", "thrust")},
    },
    "housing": {"housing": bell.housing},
    "mount": {"pressing": mount.feet, "shell": mount.cover, "rubber": mount.bushing, "sleeve": mount.sleeve},
    "sump": {"pan": pan.pan, "baffle": pan.baffle, "union": pan.union},
}


def pose(origin=(0, 0, 0), bank=0, hand=1):
    """Rotate about Y, optionally turn about Z, then translate. No reflection."""
    a, b = cos(bank), sin(bank)
    x, y, z = origin
    return ((hand * a, 0, hand * b, x), (0, hand, 0, y), (-b, 0, a, z), (0, 0, 0, 1))


def location(matrix):
    transform = gp_Trsf()
    transform.SetValues(*(v for row in matrix[:3] for v in row))
    require(
        abs(transform.ScaleFactor() - 1) < 1e-10 and not transform.IsNegative(),
        "Expected direct rigid placement",
    )
    return TopLoc_Location(transform)


@dataclass(frozen=True)
class Instance:
    key: str
    master: str
    label: str
    group: str
    matrix: tuple = pose()

    def placed(self, shape):
        return shape.Moved(location(self.matrix))


def layout():
    yield Instance("block", "block", "Aluminum cylinder block", "block")
    for row in d.CYLINDERS:
        n = row["number"]
        angle = (1 if n % 2 else -1) * pi / 4
        yield Instance(f"liner-{n}", "liner", f"Cylinder {n} liner", "liners", pose(row["deckCenter"], angle))
    for i, (y, style) in enumerate(zip(d.MAINS, ("end", "inner", "thrust", "inner", "end"), strict=True), 1):
        yield Instance(f"cap-{i}", "cap-" + style, f"Main bearing cap {i}", "caps", pose((0, y, 0)))
    yield Instance("housing", "housing", "T56 clutch housing", "housing")
    for side, hand in zip(d.SIDES, ("lh", "rh"), strict=True):
        matrix = pose(d.pad_point(side), d.MOUNT_ANGLE, side)
        for k, name in [
            ("pressing", "backplate"),
            ("shell", "cover"),
            ("rubber", "isolator"),
            ("sleeve", "through sleeve"),
        ]:
            yield Instance(f"{hand}-{k}", k, f"{hand.upper()} mount {name}", hand, matrix)
    yield Instance("pan", "pan", "Rear sump casting", "pan")
    yield Instance("baffle", "baffle", "Oil pan baffle", "baffle")
    yield Instance("union", "union", "Service filter union", "union")


INSTANCES = tuple(layout())
MASTERS = {name: group for group, entries in RECIPES.items() for name in entries}
require(set(MASTERS) == {r.master for r in INSTANCES}, "Unmatched master")
require(len({r.key for r in INSTANCES}) == len(INSTANCES), "Duplicate instance")
