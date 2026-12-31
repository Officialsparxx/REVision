"""Check the study. Run `python -m vehicles.regal.check` for the surface alone, or with the folder of saved sections."""

import numpy as np
import shapely as sh

from ..common.check import report
from .datums import CVS, DOCUMENTED, NOSE, TAIL, TIRE_RADIUS
from .parts import BORDER, CAR, ROOF_STRIP, SEAL, STRIP_WIDTH, backlight, lower_outline, openings
from .shape import LANDMARKS, SURFACE, body, hood_edge, tangents

# Not on the outer surface: deep in an opening, on a wheel or mirror, or only a camera aid.
SKIP = {"ground", "wheelF", "wheelR", "mirrorOut", "plateUp", "plateDn", "post", "fogOut", "fogInTop", "fogInLow", "lampIn", "emblem",
        "lock", "doorRlow", "doorFbelt", "doorSeamTop", "stopLamp", "barTopIn", "barTopOut", "barLowIn", "barLowOut"}  # fmt: skip


# Reach of the moulding and the black band at the foot of the rear window, along the car.
BAND = 0.9 * (SEAL + BORDER)


def held_out():
    """Transport Canada sizes that were not used for the shape, by sections 4.6 to 4.10 of its guide."""
    _, front, rear, *_ = openings()
    glass = sh.union_all([front, rear])
    sill = lower_outline()

    def cut(shape, y):
        return shape.intersection(sh.LineString([(y, -400), (y, 1400)])).bounds[1::2]

    stations = np.arange(900, 2300, 10.0)
    span = np.array([cut(glass, y) for y in stations])
    k = int(np.nanargmax(span[:, 1] - span[:, 0]))
    y = stations[k]
    # The hood line runs on over the gap until it meets the glass.
    back = float(hood_edge(0.0))
    hood = SURFACE.lift(np.array([[0.0, back - 60], [0.0, back - 4]]), "top")
    line = np.array([[back, 0.0], [600.0, 0.0]])
    line[:, 1] = hood[1, 2] + (hood[1, 2] - hood[0, 2]) / 56 * (line[:, 0] - hood[1, 1])
    pane = SURFACE.lift(np.c_[np.zeros(200), np.linspace(back + 60, 560, 200)], "top")[:, 1:]
    meet = sh.LineString(line).intersection(sh.LineString(pane)).coords[0][0]
    base = np.array(backlight().exterior.coords)
    base = base[np.abs(base[:, 0]) < 200][:, 1].max()
    at = np.arange(1000.0, 2400, 20)
    model = {
        "A": (meet - NOSE, "nose to where the hood line meets the glass"),
        "B": (TAIL - base + BAND, "tail to the top of the black band on the rear window"),
        "C": (span[k, 1] - span[k, 0], f"tallest side glass, at Y {y:.0f}"),
        "D": (span[k, 0] - cut(sill, y)[0], "rocker to side glass at that place"),
        "E": (2 * ROOF_STRIP(at).max() + STRIP_WIDTH, "across the outer edges of the roof strips"),
    }
    return [(name, value, CVS[name], text) for name, (value, text) in model.items()]


if __name__ == "__main__":
    raise SystemExit(report(CAR, LANDMARKS, held_out(), tangents(body), SKIP, DOCUMENTED, 2 * TIRE_RADIUS))
