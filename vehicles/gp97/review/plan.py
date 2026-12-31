"""Independent longitudinal stations on the US 1997 brochure p. 13 cutaway.

This checks paint boundaries, not the hidden glazing. No coordinate is used to
modify the model. The same illustration informed the width of the roof bridge
and the path of its two finish strips. It is not an independent check of those.
"""

import numpy as np

from ..datums import FRONT, LENGTH

# Full 842 x 992 scan. Row, final hood pixel, first roof, final roof, first deck.
# Median line selection is avoided. Each row uses a three-row mean of RGB,
# R-G > 85 and R-B > 51. Ignore short isolated red details in the cabin.
MARKS = (
    (125, 250, 346, 487, 594),
    (119, 250, 346, 487, 593),
    (112, 250, 346, 487, 593),
    (105, 251, 347, 487, 592),
    (98, 251, 347, 487, 592),
    (91, 252, 348, 487, 591),
    (84, 253, 349, 487, 589),
    (77, 254, 350, 487, 588),
    (70, 256, 352, 487, 586),
    (63, 257, 352, 487, 584),
    (56, 259, 353, 487, 580),
)
EDGES = (("hood", 1), ("quarterRoof", -1), ("quarterRoof", 1), ("decklid", -1))
NOSE_PX, TAIL_PX = 103.0, 684.5
MIDDLE_PX, SIDE_PX = 127.5, 18.5
PX_LENGTH = LENGTH / (TAIL_PX - NOSE_PX)
PX_WIDTH = (1845 / 2) / (MIDDLE_PX - SIDE_PX)


def records():
    return [
        dict(row=row, x=(MIDDLE_PX - row) * PX_WIDTH, pixels=marks, hits=[None] * 4) for row, *marks in MARKS
    ]


def observe(records, name, index, p, t):
    """Find extremes at each lateral station directly on original triangle edges."""
    features = [(k, d) for k, (part, d) in enumerate(EDGES) if name == part]
    if not features:
        return
    a, b = t.ravel(), t[:, [1, 2, 0]].ravel()
    for record in records:
        x = record["x"]
        sel = p[:, 0] > x
        crossing = np.flatnonzero(sel[a] != sel[b])
        i, j = a[crossing], b[crossing]
        weight = (x - p[i, 0]) / (p[j, 0] - p[i, 0])
        cuts = p[i] + weight[:, None] * (p[j] - p[i])
        # The quarter panel continues aft beside the trunk. Restrict to the
        # upper roof panel. The actual selected endpoints must be above the gate.
        high = np.flatnonzero(cuts[:, 2] > (850 if name == "quarterRoof" else 420))
        if not len(high):
            continue
        for k, direction in features:
            hit = high[np.argmax(direction * cuts[high, 1])]
            model = cuts[hit, 1] + FRONT
            previous = record["hits"][k]
            if previous and direction * (previous["model"] - model) >= 0:
                continue
            drawing = (record["pixels"][k] + direction * 0.5 - NOSE_PX) * PX_LENGTH
            record["hits"][k] = dict(
                model=model,
                drawing=drawing,
                delta=model - drawing,
                point=cuts[hit].tolist(),
                entry=index,
                face=int(crossing[hit] // 3),
            )


def finish(records):
    for record in records:
        if not all(record["hits"]):
            raise ValueError("Incomplete plan readings")
        for edge, hit in enumerate(record["hits"]):
            floor = 850 if EDGES[edge][0] == "quarterRoof" else 420
            if abs(hit["point"][0] - record["x"]) > 1e-8 or hit["point"][2] < floor + 25:
                raise ValueError("Roof or panel end clipped by plan gate")
    return dict(
        source="US 1997 brochure, 842 x 992 scan, page 13",
        units="mm",
        convention="Illustration scaled to nominal manual length and width. Model stations aft of nominal nose. Positive differences are aft.",
        caution="Stylized cutaway. Unknown perspective, paint boundaries and illustration accuracy. No dimensional or fit inference.",
        pixels=dict(nose=NOSE_PX, tail=TAIL_PX, center=MIDDLE_PX, side=SIDE_PX),
        millimetersPerPixel=[PX_LENGTH, PX_WIDTH],
        edges=["Hood rear", "Roof front", "Roof rear", "Trunk front"],
        rows=records,
    )
