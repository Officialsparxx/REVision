"""One off-car 1344 universal joint or its loose ring. No internal bearing design."""

import argparse
import math
from pathlib import Path

from . import component, driveline


def joint(api, d):
    k = api.k
    end = d["sealStart"]
    # The four machined necks terminate at the visible seal, with no implied journal length.
    center = api.gp.turned([
        (0, -8.7), (9, -8.7), (11.4, -9.2), (13.7, -11.6),
        (14.8, -12.1), (16, -12.1), (17.1, -11.8), (18, -10.5),
        (18.7, -8.4), (19, -3), (19, 3), (18.7, 8.4), (18, 10.5),
        (17.1, 11.8), (16, 12.1), (14.8, 12.1), (13.7, 11.6),
        (11.4, 9.2), (9, 8.7), (0, 8.7),
    ])
    neck = api.gp.turned([
        (0, 12), (11.1, 12), (10.9, 14.9), (10.6, 16.2), (9.85, 17.8),
        (9.6, 19), (9.6, end - 0.25), (9.43, end), (0, end),
    ])
    cross = k.fuse(center, *(k.rotate(neck, axis, s * math.pi / 2)
                             for axis in (k.X, k.Y) for s in (-1, 1)))
    lands = [(k.step(k.ZERO, axis, s * 21), axis, 9.6) for axis in (k.X, k.Y) for s in (-1, 1)]
    yield "spider", cross, dict(bounds=(-end, -end, -12.1, end, end, 12.1), lands=lands)

    # Closed envelopes for the seal and cup. Share the station between them.
    low = d["capStart"]
    collar = api.gp.turned([
        (0, end), (10.2, end), (10.5, end + 0.28), (12.7, end + 0.28),
        (13.25, end + 0.46), (13.75, end + 0.92), (13.75, low - 0.56),
        (13.4, low - 0.25), (13.4, low), (0, low),
    ])
    yield "collar", collar, dict(bounds=(-13.75, -13.75, end, 13.75, 13.75, low))

    radius = d["cap"] / 2
    relief = d["grooveFloor"] / 2
    hi = d["outer"] / 2
    b = d["inner"] / 2
    a = b - d["groove"]
    if not low < a < b < hi:
        raise ValueError("Review cup and snap-ring references")
    cap = api.gp.turned([
        (0, low), (radius - 0.5, low), (radius, low + 0.5), (radius, a),
        (relief + 0.09, a), (relief, a + 0.09), (relief, b - 0.09), (relief + 0.09, b),
        (radius, b), (radius, hi - 0.74), (radius - 0.17, hi - 0.37),
        (radius - 0.6, hi), (radius - 1.28, hi), (radius - 1.47, hi - 0.16),
        (radius - 1.7, hi - 0.19), (0, hi - 0.19),
    ])
    lands = [((0, 0, z), k.Z, r) for z, r in (
        (a, radius), ((a + b) / 2, relief), (b, radius), (hi - 1, radius),
    )]
    yield "cup", cap, dict(bounds=(-radius, -radius, low, radius, radius, hi), lands=lands)


def clip(api, d):
    """Open C profile from the service photo. The ring is shown loose, free of preload."""
    r = d["ringOD"] / 2
    h = d["ringThick"] / 2
    inner = r - 2.55
    ring = api.gp.turned([
        (inner + 0.08, -h), (r - 0.08, -h), (r, -h + 0.08), (r, h - 0.08),
        (r - 0.08, h), (inner + 0.08, h), (inner, h - 0.08), (inner, -h + 0.08),
    ])
    half = math.radians(53)
    x, y = 2 * r, 2 * r * math.tan(half)
    k = api.k
    opening = k.prism(k.Z, -2 * h, 2 * h, [(0, 0), (x, -y), (x, y)])
    result = k.cut(ring, opening)
    yield "ring", result, dict(bounds=(-r, -r, -h, r * math.cos(half), r, h),
                               lands=[(k.ZERO, k.Z, inner), (k.ZERO, k.Z, r)])


def masters(api, group):
    yield from {"joint": joint, "clip": clip}[group](api, driveline.dimensions())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=driveline.GROUPS)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    print(component.save(args.out, args.group, driveline.metadata, masters))


if __name__ == "__main__":
    main()
