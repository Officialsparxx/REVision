"""Independently selectable skins, wheel returns, deck and engine cover."""

import numpy as np
import shapely as sh

from .applications import HUB, WB
from .form import (
    ARCH_H,
    ARCH_R,
    REAR_CORNER,
    F,
    R,
    base,
    center_cut,
    edge,
    front_cut,
    lid,
    rear_cut,
    sill,
)
from .geometry import bezier, ease, graph, mix, oval, span, xy, xyz
from .openings import CHIN, GRILLE, HEAD, INNER, OUTER, POD, REFLECTOR, STOP, UPPER, unroll

# Blank front and rear fascias follow the same openings as equipped cars.
FASCIA = bezier((F - 10, 1080), (-805, 1080), (-599, 820), (-485, 721), (-422, 670, -336, 612, -260, 558))
BOOT = bezier((R + 20, 758), (4057, 758), (3936, 758, 3896, 790, 3870, 883), (3841, 1056), (3821, 1145))
BUMPER = bezier(
    (R + 20, 758),
    (4057, 758),
    (3936, 758, 3896, 790, 3870, 883),
    (3550, 887),
    (3482, 876, 3446, 788, 3335, 778),
    (3045, 735),
    (2973, 726, 2936, 686, 2880, 633),
)
ROCKER = graph((314, 236), (531, 244), (1088, 256), (1560, 261), (2220, 275), (2485, 282))


def wheel_path(y, bottom=115):
    t = span(np.pi, 0, 260)
    a = span(bottom, HUB, 50)[:-1]
    return np.vstack(
        (xy(y - ARCH_R, a), xy(y + ARCH_R * np.cos(t), HUB + ARCH_H * np.sin(t)), xy(y + ARCH_R, a[::-1]))
    )


def sill_seam():
    y = span(342, 2412, 320)
    return xy(y, ROCKER(y))


def below(path):
    return sh.Polygon(np.vstack((path, [path[-1, 0], -80], [path[0, 0], -80])))


def side_masks():
    ys = np.unique(np.r_[span(F, R, 1520), F, R])
    body = sh.Polygon(np.vstack((xy(ys, edge(ys)), xy(ys, sill(ys))[::-1])))
    for station in (0, WB):
        body -= sh.Polygon(wheel_path(station))
    s = sill_seam()
    rocker = below(s)
    z = span(190, 1120, 236)
    a, b, c = (xy(g(z), z) for g in (front_cut, center_cut, rear_cut))
    front_door = sh.Polygon(np.vstack((a, b[::-1]))) - rocker
    back_door = sh.Polygon(np.vstack((b, c[::-1]))) - rocker
    tail = below(BUMPER)
    boot = sh.Polygon(np.vstack((BOOT, [R + 20, 1145])))
    # Keep hinge and latch geometry out of these surface studies.
    front = below(FASCIA)
    panels = {
        "nose": front,
        "rocker": rocker,
        "frontDoor": front_door,
        "rearDoor": back_door,
        "deck": boot,
        "tail": tail,
    }
    panels = {k: body.intersection(v) for k, v in panels.items()}
    free = body - sh.union_all(list(panels.values()))
    # Intersecting independently clipped doors can leave a roundoff sliver
    # at their common upper vertex. Reject any significant lost area.
    free = sh.union_all([v for v in sh.get_parts(free) if v.area > 1e-9])
    if abs(host_area := body.area - sum(p.area for p in panels.values()) - free.area) > 1e-5:
        raise ValueError(f"Check the door cuts ({host_area} square mm)")
    panels["fender"] = free.intersection(sh.box(F - 10, -100, 990, 1500))
    panels["quarter"] = free.intersection(sh.box(990, -100, R + 10, 1500))
    return body, panels


def joint(m, layer, name, path, half=False):
    p = base(*path.T, -0.75)
    m.bead(layer, name, "gap", p, 2.2, paired=not half)


def quarter_panels(m, region):
    """A flush, separable passenger-side surface. Size and reveal estimated."""
    m.sheet("quarter", "quarter.skin.L", "pearl", region, base, 4.15, paired=False)

    def passenger(y, z, depth=0):
        return base(y, z, depth) * [-1, 1, 1]

    def circle(radius):
        return oval(3055, 852, radius, radius, n=148)

    opening = sh.Polygon(circle(87.8))
    if not region.contains(opening):
        raise ValueError("Filler opening extends outside the rear quarter")
    m.sheet("quarter", "quarter.skin.R", "pearl", region - opening, passenger, 4.15, paired=False, flip=True)
    m.sheet(
        "fuelDoor", "fuel.lid.R", "pearl", sh.Polygon(circle(84.2)), passenger, 3.2, paired=False, flip=True
    )
    # Leave the recessed dark surround on the quarter. No hinge or tube.
    contour = np.stack([passenger(*circle(r).T, d) for r, d in ((84.2, 0), (83.5, -0.8), (83.35, -4.7))])
    m.grid("fuelDoor", "fuel.edge.R", "pearl", contour, loop=True, paired=False, flip=True)
    m.bead("quarter", "fuel.reveal.R", "gap", passenger(*circle(86).T, -2.1), 2.29, paired=False, closed=True)


def sides(m):
    host, panels = side_masks()
    slots = sh.union_all(
        [unroll(v) for v in (UPPER, GRILLE, CHIN, POD, HEAD)]
        + [unroll(v, True) for v in (STOP, INNER, OUTER, REFLECTOR)]
    )
    # Reveal ribbons are independent of the skins. Do not pull an entire
    # backing sheet along with a door on separation.
    for layer, p in panels.items():
        region = p - slots
        # A small buffer only on mating boundaries prevents occluding a
        # neighboring skin. Top edges and the bumper centre stay on datum.
        for other, shape in panels.items():
            if other != layer and region.distance(shape) < 1.45:
                region -= shape.buffer(1.45, quad_segs=2)
        region = sh.simplify(region, 0.021, preserve_topology=True)
        if layer == "quarter":
            quarter_panels(m, region)
            continue
        m.sheet(
            layer, layer + ".skin", "pearl", region, base, 3.55 if layer in ("nose", "tail", "deck") else 4.15
        )
    paths = [(front_cut, 245, 919), (center_cut, 263, 999), (rear_cut, 274, 1075)]
    for i, (func, lo, hi) in enumerate(paths):
        z = span(lo, hi, 194)
        joint(m, "reveals", "door.line" + str(i), xy(func(z), z))
    s = sill_seam()
    joint(m, "rocker", "rocker.joint", s[(s[:, 0] > 386) & (s[:, 0] < WB - 386)])
    # Exact clipping of decorative reveals stops them at recesses and arches.
    for name, line in (("fender", FASCIA), ("bumper", BUMPER), ("trunk", BOOT)):
        visible = sh.LineString(line).intersection(host) - slots
        for piece in sh.get_parts(visible):
            if piece.length > 2:
                joint(m, "reveals", name + ".line", sh.get_coordinates(sh.segmentize(piece, 3)))
    # Folded visual returns around the wheel cutouts. No wall thickness or
    # structural liner is claimed. The ellipses are separate from the tires.
    for k, axle in (("front", 0), ("rear", WB)):
        s, z = wheel_path(axle).T
        z = np.maximum(z, sill(s))
        mask = np.r_[True, (abs(np.diff(s)) + abs(np.diff(z))) > 1e-5]
        s, z = s[mask], z[mask]
        uv = np.stack([base(s, z, x) for x in (0, -2.5, -7, -18)])
        uv[1:, :, 2] -= np.array([0.9, 1.2, 0.4])[:, None]
        m.grid("fender" if k == "front" else "quarter", k + ".arch", "pearl", uv, outward=[1, 0, -1])
        depth = span(18, 310, 14)[:, None]
        cover = base(s[None], z[None] + (depth - 18) * 0.035, -depth)
        m.grid("liner", k + ".liner", "under", cover, [0, 0, -1])
        m.cap("liner", k + ".shadow", "under", cover[-1], [1, 0, 0])
    # The floor closes the view under the study only. It isn't an underbody.
    s = span(-816, 3736, 360)
    width = 533 + 195 * (ease((s - 395) / 15) * ease((WB - 394 - s) / 15))
    m.grid(
        "liner",
        "floor.shadow",
        "under",
        xyz(span(-1, 1, 16)[:, None] * width, s, 264 + 38 * ease((s - WB) / 625)),
        [0, 0, -1],
        paired=False,
    )


def lids(m):
    # An independent hood perimeter and the shorter raised trunk lip.
    # Keep assembly vertices unchanged when selecting or separating them.
    for aft in (False, True):
        layer, side = ("deck", "quarter") if aft else ("hood", "fender")
        u = span(0, 1, 191 if aft else 307)
        v = span(0, 1, 164 if aft else 292)[:, None]
        if aft:
            cut = (R - 3833) / (R - REAR_CORNER) + 0.009 * np.sin(np.pi * v) - 0.049 * v

            def start(a):
                return 0 * a
        else:
            cut = 0.782 + 0.145 * v - 0.012 * np.sin(v * np.pi)

            def start(a):
                return 0.143 - 0.025 * a**2 + 0.018 * np.exp(-(((a - 0.67) / 0.085) ** 2))

        # Joined across vehicle centre to avoid a light seam down the hood.
        q = (cut - 0.0021) * np.r_[-u[::-1], u[1:]]
        t = mix(start(abs(q)) + (0 if aft else 0.00135), 1.0, v)
        p = lid(aft, q, t)
        m.grid(layer, layer + ".crown", "pearl", p, [0, 0, 1], paired=False)
        q = mix(cut + 0.0021, 1, span(0, 1, 57))
        t = mix(start(q), 1, v)
        m.grid(side, side + ".ledge", "pearl", lid(aft, q, t), [0, 0, 1])
        y = cut.ravel()
        trim = lid(aft, y, mix(start(y), 1, v.ravel()))
        m.bead("reveals", layer + ".edge", "gap", trim - [0, 0, 1.1], 2.5)
        if not aft:
            q = np.r_[-u[::-1], u[1:]]
            v = span(0, 1, 62)[:, None]
            # A single painted bridge from grille to leading hood shut line.
            m.grid(
                "nose",
                "header",
                "pearl",
                lid(False, q, v * (start(abs(q)) - 0.00125)),
                [0, 0, 1],
                paired=False,
            )
            y = span(-0.782, 0.782, 288)
            m.bead(
                "reveals", "hood.front", "gap", lid(False, y, start(abs(y))) - [0, 0, 1.1], 2.45, paired=False
            )
        m.bead("reveals", layer + ".root", "seal", p[-1] - [0, 0, 1.6], 3.55, paired=False)


def sheet(m):
    sides(m)
    lids(m)
