"""Bumper openings, grille, fog lamps, handles, mirrors, spoiler, exhaust and backings.

Positions come from the photos and the side drawing. Wall depths, mesh pitch,
section shapes and everything behind an opening are visual estimates.
"""

import numpy as np
import shapely as sh
import shapely.affinity
from scipy.ndimage import gaussian_filter, map_coordinates, spline_filter

from .datums import WB
from .mesh import (
    BUILT,
    EMPTY,
    Mesh,
    clip,
    cut,
    grid,
    hem,
    join,
    net,
    oriented,
    outward,
    returns,
    shaded,
    split,
    tube,
    unit,
)
from .outline import Region, ahead, behind, fair, half, lattice, lift, outboard, poly, soft
from .shape import Field, _wall, check_grid, curve, hood_edge, normals, smax, smin, smooth, traced


class Soft(Field):
    """Blurred signed distance with smooth slopes, for free-form parts."""

    def __init__(self, polygon, blur=5.0, step=2.0, pad=60):
        super().__init__(polygon, pad, step)
        self.values = spline_filter(gaussian_filter(self.values, blur / step), order=3, mode="nearest")

    def __call__(self, u, v):
        at = np.stack([(u - self.origin[0]) / self.step, (v - self.origin[1]) / self.step])
        check_grid(at)
        return map_coordinates(self.values, at, order=3, mode="nearest", prefilter=False)


def upright(polygon, y, sign, step=6.0):
    """Flat face at one station, facing along sign times Y."""
    a, b, c, d = polygon.bounds
    x, z = (np.linspace(lo - 2, hi + 2, int((hi - lo) / step) + 3) for lo, hi in ((a, c), (b, d)))
    q = np.stack(np.meshgrid(x, z, indexing="ij"), axis=-1)
    m = grid(np.stack([q[..., 0], np.full(q.shape[:2], float(y)), q[..., 1]], axis=-1))
    n = np.tile([0.0, sign, 0.0], (len(m.p), 1))
    field = Field(polygon, 20, 1.5)
    return clip(oriented(Mesh(m.p, n, m.t)), lambda p: field(p[:, 0], p[:, 2]))


# ---- front bumper ---------------------------------------------------------------------


def mouth(kit, rest):
    """One wide opening with a bright lip and a dark edge below it.

    Both quarter photos show only about 20 mm below the lip, and the drawing agrees.
    """
    top = traced("intake")[::-1][:, [0, 2]]
    shape = soft(half(fair(np.vstack([top, [[602, -150], [606, -400]]]), False, blur=8)), 6)
    hole = Region(shape.buffer(5), "front", ahead)
    inside, rest = split(rest, hole, 0)
    kit.wide.append((hole, 5.0, 38.0, (0, 1, 0)))
    upper = clip(inside, lambda p: p[:, 2] + 124)
    kit.add("intake", "liner", Mesh(upper.p + [0, 135, 0], upper.n, upper.t))
    kit.add("intake", "liner", returns(upper, direction=np.array([0, 135.0, 0])))
    dam = clip(inside, lambda p: np.minimum(-116 - p[:, 2], p[:, 2] + 138)).moved(-10.0)
    kit.add("intake", "trim", dam)
    kit.add("intake", "trim", hem(dam, 26.0, 2.0))
    # The lip turns up into two small horns at the foot of the centre divider.
    x = np.r_[np.linspace(0, 72, 37), np.linspace(82, 560, 38), 593 - 33 * np.cos(np.linspace(0.12, np.pi / 2, 12))]
    c = lift(np.c_[x, np.full(len(x), -113.0)], "front")
    out = normals(c) * [1, 1, 0]
    out = unit(out)
    size = np.sqrt(np.clip(1 - ((x - 560) / 33.5) ** 2 * (x > 560), 0.002, 1))
    rise = 6.5 + 23 * np.exp(-(((x - 38) / 12) ** 2))
    rows = []
    for h, v in ((-13, 1), (-6, 1), (2, 1), (5.6, 0.72), (7, 0), (5.6, -0.72), (2, -1), (-6, -1), (-13, -1)):
        up = np.where(v > 0, rise, 6.5) * v
        rows.append(c + out * (h * size)[:, None] + np.c_[0 * x, 0 * x, up * size])
    lip = grid(np.stack(rows, axis=1), closed=True)
    kit.add("intake", "alloy", outward(lip, np.repeat(c - out * 12, len(rows) + 1, axis=0)))
    # Black divider with rounded edges. Its outline is from the front photo and its depth estimated.
    z = np.linspace(-108, -6, 14)
    w = np.interp(z, [-104, -14], [31, 45])[:, None]
    a = np.linspace(-np.pi / 2, np.pi / 2, 19)
    face = lift(np.c_[0 * z, z], "front")[:, None]
    across = np.r_[-1, np.sin(a), 1] * w
    back = np.r_[74, 6 + 18 * (1 - np.cos(a)), 74] * np.ones_like(w)
    post = grid(face + np.stack([across, back, 0 * across], axis=-1))
    kit.add("intake", "trim", outward(post, np.array([0, -930.0, -60])), BUILT)
    return rest


def honeycomb(shape, view, set_back, pitch=14.0, wall=1.5, deep=9.0):
    """Hexagonal mesh behind an opening."""
    a, b, c, d = shape.bounds
    rows = np.arange(int((d - b) / (pitch * 0.866)) + 3)
    cols = np.arange(int((c - a) / pitch) + 3)
    i, j = (g.ravel() for g in np.meshgrid(cols, rows, indexing="ij"))
    centre = np.c_[a - pitch / 2 + pitch * (i + 0.5 * (j % 2)), b - pitch / 2 + pitch * 0.866 * j]
    t = np.radians(90 + 60 * np.arange(6))
    way = np.c_[np.cos(t), np.sin(t)]
    outer, inner = pitch / np.sqrt(3), (pitch - wall) / np.sqrt(3)
    big, small = centre[:, None] + outer * way, centre[:, None] + inner * way
    face = np.concatenate([big, small], axis=1).reshape(-1, 2)
    n, k, s = len(centre), np.arange(6), np.arange(len(centre))[:, None] * 12
    q = (k + 1) % 6
    t_face = np.concatenate([np.stack([s + k, s + q, s + 6 + q], -1), np.stack([s + k, s + 6 + q, s + 6 + k], -1)]).reshape(-1, 3)
    p = lift(face, view) + [0, set_back, 0]
    front = oriented(Mesh(p, normals(p - [0, set_back, 0]), t_face))
    a0 = p.reshape(n, 12, 3)[:, 6:]
    a1 = a0[:, q]
    inward = -(way + way[q]) / 2
    side = np.tile(unit(np.c_[inward[:, 0], 0 * k, inward[:, 1]]), (n, 1))
    corners = [v.reshape(-1, 3) for v in (a0, a1, a1 + [0, deep, 0], a0 + [0, deep, 0])]
    m = np.arange(6 * n)
    walls = oriented(Mesh(np.vstack(corners), np.tile(side, (4, 1)), np.vstack([np.c_[m, m + 6 * n, m + 12 * n], np.c_[m, m + 12 * n, m + 18 * n]])))
    return clip(join([front, walls]), Region(shape, view, step=1.5))


def grille(kit, rest):
    shape = soft(poly(fair(traced("grille")[:, [0, 2]], blur=6)), 9)
    hole = Region(shape.buffer(8), "front", ahead, 1.5)
    inside, rest = split(rest, hole, 0)
    kit.wide.append((hole, 8.0, 20.0, (0, 1, 0)))
    kit.add("grille", "trim", honeycomb(shape.buffer(4), "front", 23.0))
    kit.add("grille", "liner", Mesh(inside.p + [0, 60, 0], inside.n, inside.t))
    kit.add("grille", "liner", returns(inside, direction=np.array([0, 60.0, 0])))
    return rest


FOG = (720.0, -40.0)
FOG_LENS = (721.0, -735.0, -31.0)


def fog(kit, rest):
    """Painted round tunnel, straight back to a 101 mm lens. The photos agree on the lens position."""
    hole = Region(sh.Point(*FOG).buffer(73, 48), "front", ahead, 1.5)
    _, rest = split(rest, hole, 0)
    kit.wide.append((hole, 7.0, 1.0, (0, 1, 0)))
    a = np.linspace(0, 2 * np.pi, 73)[:-1]
    x, y, z = FOG_LENS
    start = lift(np.c_[FOG[0] + 66 * np.cos(a), FOG[1] + 66 * np.sin(a)], "front") + [0, 8, 0]
    end = np.c_[x + 56 * np.cos(a), np.full(72, y - 6), z + 56 * np.sin(a)]
    rows = [start + (end - start) * k for k in np.linspace(0, 1, 9)]
    tunnel = grid(np.stack(rows), closed=True)
    kit.add("fogLamp", "paint", outward(tunnel, np.array([x, y - 90, z])).flipped())
    face = [np.c_[x + r * np.cos(a), np.full(72, y + d), z + r * np.sin(a)] for r, d in ((57, -6), (52, -6), (50.5, -4), (50.5, 6))]
    kit.add("fogLamp", "trim", outward(grid(np.stack(face), closed=True), np.array([x, y + 200, z])))
    r = np.linspace(0.02, 1, 14)
    dome = [np.c_[x + 50.5 * k * np.cos(a), np.full(72, y - 3 - 6 * (1 - k * k)), z + 50.5 * k * np.sin(a)] for k in r]
    kit.add("fogLamp", "outerlens", outward(grid(np.stack(dome), closed=True), np.array([x, y + 200, z])))
    bowl = [np.c_[x + 50 * k * np.cos(a), np.full(72, y + 4 + 36 * (1 - k * k)), z + 50 * k * np.sin(a)] for k in r]
    kit.add("fogLamp", "chrome", outward(grid(np.stack(bowl), closed=True), np.array([x, y + 200, z])))
    kit.add("fogLamp", "chrome", tube(np.array(FOG_LENS) + [[0, 36, 0], [0, 12, 0], [0, 6, 0], [0, 4, 0]], [9, 9, 6, 0.4], 18))
    return rest


# ---- rear -----------------------------------------------------------------------------

TIP = (500.0, 3795.0, -25.0)


def valance(kit, rest):
    """Black lower section with an arched notch around each exhaust tip."""
    edge = traced("valance")[::-1][:, [0, 2]]
    shape = half(fair(np.vstack([[[0, 99]], edge, [[738, -60], [760, -400]]]), False, 70, 12))
    skin_, rest = split(rest, Region(shape, "rear", behind), 5.0)
    notch = sh.box(TIP[0] - 101, -400, TIP[0] + 101, 0).union(sh.Point(0, 0).buffer(1, 32))
    arch = sh.affinity.scale(sh.Point(TIP[0], 0).buffer(1, 48), 101, 57)
    notch = Region(notch.union(arch), "rear", behind, 2.0)
    # Drawn lower edge between the exhaust tips. The rear photo shows it higher outside them,
    # where it meets the painted corner.
    low = lambda p: np.interp(np.abs(p[:, 0]), [0, 440, 560, 700, 722], [-69, -69, -29, -29, -25])  # noqa: E731
    lower = clip(skin_, lambda p: p[:, 2] - low(p))
    _, lower = split(lower, notch, 0)
    kit.add("valance", "trim", lower)
    kit.add("valance", "trim", hem(lower, 30.0, 3.0))
    return rest


def exhaust(kit, window):
    if window and not (window[0] < 3800 and window[1] > 3600):
        return
    a = np.linspace(0, 2 * np.pi, 65)[:-1]
    c, s = np.cos(a), np.sin(a)
    unit_ring = np.c_[np.sign(c) * np.abs(c) ** 0.8, np.sign(s) * np.abs(s) ** 0.8]
    x, y, z = TIP

    def sleeve(profile, inside):
        """Rows of (distance behind the tip, half width, half height)."""
        rows = [np.c_[x + w * unit_ring[:, 0], np.full(64, y + back), z + h * unit_ring[:, 1]] for back, w, h in profile]
        m = grid(np.stack(rows), closed=True)
        first = ((m.p[:65] - [x, 0, z]) * m.n[:65] * [1, 0, 1]).sum()
        return oriented(m if (first < 0) == inside else Mesh(m.p, -m.n, m.t)), rows[-1]

    # Bright outside and lip, bare steel just inside, then dark.
    kit.add("exhaust", "chrome", sleeve(((-210, 60, 24), (-120, 70, 30), (-9, 74, 33), (-2.5, 73.6, 32.6), (0, 71, 30), (-2.5, 68.4, 27.4), (-9, 67, 26)), False)[0])
    kit.add("exhaust", "steel", sleeve(((-9, 67, 26), (-26, 66.5, 25.8), (-48, 66, 25.6), (-75, 65, 25)), True)[0])
    bore, end = sleeve(((-75, 65, 25), (-130, 62, 23.5), (-190, 58, 21)), True)
    kit.add("exhaust", "liner", bore)
    kit.add("exhaust", "liner", upright(poly(end[:, [0, 2]]), y - 188, 1, 12.0))
    # These close the view through the notch, forward and outward. The silencer is not modelled.
    z = np.linspace(-8, 112, 13)
    end = lift(np.c_[np.full(13, 606.0), z], "rear")[:, 1] - 14
    screen = grid(np.stack([np.c_[np.full(13, 606.0), y - 205 + (end - y + 205) * k, z] for k in (0.0, 0.5, 1.0)]))
    kit.add("exhaust", "liner", outward(screen, np.array([900.0, y - 90, 50])))
    plate_ = sh.Polygon([(0, -60), (540, -60), (575, -27), (690, -27), (690, 128), (0, 128)])
    kit.add("exhaust", "liner", upright(plate_, y - 205, 1, 40.0))


def lock(kit, lid):
    if not len(lid.t) or lid.p[:, 1].max() < 3700:
        return lid
    cup, lid = split(lid, Region(sh.Point(0, 549).buffer(17, 32), "rear", behind, 1.5), 1.0)
    kit.add("decklid", "seal", cup.moved(-1.0))
    kit.add("decklid", "seal", hem(cup.moved(-1.0), 6.0, 1.0))
    core, _ = split(cup, Region(sh.Point(0, 549).buffer(9.5, 32), "rear", behind, 1.0), 0)
    kit.add("decklid", "steel", core.moved(1.2))
    kit.add("decklid", "steel", hem(core.moved(1.2), 3.0, 0.8))
    return lid


def plate(kit, rest):
    """Painted plate recess. No plate is modelled."""
    if not len(rest.t) or rest.p[:, 1].max() < 3850:
        return rest
    shape = soft(sh.box(-195, 140, 195, 320), 14)
    hole = Region(shape.buffer(6), "rear", behind, 2.0)
    floor, rest = split(rest, hole, 0)
    kit.wide.append((hole, 6.0, 40.0, (0, -1, 0)))
    kit.add("fasciaRear", "paint", Mesh(floor.p - [0, 45, 0], floor.n, floor.t))
    return rest


def spoiler(kit, window):
    """Low lip spoiler with the drawn rear edge section and the photo's tip position.

    The rear photo puts the middle about 20 mm above the drawing, so the height splits the
    difference. The chord is an estimate, because the drawing shows only the outline.
    """
    if window and not (window[0] < 3750 and window[1] > 3300):
        return
    x = np.r_[np.linspace(0, 560, 45), 690 - 130 * (1 - np.sin(np.linspace(0.05, np.pi / 2, 26)))]
    e = x / 690
    nose = 16 - 9 * e**2
    lip = np.c_[x, 3710 - nose - 292 * e**2.2, 698 + 7 * e**1.5 - nose]
    chord = 175 - 108 * e**2
    front = np.c_[x, lip[:, 1] - chord]
    deck = lambda q: lift(q, "top")[:, 2]  # noqa: E731
    z0 = deck(front)
    heel = np.c_[x, lip[:, 1] - 38 + 12 * e]
    float_up = 3 - 16 * smooth((x - 590) / 60)
    z1 = np.minimum(deck(heel) - float_up, lip[:, 2] - nose - 2.5)
    rows = []
    for t in np.linspace(0, 1, 26)[:-1]:
        y = front[:, 1] + chord * t
        rows.append(np.c_[x, y, z0 - float_up * (1 - t) + (lip[:, 2] + nose - z0) * (0.3 * t + 0.7 * t**1.7)])
    for t in np.linspace(np.pi / 2, -np.pi / 2, 13):
        rows.append(lip + np.c_[0 * x, nose * np.cos(t), nose * np.sin(t)])
    for t in np.linspace(0, 1, 7)[1:]:
        rows.append(np.c_[x, lip[:, 1] + (heel[:, 1] - lip[:, 1]) * t, lip[:, 2] - nose + (z1 - lip[:, 2] + nose) * t])
    for t in np.linspace(0, 1, 9)[1:-1]:
        y = heel[:, 1] + (front[:, 1] - heel[:, 1]) * t
        rows.append(np.c_[x, y, z1 + (z0 - float_up - z1) * t])
    q = np.stack(rows, axis=1)
    # Close the tip over the last few millimetres.
    core = q.mean(1, keepdims=True)
    k = np.sqrt(np.clip(1 - ((x - 676) / 14.05) ** 2 * (x > 676), 0.0005, 1))[:, None, None]
    q = core + (q - core) * np.concatenate([np.ones_like(k), k, k], axis=2)
    # The rows run the same way all along, so one test turns the whole skin outward.
    m = shaded(grid(q, closed=True))
    out = ((m.p - np.repeat(core[:, 0], q.shape[1] + 1, axis=0)) * m.n).sum()
    kit.add("spoiler", "paint", m if out > 0 else m.flipped())


# ---- sides ----------------------------------------------------------------------------


def handle(kit, name, door, outline, keyed):
    """Flush flap handle: a raised paddle over a dark finger slot."""
    if not len(door.t) or door.p[:, 1].min() > outline.bounds[0] or door.p[:, 1].max() < outline.bounds[2]:
        return door
    outline = soft(outline, 24)
    _, door = split(door, Region(outline, "side", outboard, 2.0), 4.6)
    y0, z0, y1, z1 = outline.bounds
    w, h = y1 - y0, z1 - z0
    slot = Soft(sh.box(y0 + 0.13 * w, z0 + 0.27 * h, y0 + 0.66 * w, z0 + 0.52 * h).buffer(-6).buffer(6), 1.2, 1.0, 40)
    flap = Soft(sh.box(y0 + 0.08 * w, z0 + 0.50 * h, y0 + 0.72 * w, z0 + 0.92 * h).buffer(-12).buffer(12), 2.0, 1.0, 40)
    edge = Soft(outline, 1.5, 1.5, 40)
    m = lattice(outline.buffer(-0.8), "side", (2.4, 1.6), outboard)
    for level in (-0.6, 1.0, 2.6):
        m, deep = cut(m, slot(m.p[:, 1], m.p[:, 2]) - level)
    y, z = m.p[:, 1], m.p[:, 2]
    rise = 2.6 * smooth(edge(y, z) / 5) + 5.5 * smooth(flap(y, z) / 9) - 17 * smooth((slot(y, z) + 0.6) / 3.2)
    m = shaded(m.moved(rise))
    kit.add(name, "paint", Mesh(m.p, m.n, m.t[deep < 0]).compact())
    kit.add(name, "liner", Mesh(m.p, m.n, m.t[deep > 0]).compact())
    if keyed:
        at = lift([(y0 + 0.90 * w, z0 + 0.42 * h)], "side")[0]
        axis = normals(at[None])[0]
        kit.add(name, "steel", tube(at + axis * np.array([[0.0], [3.2], [4.0], [4.2]]), [9.5, 9.5, 8.6, 0.3], 24))
    return door


def mirror(kit, window):
    """Housing from the front photo's outline. Depth follows the side drawing."""
    if window and not (window[0] < 900 and window[1] > 740):
        return
    outline = poly(fair(traced("mirror", 800.0)[:, [0, 2]], blur=6))
    shell, broad = Soft(outline, 4.0), Soft(outline, 15.0, 3.0)
    foot = [(782, 621), (902, 618), (910, 690), (884, 722), (846, 726), (806, 712), (780, 690)]
    hole = Soft(sh.box(836, 655, 885, 682).buffer(-9).buffer(9), 2.0)
    foot = Soft(soft(poly(foot), 10), 4.0)

    def f(p):
        x, y, z = p.T
        # The rim keeps the outline. A broader field shapes the domed front.
        t = np.clip((886 - y) / 132, 0, 0.995)
        house = smax(-shell(x, z), 44 * (1 - np.sqrt(1 - t**2)) - broad(x, z) - 5, 12.0)
        house = smax(house, y - 884, 5.0)
        house = smax(house, 757 - y, 10.0)
        cavity = np.maximum(8 - shell(x, z), 874 - y)
        house = smax(house, -cavity, 1.5)
        arm = smax(-foot(x, z), np.abs(y - 806 - 0.2 * (850 - x)) - 25, 11.0)
        return smax(smin(house, arm, 9.0), hole(x, z), 5.0)

    m = net(f, (772, 742, 604), (1072, 900, 762), 4.0)
    kit.add("mirror", "paint", m)
    kit.add("mirror", "chrome", upright(outline.buffer(-9.5), 875.5, 1, 12.0))


def wipers(kit, window):
    if window and not (window[0] < 500 and window[1] > 200):
        return
    # Two parked blades, not mirror images. The photos show them hidden behind the hood
    # apart from the last part, near X 100 and X -550. Their exact shape is an estimate.
    t = np.linspace(0, 1, 40)
    for ends, reach, bend in (((690.0, 20.0), 30, 3.0), ((-10.0, -650.0), 50, 3.0)):
        x = ends[0] + (ends[1] - ends[0]) * t

        def along(aft, height, x=x):
            """A line behind the hood edge, at a height above the glass or cowl."""
            p = lift(np.c_[np.abs(x), hood_edge(x) + aft], "top") * np.c_[np.sign(x), np.ones(len(x)), np.ones(len(x))]
            return p + normals(p) * np.reshape(height, (-1, 1))

        blade = along(9 + reach * t**bend, -3 + 6 * t)
        # The arm starts under the hood and meets the blade in the middle.
        arm = along(2 + (7 + reach / 8) * (t / 0.5) ** 1.6, -10 + 20 * t)[:21]
        kit.add("wipers", "trim", tube(blade, np.r_[0.3, np.full(38, 4.0), 0.3], 8), BUILT)
        kit.add("wipers", "trim", tube(arm, np.r_[np.linspace(6.5, 4, len(arm) - 1), 0.3], 8), BUILT)


# ---- hidden backings ------------------------------------------------------------------


def cabin(kit, panels, rear_glass):
    """Dark inner faces and a cover at belt height. No interior is claimed."""
    for m in panels:
        m = clip(m, lambda p: p[:, 2] - 535).moved(-15.0)
        # Drop the few triangles that a tight outside corner turns over.
        face = np.cross(m.p[m.t[:, 1]] - m.p[m.t[:, 0]], m.p[m.t[:, 2]] - m.p[m.t[:, 0]])
        good = (face * m.n[m.t].sum(1)).sum(1) > 0
        kit.add("innerTrim", "trim", Mesh(m.p, m.n, m.t[good]).compact().flipped() if good.any() else EMPTY)
    y = np.linspace(262, 3090, 71)
    z = np.interp(y, [262, 600, 2600, 3090], [545, 575, 612, 668])
    w = np.minimum(_wall(z, y) - 40, np.interp(y, [262, 300, 420, 520], [680, 700, 830, 900]))
    x = np.linspace(0, 1, 14)
    kit.add("backing", "liner", grid(np.stack([np.c_[x * a, np.full(14, b), np.full(14, c)] for a, b, c in zip(w, y, z)])))
    # Rear end of the cover, up to the black border of the glass.
    pane = rear_glass.buffer(-12)
    x = np.linspace(0, 0.96, 30) * pane.bounds[2]
    edge = [pane.intersection(sh.LineString([(a, 2500), (a, 3300)])).bounds[3] for a in x]
    top = lift(np.c_[x, edge], "top")
    shelf = grid(np.stack([np.c_[x / x[-1] * w[-1], np.full(30, y[-1]), np.full(30, z[-1])], top - 7 * normals(top)]))
    kit.add("backing", "liner", outward(shelf, np.array([0.0, 3600, 600])))
    # Front end, under the strip between the hood and the windshield.
    x = np.linspace(0, 800, 34)
    top = lift(np.c_[x, hood_edge(x) + 14], "top") - [0, 0, 13]
    kit.add("backing", "liner", outward(grid(np.stack([top * [1, 1, 0] + [0, 0, 535], top])), np.array([0.0, -400, 560])))


def underside(kit, window):
    """Wheel housings and plain plates that stop light. They do not describe the underbody."""

    def floor(y):
        return np.interp(y, [-800, -500, 3050, 3300, 3640], [-133, -130, -115, -75, -38])

    for axle in (0.0, WB):
        if window and not (window[0] < axle + 400 and window[1] > axle - 400):
            continue
        p = curve("side", "lower")
        p = p[(np.abs(p[:, 0] - axle) < 412) & (p[:, 1] > -148)]
        a = np.unwrap(np.arctan2(p[:, 0] - axle, p[:, 1]))
        d = p[np.argsort(a)] - [axle, 0]
        # The outer edge tucks in behind the fender flange, 14 mm inside the skin.
        skin_ = np.minimum(_wall(d[:, 1], axle + d[:, 0]) - 14, 896)
        rows = [np.c_[skin_, axle + d[:, 0] * 1.012, d[:, 1] * 1.012]]
        for x, k in ((840, 1.035), (560, 1.035), (558, 0.6), (558, 0.03)):
            rows.append(np.c_[np.full(len(d), x), axle + d[:, 0] * k, d[:, 1] * k])
        m = grid(np.stack(rows))
        kit.add("wheelhouse", "liner", outward(m, np.array([700, axle, -40.0])).flipped())
        # The drawn openings end above the rockers. Close the view across the car below them.
        y = np.linspace(*((-405, 492) if axle == 0 else (2328, axle + 405)), 28)
        wall = grid(np.stack([np.c_[np.full(28, 560.0), y, floor(y) + (14 - floor(y)) * k] for k in (0.0, 0.5, 1.0)]))
        kit.add("wheelhouse", "liner", outward(wall, np.array([0.0, axle, -60.0])))
    # Behind the rear corners of the bumper, from the wheel housing to the exhaust.
    y = np.linspace(3212, 3592, 12)
    wall = [np.c_[np.interp(y, [3212, 3592], [560, 690]), y, floor(y) + (130 - floor(y)) * k] for k in (0.0, 0.5, 1.0)]
    kit.add("backing", "liner", outward(grid(np.stack(wall)), np.array([0.0, 3400, 0])))
    # Ends of the hollow rockers, behind their rounded corners.
    for y, sign in ((490.0, -1), (2330.0, 1)):
        if not window or window[0] < y < window[1]:
            kit.add("wheelhouse", "liner", upright(sh.box(562, -108, 852, 40), y, sign, 40.0))
    y = np.linspace(-800, 3640, 90)
    near = (np.abs(y) < 420) | (np.abs(y - WB) < 420)
    w = np.where(near, 558, np.interp(y, [-800, -500, 3300, 3640], [600, 800, 800, 600]))
    x = np.linspace(0, 1, 10)
    plate_ = grid(np.stack([np.c_[x * a, np.full(10, b), np.full(10, c)] for a, b, c in zip(w, y, floor(y))]), flip=True)
    if window:
        plate_ = clip(plate_, lambda p: np.minimum(p[:, 1] - window[0], window[1] - p[:, 1]))
    kit.add("backing", "liner", plate_)

