"""Cross-section checks at nominal stations in the authored millimetre frame.

Intersect source triangles. A nearby vertex or an overall bounding box is not
a section. Keep the provisional occupant bands separate from independent checks.
"""

import numpy as np


def traces(p, t, axis, station):
    """Return closed line segments of a triangle surface in a cutting plane.

    A coplanar triangle contributes its three edges. A tangent at one corner
    contributes a zero-length segment, since it can set a local extremum.
    """
    d = p[:, axis] - station
    signed = d[t]
    use = (signed.min(axis=1) <= 0) & (signed.max(axis=1) >= 0)
    if not use.any():
        return np.empty((0, 2, 3))
    q, s = p[t[use]], signed[use]
    coplanar = (s == 0).all(axis=1)
    lines = [q[coplanar][:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2, 3)]
    # Start from the extreme single vertex on one side. The other two may lie in the plane.
    q, s = q[~coplanar], s[~coplanar]
    one_positive = (s > 0).sum(axis=1) == 1
    one_negative = (s < 0).sum(axis=1) == 1
    base = np.where(one_positive, s.argmax(axis=1),
                    np.where(one_negative, s.argmin(axis=1), np.abs(s).argmin(axis=1)))
    i = np.arange(len(s))
    u, v = (base[:, None] + [1, 2]) % 3, i[:, None]
    a, b = s[i, base, None], s[v, u]
    f = a / (a - b)
    p0 = q[i, base, None, :]
    lines.append(p0 + f[..., None] * (q[v, u] - p0))
    return np.concatenate(lines)


def in_band(lines, axis, low, high):
    """Clip the section to a closed height interval; retain endpoints on its limits."""
    if low > high:
        raise ValueError("Inverted section band")
    z = lines[..., axis]
    part = lines[(z.max(axis=1) >= low) & (z.min(axis=1) <= high)]
    a, b = part[:, 0], part[:, 1]
    d = b[:, axis] - a[:, axis]
    out = []
    for endpoint in (a, b):
        excess = np.clip(endpoint[:, axis], low, high) - endpoint[:, axis]
        t = np.divide(excess, d, where=d != 0, out=np.zeros_like(d))
        out.append(endpoint + t[:, None] * (b - a))
    return np.vstack(out)


def trim_room(parts, rear=False):
    """Minimum left and right distances to center in the indicated height band.

    Only applicable to these symmetric panels. Exclude the belt and the
    unrelated sill and floor meshes. These checks exercise the construction.
    """
    from .cabin import C, seating
    from .shape import glass

    _, y, z = seating(rear)
    belt = glass()[0](y)[2]
    panels = "quarterTrim" if rear else "doorCard"
    row = "rear" if rear else "front"
    results = {}
    for name, low, high in [
        ("Hip", z - C["hipBelow"], z + C["hipAbove"]),
        ("Shoulder", z + C["shoulderLow"], z + C["shoulderHigh"] if rear else belt),
    ]:
        spans = []
        for letter, sign in [("L", 1), ("R", -1)]:
            hits = []
            for key, mesh in parts.items():
                if key.startswith(f"{letter}.{panels}."):
                    section = traces(mesh.p, mesh.t, 1, y)
                    points = in_band(section, 2, low, high)
                    if len(points):
                        hits.append(min(sign * points[:, 0]))
            if not hits or min(hits) <= 0:
                raise ValueError(f"Missing or crossed {letter} {row} {name} trim section")
            spans.append(float(min(hits)))
        if abs(spans[0] - spans[1]) > 1e-6:
            raise ValueError("Re-evaluate trim minimum on asymmetric faces")
        target = C[row + name]
        results[row + name] = {
            "station_mm": float(y), "band_mm": [float(low), float(high)], "width_mm": sum(spans),
            "nominal_mm": target, "drawingDifference_mm": sum(spans) - target,
            "basis": "Construction using earlier GM definitions. Not independent validation.",
        }
    return results
