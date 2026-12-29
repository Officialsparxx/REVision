"""Cut the outer surface into panels and add glass, lamps and trim.

Every outline is a control curve in the view where it is drawn. A region from
an end view is limited to that end of the car. Left parts are modelled and
mirrored. Hidden structure is a dark backing, not a measured inner panel.
"""

import numpy as np
import shapely as sh

from . import wheels
from .datums import TAIL
from .mesh import Mesh, clip, faceted_normals, grid, join, returns, skin, split, subdivide
from .shape import Field, cast, curve, hood_edge, monotone, normals, side_width, tail

# Linear colour, metalness, roughness. Viewer material names are reused.
PALETTE = {
    "paint": [[0.337, 0.015, 0.035], 0.54, 0.235],
    "solar": [[0.012, 0.031, 0.042], 0.3, 0.178],
    "outerlens": [[0.80, 0.84, 0.86], 0.0, 0.12],
    "candy": [[0.42, 0.006, 0.010], 0.05, 0.16],
    "citrine": [[0.74, 0.146, 0.004], 0.05, 0.2],
    "chrome": [[0.72, 0.74, 0.76], 0.95, 0.183],
    "alloy": [[0.56, 0.58, 0.60], 0.82, 0.29],
    "steel": [[0.20, 0.21, 0.22], 0.7, 0.45],
    "cast": [[0.33, 0.33, 0.33], 0.75, 0.42],
    "tire": [[0.021, 0.024, 0.027], 0.0, 0.86],
    "trim": [[0.016, 0.017, 0.019], 0.05, 0.55],
    "liner": [[0.009, 0.012, 0.015], 0.0, 0.95],
    "white": [[0.75, 0.75, 0.72], 0.0, 0.5],
}


# Estimated relief of the body-side moulding and bumper grooves.
MOLDING, GROOVE = 9.0, 5.0


def poly(points):
    p = sh.make_valid(sh.Polygon(points))
    return max(p.geoms, key=lambda g: g.area) if p.geom_type != "Polygon" else p


def soft(p, r):
    return p.buffer(-r).buffer(2 * r).buffer(-r)


def bumper_grooves(end):
    """Twin grooves drawn on both bumper corners, as capsule distances."""
    rows = [(122.0, 122.0), (154.0, 154.0)] if not end else [(238.0, 270.0), (268.0, 302.0)]

    def one(low, high):
        def distance(p):
            z = np.interp(p[:, 1], [3290, 3890], [low, high]) if end else low
            along = np.minimum(p[:, 0] - 352, -417 - p[:, 1]) if not end else np.minimum(p[:, 0] - 446, p[:, 1] - 3292)
            # Round the ends by the half height of the groove.
            across = np.abs(p[:, 2] - z)
            return 7.5 - np.hypot(across, np.maximum(7.5 - along, 0))

        return distance

    return [one(*r) for r in rows]


class Region:
    """Signed distance in one view. Positive inside."""

    def __init__(self, polygon, view, where=None):
        self.field, self.view, self.where = Field(polygon, pad=90, step=3.0), view, where

    def __call__(self, p):
        u = p[:, 1] if self.view == "side" else np.abs(p[:, 0])
        v = p[:, 1] if self.view == "top" else p[:, 2]
        d = self.field(u, v)
        return np.minimum(d, self.where(p)) if self.where else d


def both(a, b):
    return lambda p: np.minimum(a(p), b(p))


ahead = lambda p: -250 - p[:, 1]  # noqa: E731
behind = lambda p: p[:, 1] - 3150  # noqa: E731
outboard = lambda p: p[:, 0] - 430  # noqa: E731


def lower_outline():
    p = curve("side", "lower")
    start = np.argmin(np.hypot(p[:, 0] + 978, p[:, 1] + 56))
    return poly(np.vstack([[[-1400, p[start, 1]]], p[start:], [[4200, p[-1, 1]], [4200, 1500], [-1400, 1500]]]))


def side_regions():
    frame, doors = curve("side", "doorframe"), curve("side", "doors")
    opening = soft(sh.union_all([poly(frame).buffer(6), poly(doors).buffer(6)]).buffer(-6), 12)
    glass = poly(curve("side", "glass"))
    a, b, c, d = (curve("side", k) for k in ("front_glass_rear", "rear_glass_front", "rear_glass_back", "quarter_front"))

    def extend(line):
        line = line[np.argsort(line[:, 1])]
        v = (line[1] - line[0]) / (line[1, 1] - line[0, 1])
        return np.array([line[0] - 700 * v, line[1] + 700 * v])

    def between(left, right):
        lo = [[-2000, -500], [-2000, 2000]] if left is None else extend(left)
        hi = [[6000, 2000], [6000, -500]] if right is None else extend(right)[::-1]
        return sh.Polygon(np.vstack([lo, hi]))

    # The mirror mount fills the leading corner. The glass starts behind it.
    sail = sh.box(0, 0, 886, 1200)
    lead = poly(np.vstack([curve("side", "front_glass_top"), a[[np.argmin(a[:, 1])]], [[860, 608], [776, 640]]]))
    panes = {
        "front": soft(lead.difference(sail), 14),
        "rear": soft(glass.intersection(between(b, c)), 14),
        "quarter": soft(glass.intersection(between(d, None)), 14),
    }
    return opening, panes


def screen(end):
    """Windshield or backlight outline in its end view."""
    if end:
        p = curve("rear", "backlight")
        return soft(poly(p), 25)
    edge = monotone(np.abs(curve("front", "greenhouse")[:14])[:, ::-1])
    z = np.linspace(612, 1016, 30)
    x = edge(z) - np.interp(z, [612, 1016], [64, 52])
    top = np.array([[x[-1] * k, 1016 + 12 * (1 - k * k)] for k in np.linspace(1, -1, 15)])
    return soft(sh.Polygon(np.vstack([np.c_[x, z], top, np.c_[-x, z][::-1]])), 28)


def tube(path, radius, n=14):
    path = np.array(path, dtype=float)
    t = np.gradient(path, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    ref = np.where(np.abs(t[:, 2:]) > 0.9, [[1.0, 0, 0]], [[0, 0, 1.0]])
    u = np.cross(t, ref)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(t, u)
    a = np.arange(n) * 2 * np.pi / n
    r = np.broadcast_to(radius, len(path))[:, None, None]
    return wheels.orient(outward(grid(path[:, None] + r * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None]), closed=True), path, n + 1))


def outward(m, path, n):
    c = np.repeat(path, n, axis=0)
    if ((m.p - c) * m.n).sum() < 0:
        m = Mesh(m.p, -m.n, m.t)
    return m


def pocket(region, axis, depth, floor, inset=1.0):
    """Walls and floor of an opening, seen along the view axis."""
    ring = sh.get_coordinates(sh.segmentize(region.exterior, 7))[:-1]
    start = lift(ring, axis)
    back = start.copy()
    sign = 1 if axis == "front" else -1
    level = (start[:, 1].max() if sign > 0 else start[:, 1].min()) + sign * depth
    back[:, 1] = level
    walls = wheels.orient(grid(np.stack([start, back]), closed=True))
    xy, t = wheels.triangulate(region.buffer(-0.01), 14)
    base = np.c_[xy[:, 0], np.full(len(xy), level), xy[:, 1]]
    n = np.tile([0.0, -sign, 0.0], (len(base), 1))
    yield walls
    yield wheels.orient(Mesh(base, n, t))


def lift(points, view):
    q = np.zeros((len(points), 3))
    if view == "side":
        q[:, 1:] = points
        return cast(q, 0, 1)
    q[:, 0], q[:, 2] = np.asarray(points).T
    return cast(q, 1, -1 if view == "front" else 1)


def strip(line, view, width, stand=1.0):
    """Flat ribbon following the surface, used for seals and wiper blades."""
    line = np.asarray(line)
    d = np.gradient(line, axis=0)
    d = np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1, keepdims=True)
    rows = []
    for k in (-0.5, 0, 0.5):
        p = lift(line + d * k * width, view)
        rows.append(p + normals(p) * (stand + (0.8 if k == 0 else 0)))
    m = grid(np.stack(rows))
    n = normals(m.p)
    return wheels.orient(Mesh(m.p, n, m.t))


def reflector(centre, radius, depth, axis):
    """Parabolic bowl opening along the given direction."""
    r = np.linspace(0.02, 1, 14)
    a = np.linspace(0, 2 * np.pi, 41)[:-1]
    axis = np.array(axis, dtype=float) / np.linalg.norm(axis)
    u = np.cross(axis, [0, 0, 1.0])
    u /= np.linalg.norm(u)
    v = np.cross(u, axis)
    c = np.array(centre, dtype=float)
    rows = c + (axis * (depth * (r**2 - 1))[:, None])[:, None] + radius * r[:, None, None] * (
        np.cos(a)[None, :, None] * u + np.sin(a)[None, :, None] * v
    )
    m = grid(rows, closed=True)
    if (m.n * (c - m.p)).sum() < 0:
        m = Mesh(m.p, -m.n, m.t)
    return wheels.orient(m)


def build(step=15.0):
    """Yield (group, material, mesh, mirrored)."""
    rest = clip(skin(step), Region(lower_outline(), "side"))
    # Arches and rocker roll inward. Other edges are cut later.
    cut_edge = returns(rest, direction=np.array([-26.0, 0, 0]), keep=lambda m: (m[:, 0] > 500) & (m[:, 2] < 420) & (m[:, 1] > -440) & (m[:, 1] < 3240))
    inner = clip(skin(45.0), Region(lower_outline(), "side"))
    parts = []

    def add(name, mat, mesh, mirror=True):
        if len(mesh.t):
            parts.append((name, mat, mesh, mirror))

    def panel(name, mesh, depth=13.0):
        add(name, "paint", mesh)
        add(name, "paint", returns(mesh, depth, keep=lambda m: (m[:, 0] > 1.0) & (m[:, 2] < 560)))
        add(name, "trim", returns(mesh, depth, keep=lambda m: (m[:, 0] > 1.0) & (m[:, 2] >= 560)))

    def grooved(name, mesh, end):
        for distance in bumper_grooves(end):
            low, mesh = split(mesh, distance, 0.0)
            add(name, "paint", low.moved(-GROOVE))
            add(name, "paint", returns(low, GROOVE))
        return mesh

    add("rocker", "paint", cut_edge)
    opening, panes = side_regions()

    # Glass sits slightly below a black ceramic border and seal.
    for name, end in (("windshield", 0), ("backlight", 1)):
        outline = screen(end)
        zone = (lambda p: 1500 - p[:, 1]) if not end else (lambda p: p[:, 1] - 2000)
        pane, rest = split(rest, Region(outline, "rear" if end else "front", both(zone, lambda p: p[:, 2] - 560)), 3.0)
        clear, border = split(pane, Region(outline.buffer(-26), "rear" if end else "front"), 0.0)
        add(name, "solar", clear.moved(-3.0))
        add(name, "trim", border.moved(-2.6))
        add(name, "trim", returns(pane, 10.0, keep=lambda m: m[:, 0] > 1.0))

    door, rest = split(rest, Region(opening, "side", outboard), 5.0)
    whole = sh.union_all(list(panes.values()))
    frame = whole.buffer(34).buffer(-19)
    surround, door = split(door, Region(frame, "side"), 1.5)
    for name, shape in panes.items():
        pane, surround = split(surround, Region(shape, "side"), 1.0)
        add("glass." + name, "solar", pane.moved(-5.0))
        add("glass." + name, "trim", returns(pane, 8.0))
    add("doorTrim", "trim", surround.moved(-1.5))

    b = curve("side", "bpillar")
    split_line = monotone(np.vstack([b[:, ::-1], [[-200, 1602], [1100, 1668]]]))
    front, rear = split(door, lambda p: split_line(p[:, 2]) - p[:, 1], 5.0)

    molding = Region(soft(poly(curve("side", "molding_front")).buffer(2), 4), "side", outboard)

    fuel = poly(curve("side", "fuel_door"))
    lid, rest = split(rest, Region(soft(fuel, 25), "side", outboard), 3.0)
    panel("fuelDoor", lid, 8.0)

    for name, m in (("doorFront", front), ("doorRear", rear)):
        key = "handle_front" if name == "doorFront" else "handle_rear"
        grip = poly(curve("side", key))
        cup, m = split(m, Region(grip, "side", outboard), 0.5)
        raised, m = split(m, molding, 0.0)
        add(name, "paint", raised.moved(MOLDING))
        add(name, "paint", returns(raised.moved(MOLDING), MOLDING + 1))
        panel(name, m)
        d = Region(grip, "side")(cup.p)
        bowl = Mesh(cup.p - cup.n * (17 * np.clip(d / 20, 0, 1) ** 0.5)[:, None], cup.n, cup.t)
        add(name, "paint", bowl)
        (y0, z0), (y1, z1) = grip.bounds[:2], grip.bounds[2:]
        y = np.linspace(y0 + 12, y1 - 16, 24)
        z = np.linspace(0.62, 0.66, 24) * (z1 - z0) + z0
        bar = lift(np.c_[y, z], "side")
        bar[:, 0] += 3 - 9 * np.abs(np.linspace(-1, 1, 24)) ** 6
        add(name, "paint", tube(bar, 10.5 - 4 * np.abs(np.linspace(-1, 1, 24)) ** 8))

    # Hood. The seam comes from the front view and its height in the side view.
    front_z = 334.0
    nose_line = monotone(np.c_[np.linspace(0, 600, 30), lift(np.c_[np.linspace(0, 600, 30), np.full(30, front_z)], "front")[:, 1]])
    hood = lambda p: np.minimum(np.minimum(hood_edge(p[:, 1]) - p[:, 0], (p[:, 1] - nose_line(p[:, 0])) * 0.55), np.minimum(700 - p[:, 1], p[:, 2] - 300))  # noqa: E731
    lamp_front = sh.union_all([poly(curve("front", "lamp_outer")).buffer(3), poly(curve("front", "lamp_inner")).buffer(3)]).buffer(-3)
    lamp_front = soft(sh.union_all([lamp_front, sh.box(760, lamp_front.bounds[1] + 22, 1200, lamp_front.bounds[3] - 12)]), 9)
    lamp_side = poly(curve("side", "headlamp"))
    lamp_side = soft(sh.union_all([lamp_side, sh.box(-1300, 200, -760, 400)]), 9)
    lamp = both(Region(lamp_front, "front", ahead), Region(lamp_side, "side"))
    lens, rest = split(rest, lamp, 4.0)
    cover, rest = split(rest, hood, 5.0)
    # The cowl opening is black below the rear edge of the hood.
    cover, cowl = split(cover, lambda p: 292 + 105 * (p[:, 0] / 600) ** 2 - p[:, 1], 3.0)
    panel("hood", cover)
    add("cowl", "trim", cowl.moved(-9.0))

    add("headlamp", "outerlens", lens)
    add("headlamp", "trim", returns(lens, 26.0))
    turn, main = split(lens, lambda p: p[:, 0] - 705, 7.0)
    # Two reflector bowls are pressed into one bright floor behind the clear lens.
    floor_mesh = subdivide(main, 2)
    depth = np.full(len(floor_mesh.p), 34.0)
    bowls = [(503.0, 288.0, 53.0), (622.0, 296.0, 56.0)]
    for x, z, r in bowls:
        q = np.hypot(floor_mesh.p[:, 0] - x, floor_mesh.p[:, 2] - z) / r
        depth = np.maximum(depth, np.where(q < 1, 34 + 46 * (1 - q**2), 0))
    lamp_floor = faceted_normals(Mesh(floor_mesh.p + np.c_[-0.15 * depth, depth, 0 * depth], floor_mesh.n, floor_mesh.t))
    add("headlamp", "chrome", lamp_floor)
    add("headlamp", "trim", returns(main, direction=np.array([-5.0, 34.0, 0])))
    add("headlamp", "citrine", Mesh(turn.p + [-6.0, 30.0, 0], turn.n, turn.t))
    add("headlamp", "steel", Mesh(turn.p + [-9.0, 42.0, 0], turn.n, turn.t))
    add("headlamp", "trim", returns(turn, direction=np.array([-9.0, 42.0, 0])))
    for x, z, _ in bowls:
        c = lift(np.array([[x, z]]), "front")[0] + [-10, 76, 0]
        add("headlamp", "white", tube([c, c + [0, -26, 0], c + [0, -32, 0], c + [0, -34, 0]], [8, 8, 5, 0.5]))

    # Front fascia openings.
    port = soft(poly(curve("front", "grille")), 5)
    fog = poly(curve("front", "fog"))
    intake = poly(curve("front", "intake_port"))
    openings = [("grille", port, 62.0), ("fog", fog, 70.0)]
    for name, shape, depth in openings:
        _, rest = split(rest, Region(shape, "front", ahead), 0.2)
        for k, m in enumerate(pocket(shape, "front", depth, "trim")):
            add(name, "trim" if k == 0 else "liner", m)
    # The painted edge rises across the centre. Black trim and two ports sit below.
    centre = sh.Polygon([(-50, -4), (478, -4), (528, -30), (600, -128), (640, -168), (640, -500), (-50, -500)])
    dam, rest = split(rest, Region(soft(centre, 8), "front", ahead), 0.5)
    throat, dam = split(dam, Region(soft(intake, 6), "front"), 0.2)
    add("intake", "trim", dam.moved(-16.0))
    add("intake", "trim", returns(dam, 24.0))
    add("intake", "liner", throat.moved(-70.0))
    for z in np.linspace(port.bounds[1], port.bounds[3], 9)[1:-1]:
        line = sh.LineString([(0, z), (400, z)]).intersection(port.buffer(-1))
        x = np.linspace(line.bounds[0], line.bounds[2], 16)
        add("grille", "steel", tube(lift(np.c_[x, np.full(16, z)], "front") + [0, 26, 0], 3.2, 8))
    for x in np.linspace(port.bounds[0], port.bounds[2], 15)[1:-1]:
        line = sh.LineString([(x, 0), (x, 500)]).intersection(port.buffer(-1))
        z = np.linspace(line.bounds[1], line.bounds[3], 8)
        add("grille", "steel", tube(lift(np.c_[np.full(8, x), z], "front") + [0, 30, 0], 2.4, 8))
    for z in np.linspace(intake.bounds[1], intake.bounds[3], 5)[1:-1]:
        line = sh.LineString([(0, z), (700, z)]).intersection(intake.buffer(-1))
        x = np.linspace(line.bounds[0], line.bounds[2], 24)
        add("intake", "trim", tube(lift(np.c_[x, np.full(24, z)], "front") + [0, 34, 0], 4.5, 8))
    cx, cz = fog.centroid.coords[0]
    c = lift(np.array([[cx, cz]]), "front")[0]
    facing = np.array([0.12, -1.0, 0.0])
    add("fog", "chrome", reflector(c + [0, 34, 0], 55.0, 34.0, facing))
    dome = reflector(c + [0, 34, 0], 56.0, -10.0, facing)
    add("fog", "outerlens", dome)
    add("fog", "trim", tube([c + [0, 34, 0] + 57 * np.array([np.cos(a), 0.12 * np.cos(a), np.sin(a)]) for a in np.linspace(0, 2 * np.pi, 49)], 4.0, 10))

    # Tail lamps: drawn rear outline inboard, drawn side outline on the corner.
    lens_rear = poly(curve("rear", "lamp"))
    lens_rear = soft(sh.union_all([lens_rear, sh.box(640, lens_rear.bounds[1], 1200, lens_rear.bounds[3] + 14)]), 9)
    side = np.vstack([curve("side", "taillamp"), [[4100, 660], [4100, 437]]])
    # Keep the lens on the flat face, just above the drawn fascia seam.
    lens_side = soft(poly(side).intersection(sh.box(3000, 450, 4200, 700)), 9)
    lens, rest = split(rest, both(Region(lens_rear, "rear", behind), Region(lens_side, "side")), 4.0)
    dark, bright, rest_of_lens = [], [], lens
    for z in np.linspace(470, 604, 5):
        below, above = split(rest_of_lens, lambda p, z=z: z - 2.4 - p[:, 2], 0.0)
        line, rest_of_lens = split(above, lambda p, z=z: z + 2.4 - p[:, 2], 0.0)
        bright.append(below)
        dark.append(line)
    dark, red = join(dark), join([*bright, rest_of_lens])
    reverse = both(Region(sh.box(500, 472.4, 640, 501.1), "rear"), lambda p: p[:, 1] - 3500)
    white, red = split(red, reverse, 1.0)
    add("taillamp", "candy", red)
    add("taillamp", "outerlens", white)
    add("taillamp", "trim", dark.moved(-2.5))
    add("taillamp", "trim", returns(lens, 26.0))
    add("taillamp", "steel", lens.moved(-30.0))

    # Decklid. It wraps over the tail and drops between the lamps.
    face = sh.Polygon([(-20, 408), (346, 408), (378, 428), (384, 490), (440, 570), (520, 616), (612, 644), (650, 668), (664, 720), (664, 900), (-20, 900)])
    trunk = Region(soft(face, 10), "rear", lambda p: np.minimum(p[:, 1] - 3104 + 95 * (p[:, 0] / 650) ** 2, 40.0))
    boot, rest = split(rest, both(trunk, lambda p: p[:, 1] - 2900), 5.0)

    plate = sh.box(*poly(curve("rear", "plate")).bounds).buffer(-12).buffer(12)
    _, rest = split(rest, Region(plate, "rear", behind), 0.2)
    for k, m in enumerate(pocket(plate, "rear", 22.0, "trim")):
        add("plate", "trim", m)

    # Fascia seams follow the drawn side lines below each lamp.
    seam = curve("side", "fascia_front")
    seam = monotone(np.vstack([[[-1200, 322], [-560, 321]], seam]))
    nosepiece = lambda p: np.minimum(-215 - p[:, 1], np.maximum(seam(p[:, 1]) - p[:, 2], np.minimum(440 - p[:, 0], 338 - p[:, 2])))  # noqa: E731
    fascia, rest = split(rest, nosepiece, 4.0)
    fascia = grooved("fasciaFront", fascia, 0)
    panel("fasciaFront", fascia)
    seam_r = curve("side", "fascia_rear")
    seam_r = monotone(np.vstack([[[2700, 367]], seam_r, [[3600, 446], [4000, 446]]]))
    bumper = lambda p: np.minimum(p[:, 1] - 2960, seam_r(p[:, 1]) - p[:, 2])  # noqa: E731
    fascia, rest = split(rest, bumper, 4.0)
    outlet = poly(curve("rear", "outlet")).buffer(14)
    # Only the skin above the tailpipe is notched. The outlet hangs below it.
    notch = sh.union_all([outlet, sh.box(outlet.bounds[0], -400, outlet.bounds[2], outlet.centroid.y)])
    _, fascia = split(fascia, Region(soft(notch, 10), "rear", behind), 0.2)
    fascia = grooved("fasciaRear", fascia, 1)
    panel("fasciaRear", fascia)

    panel("decklid", boot)
    fender, rest = split(rest, lambda p: np.minimum(np.minimum(660 - p[:, 1], 640 - p[:, 2] + 0 * p[:, 0]), p[:, 2] + 45), 4.0)
    sill, rest = split(rest, lambda p: np.minimum(-45 - p[:, 2], 2700 - p[:, 1]), 4.0)
    panel("fender", fender)
    panel("rocker", sill)
    panel("quarterRoof", rest)
    # Trim-coloured inner faces hide the back of the paint through the glass.
    for m in (rest, front, rear):
        add("innerTrim", "trim", clip(m, lambda p: p[:, 2] - 570).moved(-14.0).flipped())

    # Dark backing makes the gaps and openings read as depth.
    shell = clip(inner, lambda p: 470 - p[:, 2])
    keep = lambda p: np.minimum(p[:, 1] - 440, 2380 - p[:, 1])  # noqa: E731
    add("backing", "liner", clip(shell, keep).moved(-34.0))
    for axle, x0 in ((0.0, 560.0), (2807.0, 560.0)):
        add("wheelhouse", "liner", wheelhouse(axle, x0))
    for m in floor():
        add("backing", "liner", m)

    parts.extend(exhaust(outlet))
    parts.extend(mirror())
    parts.extend(spoiler())
    parts.extend(wipers())
    for name, mat, m in wheels.build():
        add("wheels." + name, mat, m)
    return parts


def wheelhouse(axle, inner_x):
    p = curve("side", "lower")
    p = p[np.abs(p[:, 0] - axle) < 410]
    p = p[np.argsort(np.mod(np.arctan2(p[:, 1] + 60, p[:, 0] - axle) + np.pi / 2, 2 * np.pi))]
    p = p[p[:, 1] > -145]
    d = p - [axle, 0]
    outer = np.c_[np.interp(p[:, 0], [-600, 0, 2807, 3400], [860, 900, 900, 860]), p]
    out2 = np.c_[np.full(len(p), 780.0), [axle, 0] + d * 1.03]
    inn = np.c_[np.full(len(p), inner_x), [axle, 0] + d * 1.03]
    close = np.c_[np.full(len(p), inner_x - 1), [axle, 0] + d * 0.02]
    m = grid(np.stack([outer, out2, inn, inn - [1, 0, 0], close]))
    c = np.array([700, axle, 0.0])
    if ((c - m.p) * m.n).sum() < 0:
        m = Mesh(m.p, -m.n, m.t)
    return wheels.orient(m)


def floor():
    """Plain occlusion plates. They do not describe the underbody."""
    y = np.linspace(-560, 3560, 60)
    x = np.linspace(0, 1, 12)
    w = np.where(np.abs(y) < 440, 555, np.where(np.abs(y - 2807) < 440, 555, 840))
    w = np.where((y < -440) | (y > 3240), 600, w)
    z = np.interp(y, [-560, 420, 520, 2300, 2420, 3560], [-90, -90, -125, -125, -60, -60])
    yield grid(np.stack([np.stack([x * a, np.full(12, b), np.full(12, c)], -1) for a, b, c in zip(w, y, z)]), flip=True)
    # Belt-height cover below the glass. No cabin geometry is claimed.
    y = np.linspace(330, 3060, 60)
    w = side_width(y, np.full(60, 560.0)) - 60
    z = np.interp(y, [330, 600, 2600, 3060], [560, 575, 610, 660])
    yield grid(np.stack([np.stack([x * a, np.full(12, b), np.full(12, c)], -1) for a, b, c in zip(w, y, z)]))


def exhaust(outlet):
    shape = soft(poly(curve("rear", "outlet")), 14)
    ring = sh.get_coordinates(sh.segmentize(shape.exterior, 6))[:-1]
    c = np.array(shape.centroid.coords[0])
    end = float(tail(np.array([-60.0]))[0]) + 4
    rows = []
    for y, k in [(end - 190, 1.0), (end - 8, 1.0), (end - 1, 0.985), (end, 0.95), (end - 3, 0.915), (end - 160, 0.9)]:
        q = c + (ring - c) * k
        rows.append(np.c_[q[:, 0], np.full(len(q), y), q[:, 1]])
    m = grid(np.stack(rows), closed=True)
    if (m.n[: len(ring)] * (m.p[: len(ring)] - [c[0], end - 190, c[1]])).sum() < 0:
        m = Mesh(m.p, -m.n, m.t)
    return [("exhaust", "chrome", wheels.orient(m), True)]


def mirror():
    """Painted housing from the front outline. Depth comes from the side view."""
    shape = soft(poly(curve("front", "mirror")), 10)
    cx, cz = 836.0, 662.0
    a = np.linspace(0, 2 * np.pi, 49)[:-1]
    far = 400.0
    radius = []
    for t in a:
        hit = sh.LineString([(cx, cz), (cx + far * np.cos(t), cz + far * np.sin(t))]).intersection(shape)
        radius.append(hit.length)
    radius = np.convolve(np.r_[radius[-2:], radius, radius[:2]], np.ones(5) / 5, "valid")
    rows = []
    for y, k in [(628, 0.02), (630, 0.28), (642, 0.56), (668, 0.80), (704, 0.94), (748, 1.0), (786, 1.0), (792, 0.98), (794, 0.94), (780, 0.90)]:
        rows.append(np.stack([cx - 10 * (1 - k) + k * radius * np.cos(a), np.full(48, float(y)), cz + k * radius * np.sin(a)], -1))
    m = grid(np.stack(rows), closed=True)
    if (m.n * (m.p - [cx, 720, cz])).sum() < 0:
        m = Mesh(m.p, -m.n, m.t)
    glass = np.stack([np.stack([cx + k * radius * np.cos(a), np.full(48, 782.0), cz + k * radius * np.sin(a)], -1) for k in (0.01, 0.5, 0.91)])
    g = grid(glass, closed=True)
    g = Mesh(g.p, np.tile([0, 1.0, 0], (len(g.p), 1)), g.t)
    foot = lift(np.array([[770.0, 640.0]]), "side")[0]
    arm = tube([foot + [-20, 0, 0], foot + [14, -4, 2], [780, 742, 632], [812, 738, 634]], [34, 30, 25, 22])
    return [("mirror", "paint", wheels.orient(m), True), ("mirror", "chrome", wheels.orient(g), True), ("mirror", "trim", arm, True)]


def spoiler():
    """Closed ducktail. The side view draws no gap between it and the lid.

    The rear view gives a full-height face to 436 mm that tapers to the tips.
    """
    outline = curve("side", "spoiler")
    tip = int(np.argmax(outline[:, 0]))
    crown = monotone(outline[: tip + 1])
    y0, y1 = outline[0, 0], outline[tip, 0]
    foot = outline[-1]
    t = np.linspace(0, 1, 22)
    y = y0 + (y1 - y0) * (1 - np.cos(np.pi * t)) / 2
    top = np.c_[y, crown(y)]
    rows = []
    for x in np.r_[np.linspace(0, 430, 24), np.linspace(442, 612, 24)]:
        e = np.clip((x - 430) / 184, 0, 1)
        low = np.interp(x, [0, 436, 615], [foot[1], foot[1], outline[tip, 1] + 6])
        s = np.linspace(0, 1, 9)[1:]
        # Rounded lip, rear face, then a hidden base inside the lid.
        rear = np.c_[outline[tip, 0] + (foot[0] - outline[tip, 0]) * s**0.8, outline[tip, 1] + (low - outline[tip, 1]) * s]
        base = np.c_[np.linspace(foot[0], y0 + 6, 10)[1:], np.linspace(low, outline[0, 1] - 14, 10)[1:]]
        ring = np.vstack([top, rear, base])
        k = np.sqrt(np.maximum(1 - e**5, 0.0009))
        c = np.array([3500.0, 700.0 - 8 * e])
        q = c + (ring - c) * [0.45 + 0.55 * k, k]
        rows.append(np.c_[np.full(len(q), x), q[:, 0] - 40 * (x / 600) ** 2, q[:, 1] - 10 * e**2])
    m = grid(np.stack(rows), closed=True)
    if (m.n * (m.p - [300, 3500, 688])).sum() < 0:
        m = Mesh(m.p, -m.n, m.t)
    return [("spoiler", "paint", wheels.orient(m), True)]


def wipers():
    out = []
    # Two parked blades, not mirror images.
    for x0, x1 in ((560.0, 20.0), (-60.0, -540.0)):
        x = np.linspace(x0, x1, 30)
        z = 640 + 26 * np.linspace(0, 1, 30)
        p = lift(np.c_[x, z], "front")
        out.append(("wipers", "trim", tube(p + normals(p) * 11, 5.0, 8), False))
        arm = np.linspace(p[0] + [30, -30, -25], p[13] + normals(p[13:14])[0] * 24, 12)
        out.append(("wipers", "trim", tube(arm, 6.5, 8), False))
    return out


def assembled(step=15.0):
    """Combine sides by group and material."""
    table = {}
    for name, mat, m, mirrored in build(step):
        table.setdefault((name, mat), []).extend([m, m.mirrored()] if mirrored else [m])
    return {key: join(rows) for key, rows in table.items()}


__all__ = ["PALETTE", "TAIL", "assembled", "build"]
