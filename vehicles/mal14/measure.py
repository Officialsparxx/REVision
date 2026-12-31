"""Check C and D on panel boundaries in the assembled, native frame.

CVS guide p.17, figures 20–21. The Canadian group and the definition of
each contour are imperfect references for the US daylight opening. Report
a comparison, never constrain the glass by these results.
"""

import numpy as np

from .applications import CVS


def boundary(points, faces):
    edges = np.stack((faces, np.roll(faces, 1, axis=1)), axis=-1).reshape(-1, 2)
    keys, counts = np.unique(np.sort(edges, axis=1), return_counts=True, axis=0)
    return points[keys[counts == 1]][:, :, 1:]


def crossing(edges, y):
    y0, z0 = edges[:, 0].T
    y1, z1 = edges[:, 1].T
    use = (y0 != y1) & (np.minimum(y0, y1) <= y) & (np.maximum(y0, y1) >= y)
    return z0[use] + (z1 - z0)[use] * ((y - y0)[use] / (y1 - y0)[use])


def span_at(edges, y):
    z = crossing(edges, y)
    return float(np.ptp(z)), float(y), float(np.min(z))


def heights(rows):
    panes = ("frontPane", "rearPane", "quarterPane")
    parts = {e["part"]: (p, f) for e, p, f in rows if e["part"].endswith(".L")}
    # Between successive boundary vertices each vertical span is linear.
    # The exterior daylight openings have no inner loops. The largest
    # upper-to-lower span occurs at a vertex of one of the three panes.
    maximum = []
    for key in panes:
        edges = boundary(*parts[key + ".L"])
        maximum.append((*max(span_at(edges, y) for y in np.unique(edges[:, :, 0])), key))
    c, y, bottom, key = max(maximum)
    d = bottom - crossing(boundary(*parts["rocker.skin.L"]), y).min()
    return c, d, y, key


def compare(rows):
    c, d, y, pane = heights(rows)
    return {
        "basis": "CVS guide p. 17, 2014 record 178. Canadian LS/LT/LTZ only. Compare front, rear and quarter pane boundary spans. Use the lowest point on the outer rocker polygon at the same station. Edge trim and regulator travel excluded.",
        "scope": "Left side of the common shell. Application transfer and edge interpretation unresolved.",
        "maximumOn": pane,
        "aftOfFrontAxleMM": round(y, 2),
        "values": [
            dict(
                id=k,
                sourceCM=CVS[k],
                surfaceMM=round(float(z), 2),
                differenceMM=round(float(z) - 10 * CVS[k], 2),
            )
            for k, z in (("C", c), ("D", d))
        ],
        "outcome": "unresolved",
    }
