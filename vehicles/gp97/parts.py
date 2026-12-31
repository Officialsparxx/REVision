"""Cut the outer surface into panels and place glass, lamps and trim.

Outlines come from the side drawing and the photo readings. The left side is
modelled and mirrored. Comments mark what is estimated. Structure behind the
visible surface is a dark backing, not a measured inner panel.
"""

import numpy as np
import shapely as sh

from . import lamps, trim, wheels
from .mesh import BOTH, BUILT, EMPTY, MIRRORED, channel, clip, hem, join, placed, relief, skin, split
from .outline import Region, ahead, bead, behind, fair, flat, half, outboard, poly, soft
from .shape import curve, hood_edge, landmark, lower_body, monotone, normals, smooth, traced

# Linear colour, metalness, roughness. The viewer already knows most of these names.
PALETTE = {
    "paint": [[0.337, 0.015, 0.035], 0.54, 0.235],
    "solar": [[0.012, 0.031, 0.042], 0.3, 0.178],
    "outerlens": [[0.80, 0.84, 0.86], 0.0, 0.12],
    "candy": [[0.42, 0.006, 0.010], 0.05, 0.16],
    "citrine": [[0.74, 0.146, 0.004], 0.05, 0.2],
    "lampred": [[0.36, 0.006, 0.010], 0.15, 0.3],
    "lampdark": [[0.075, 0.006, 0.010], 0.1, 0.34],
    "signal": [[0.74, 0.146, 0.004], 0.05, 0.3],
    "chrome": [[0.72, 0.74, 0.76], 0.95, 0.183],
    "alloy": [[0.56, 0.58, 0.60], 0.82, 0.29],
    "steel": [[0.20, 0.21, 0.22], 0.7, 0.45],
    "cast": [[0.33, 0.33, 0.33], 0.75, 0.42],
    "tire": [[0.021, 0.024, 0.027], 0.0, 0.86],
    "trim": [[0.016, 0.017, 0.019], 0.05, 0.55],
    "seal": [[0.018, 0.019, 0.021], 0.05, 0.34],
    "gloss": [[0.010, 0.011, 0.013], 0.05, 0.13],
    "liner": [[0.009, 0.012, 0.015], 0.0, 0.95],
    "white": [[0.75, 0.75, 0.72], 0.0, 0.5],
}


class Kit:
    """Finished parts as (group, material, mesh, copies)."""

    def __init__(self):
        self.rows, self.wide, self.sheets = [], [], []
        self.below = Region(lower_outline(), "side", step=6.0)

    def add(self, name, mat, mesh, copies=BOTH):
        if len(mesh.t):
            self.rows.append((name, mat, mesh, copies))

    def arch(self, p):
        """Free lower edge: wheel arches, rocker and bumper bottoms."""
        return (np.abs(self.below(p)) < 2.5) & (p[:, 2] < 420) & (np.abs(p[:, 0]) > 400)

    def panel(self, name, mesh, mat="paint", depth=13.0, radius=1.5, copies=BOTH):
        """Sheet with rolled edges. Seams get a dark channel, free edges a wider flange."""

        def owner(p):
            """0 for a seam, 1 for a free lower edge, then one number per bumper opening."""
            k = np.where(self.arch(p), 1, 0)
            for i, (hole, *_) in enumerate(self.wide):
                k = np.where(np.abs(hole(p)) < 1.5, i + 2, k)
            return k

        self.add(name, mat, mesh, copies)
        self.sheets.append((name, mesh))
        # Flanges follow the plain body, not the small ledges and mouldings on it.
        inner = lambda p: -normals(p)  # noqa: E731
        self.add(name, mat, hem(mesh, depth, radius, lambda p: owner(p) == 0, inner), copies)
        self.add(name, "liner", channel(mesh, depth, radius, keep=lambda p: owner(p) == 0, along=inner), copies)
        self.add(name, mat, hem(mesh, 22.0, 3.0, lambda p: owner(p) == 1, inner), copies)
        for i, (_, wide, deep, along) in enumerate(self.wide):
            self.add(name, mat, hem(mesh, deep, wide, lambda p, i=i: owner(p) == i + 2, along, 6), copies)


# ---- outlines -------------------------------------------------------------------------


def lower_outline():
    """Drawn lower edge. At the rear corner the photo shows it rise more gently to the valance."""
    p = curve("side", "lower")
    p = np.vstack([p[p[:, 0] < 3600], [[3611, -44], [3639, -40], [3667, -32], [3687, -24]]])
    start = np.argmin(np.hypot(p[:, 0] + 945, p[:, 1] + 122))
    edge = fair(p[start:], False)
    return poly(np.vstack([[[-1400, p[start, 1]]], edge, [[4200, p[-1, 1]], [4200, 1500], [-1400, 1500]]]))


SEAM = np.array([[749, -664], [763, -546], [774, -429], [788, -294], [803, -152], [818, -30], [830, 126], [836, 233], [839, 341]])


def hood_outline():
    lip = traced("hoodLip")[::-1, :2]
    x = np.linspace(839, 0, 30)
    over = [[470, -905], [560, -872], [660, -812], [732, -752], [740, -727]]
    return half(fair(np.vstack([lip, over, SEAM, np.c_[x, hood_edge(x)]]), False, blur=6))


def windshield():
    """Pillar edges are solved from two photos and the drawing. The header comes from the
    sedan photo, which looks almost along the roof there, so it may be 25 mm out."""
    edge = np.array([landmark(f"windshieldEdge{i}")[:2] for i in range(5)])
    x = np.linspace(815, 0, 24)
    base = np.c_[x, hood_edge(x) + 30]
    top = [[0, 1102], [300, 1102], [460, 1106], [560, 1111], [650, 1112]]
    return soft(half(fair(np.vstack([top, edge, [[812, 500], [822, 430], [829, 372]], base]), False, 60, 10)), 42)


def backlight():
    """The rear photo gives the outline. Its upper edge is seen at 7 degrees, so it is loose."""
    p = traced("backlight")[:, :2]
    p = p[p[:, 0] > 150]
    return soft(half(fair(np.vstack([[[0, 2118]], p, [[0, 3118]]]), False, 60, 10)), 40)


def lid_outline():
    """Front corner estimated. Side and lower edges from the rear photo."""
    p = traced("lidEdge")
    side = flat(p[p[:, 0] > 300], "lid")
    front = np.array([[0, 3148, 744], [225, 3130, 742], [475, 3052, 740], [600, 2985, 738], [702, 2960, 736], [712, 3150, 710]], float)
    low = flat(np.array([[312.0, 3756, 444], [0, 3757, 444]]), "lid")
    return soft(half(fair(np.vstack([flat(front, "lid"), side[side[:, 1] < low[0, 1]], low]), False, 60, 8)), 14)


def openings():
    """Door opening, glass opening, panes, mirror sail and door seam in the side view."""
    door = sh.union_all([poly(fair(curve("side", k), False)).buffer(6) for k in ("doorframe", "doors")]).buffer(-6)
    top, low = curve("side", "front_glass_top"), fair(curve("side", "glass"), False)
    a, b, c, d = (curve("side", k) for k in ("front_glass_rear", "rear_glass_front", "rear_glass_back", "quarter_front"))
    a = a[np.argsort(a[:, 1])]
    corner = [[607, 609], [676, 661], [711, 688]]
    lead = poly(np.vstack([fair(np.vstack([corner, top]), False), a[::-1], low[:1]]))
    pillar = poly([a[1], low[-1], [1690, 625], a[0]])
    dlo = soft(sh.union_all([q.buffer(2) for q in (lead, pillar, poly(low))]).buffer(-2), 16)

    def band(left, right):
        rows = []
        for line, far in ((left, -2000), (right, 6000)):
            if line is None:
                rows.append(np.array([[far, -500], [far, 2000]]))
            else:
                line = line[np.argsort(line[:, 1])]
                v = (line[1] - line[0]) / (line[1, 1] - line[0, 1])
                rows.append(np.array([line[0] - 700 * v, line[1] + 700 * v]))
        return sh.Polygon(np.vstack([rows[0], rows[1][::-1]]))

    sail = np.array([low[0], top[0]])
    panes = {"front": band(sail, a), "rear": band(b, c), "quarter": band(d, None)}
    panes = {k: soft(dlo.intersection(q), 11) for k, q in panes.items()}
    p = curve("side", "bpillar")
    seam = monotone(np.vstack([p[:, ::-1], [[-250, 1584], [1100, 1660]]]))
    return soft(door, 12), dlo, panes, dlo.intersection(band(None, sail)), seam


# ---- raised and sunken lines ----------------------------------------------------------


def dress(rest):
    """Mouldings, grooves and ledges that belong to the panels themselves."""

    def groove(d):
        return -5 * smooth(d / 3)

    def ending(x):
        """Grooves fade out over their last 30 mm toward the middle, as the front photo shows."""
        return lambda p: smooth((np.abs(p[:, 0]) - x) / 30)

    # Licence plate pad on the front bumper: a narrow line around a flat field.
    pad = np.vstack([traced("pad")[::-1], traced("padLow")[1:]])[:, [0, 2]]
    line = lambda d: -2.4 * (1 - smooth((np.abs(d) - 0.7) / 1.5))  # noqa: E731
    rest = relief(rest, Region(soft(half(pad), 13), "front", ahead, 2.0), line, (-2.2, -1.45, -0.7, 0.7, 1.45, 2.2))
    # Twin grooves on both bumper corners. The drawing ends the front pair at the corner, but the
    # front photo shows them run on toward the plate. The rear photo confirms the drawn rear pair.
    for name in ("groove1", "groove2"):
        drawn = curve("side", name)
        end = drawn[(drawn[:, 0] > -855) & (drawn[:, 0] < -800), 1]
        outline = sh.union_all([poly(fair(drawn)), sh.box(-1150, end.min(), -835, end.max())])
        outline = soft(outline.buffer(0.5), 4)
        where = lambda p: np.minimum(np.abs(p[:, 0]) - 350, ahead(p))  # noqa: E731
        rest = relief(rest, Region(outline, "side", where, 2.0), groove, (0, 0.75, 1.5, 2.25, 3), ending(350))
    for low, high in ((238, 270), (268, 302)):
        line = sh.LineString([(3292, low), (3890, high)]).buffer(6.5)
        where = lambda p: np.minimum(np.abs(p[:, 0]) - 440, behind(p))  # noqa: E731
        rest = relief(rest, Region(line, "side", where, 2.0), groove, (0, 0.75, 1.5, 2.25, 3), ending(440))
    # Upper edge of the lower-body cladding. The photos show it stand proud. 5 mm is an estimate.
    sill = curve("side", "cladding")
    edge = monotone(np.vstack([[[-700, -2], [-380, -2]], sill, [[3180, 98], [3524, 102], [3628, 114], [3714, 121]]]))
    ledge = lambda d: 5 * smooth(d / 1.8) * np.exp(-((np.maximum(d, 0) / 75) ** 2))  # noqa: E731

    def fade(p):
        y = p[:, 1]
        front = smooth((y + 660) / 60)
        rear = smooth((3720 - y) / 60)
        return front * rear * (np.abs(p[:, 0]) > 500)

    rest = relief(rest, lambda p: edge(p[:, 1]) - p[:, 2], ledge, (0, 0.45, 0.9, 1.35, 1.8, 8, 30, 75), fade)
    # Body-side moulding. The front strip ends at the door seam and the rear one starts
    # behind it, as in the left photo. It stands out to the documented overall width.
    drawn = curve("side", "molding_front")
    whole = soft(poly(fair(drawn[np.argmin(drawn[:12, 0]) :])).buffer(1), 8)
    for part in (whole.intersection(sh.box(0, 0, 1550, 900)), whole.intersection(sh.box(1640, 0, 4000, 900))):
        rise = lambda d: 5.5 * np.sin(np.pi / 2 * np.clip(d / 9, 0, 1)) ** 0.8  # noqa: E731
        rest = relief(rest, Region(soft(part, 9), "side", outboard, 2.0), rise, (-0.5, 0, 0.6, 1.8, 3.8, 6.3, 9))
    return rest


# ---- assembly -------------------------------------------------------------------------


def glazing(kit, rest):
    for name, outline, where in (
        ("windshield", windshield(), lambda p: np.minimum(1500 - p[:, 1], p[:, 2] - 480)),
        ("backlight", backlight(), lambda p: np.minimum(p[:, 1] - 1950, p[:, 2] - 680)),
    ):
        pane, rest = split(rest, Region(outline, "top", where), 5.0)
        frame, pane = split(pane, lambda p, r=Region(outline.buffer(-9), "top", where): -r(p), 0)
        kit.add(name, "seal", frame.moved(-1.0))
        kit.add(name, "seal", hem(join([frame, pane]), 9.0, 1.0))
        clear, border = split(pane, Region(outline.buffer(-30), "top", where), 0)
        kit.add(name, "solar", clear.moved(-3.0))
        kit.add(name, "gloss", border.moved(-3.0))
    return rest


def doors(kit, rest):
    opening, dlo, panes, sail, seam = openings()
    door, rest = split(rest, Region(opening, "side", outboard), 7.0)
    # The sedan photo shows the pillars and roof meet the window seal directly, so narrow strips
    # above the belt are seal. Only the main piece is painted.
    frame = max(sh.get_parts(opening.difference(dlo.buffer(14)).buffer(-4).buffer(4)), key=lambda g: g.area)
    inside, door = split(door, Region(opening.difference(frame), "side"), 3.0)
    glass, seal = split(inside, Region(dlo, "side", step=2.0), 0)
    around = bead(dlo, "side", 7.0, 14.0, 4.5)
    edge = Region(dlo, "side", step=2.0)
    cutter = lambda p: seam(p[:, 2]) - p[:, 1]  # noqa: E731
    for k, name in ((0, "doorFront"), (1, "doorRear")):
        body_side = split(door, cutter, 7.0)[k]
        base = split(seal, cutter, 5.0)[k].moved(-1.0)
        kit.add(name, "seal", base)
        kit.add(name, "seal", hem(base, 8.0, 0.8, lambda p: np.abs(edge(p)) < 2))
        kit.add(name, "seal", split(around, cutter, 5.0)[k])
        part = split(glass, cutter, 5.0)[k]
        for key, shape in panes.items():
            pane, part = split(part, Region(shape, "side", step=2.0), 1.0)
            kit.add("glass." + key, "solar", pane.moved(-4.5))
            kit.add("glass." + key, "seal", hem(part, 6.0, 0.8, lambda p, r=Region(shape, "side", step=2.0): np.abs(r(p)) < 3))
        mount, part = split(part, Region(sail, "side", step=2.0), 2.0)
        kit.add(name, "gloss", part.moved(-1.0))
        kit.panel("mirror", mount, depth=5.0, radius=1.0)
        body_side = trim.handle(kit, name, body_side, poly(fair(curve("side", "handle_front" if k == 0 else "handle_rear"))), k == 0)
        kit.panel(name, body_side)
    return rest


def build(step=9.0, window=None):
    """All parts as (group, material, mesh, copies)."""
    kit = Kit()
    rest = skin(step, window)
    here = lambda a, b: window is None or (window[0] < b and window[1] > a)  # noqa: E731

    if here(-1120, -480):
        rest = trim.mouth(kit, rest)
    if here(3400, 3950):
        rest = trim.valance(kit, rest)
    rest, _ = split(rest, kit.below, 0)
    rest = dress(rest)
    rest = glazing(kit, rest)

    if here(-1120, -480):
        rest = lamps.head(kit, rest)
        rest = trim.grille(kit, rest)
        rest = trim.fog(kit, rest)
    if here(-960, 500):
        hood, rest = split(rest, Region(hood_outline(), "top", lambda p: np.minimum(p[:, 2] - 295, 700 - p[:, 1])), 7.0)
        # The blend into the windshield would lift the rear edge by up to 4 mm. Leave it out.
        hood = placed(hood, lambda p: lower_body(np.abs(p[:, 0]), p[:, 1], p[:, 2]))
        kit.panel("hood", hood)
        side = monotone(np.vstack([SEAM[:, ::-1], [[448, 839], [460, 838]]]))
        strip = lambda p: np.minimum(np.minimum(side(p[:, 1]) - p[:, 0], 448 - p[:, 1]), p[:, 1] - 150)  # noqa: E731
        cowl, rest = split(rest, lambda p: np.minimum(strip(p), p[:, 2] - 480), 4.0)
        kit.add("cowl", "trim", cowl.moved(-7.0))
        kit.add("cowl", "trim", hem(cowl.moved(-7.0), 12.0, 1.0))
    if here(3400, 3950):
        rest = lamps.tail(kit, rest)
    if here(2850, 3950):
        lid, rest = split(rest, Region(lid_outline(), "lid", lambda p: p[:, 1] - 2850), 7.0)
        lid = trim.lock(kit, lid)
        kit.panel("decklid", lid)
        rest = trim.plate(kit, rest)
    if here(440, 2700):
        rest = doors(kit, rest)

    if here(-1120, -100):
        seam = fair(curve("side", "fascia_front"), False)
        nose = np.vstack([[[-1400, -500], [-1400, 700], [-790, 700], [-760, 300]], seam, [[-100, 349], [-100, -500]]])
        fascia, rest = split(rest, Region(poly(nose), "side"), 6.0)
        kit.panel("fasciaFront", fascia)
    if here(2950, 3950):
        # The seam leaves the arch, runs under the lamp corner and turns up to it. Behind
        # that, the cover ends at the lamps and the lid, which are already cut out.
        seam = fair(flat(traced("bumperSeam"), "tail")[::-1], False, blur=8)
        back = np.vstack([[[-250, 452], [900, 459]], seam, [[seam[-1, 0] + 400, seam[-1, 1] - 25], [seam[-1, 0] + 400, -500], [-250, -500]]])
        fascia, rest = split(rest, Region(poly(back), "tail", lambda p: p[:, 1] - 2900), 6.0)
        kit.panel("fasciaRear", fascia)
    if here(-800, 620):
        top = lambda p: 602 - 0.13 * (p[:, 1] - 448) - p[:, 2]  # noqa: E731
        fender, rest = split(rest, lambda p: np.minimum(np.minimum(620 - p[:, 1], top(p)), p[:, 2] + 45), 6.0)
        kit.panel("fender", fender)
    # The rocker starts at the lower door edge, which rises slightly toward the rear.
    top = monotone([[-400, -45], [540, -45], [610, -25], [2340, -15], [2392, -42], [2700, -42]])
    sill, rest = split(rest, lambda p: np.minimum(top(p[:, 1]) - p[:, 2], 2700 - p[:, 1]), 6.0)
    kit.panel("rocker", sill)
    if here(3050, 3260):
        # The fuel door is on the left only, so the two quarter panels differ.
        flap, left = split(rest, Region(soft(poly(fair(curve("side", "fuel_door"))), 25), "side", outboard), 5.0)
        kit.panel("fuelDoor", flap, depth=7.0, radius=1.2, copies=BUILT)
        kit.panel("quarterRoof", left, copies=BUILT)
        kit.panel("quarterRoof", rest, copies=MIRRORED)
    else:
        kit.panel("quarterRoof", rest)

    upper = [m for k, m in kit.sheets if k in ("doorFront", "doorRear", "mirror", "fender") and len(m.t)]
    trim.cabin(kit, [*upper, rest], backlight())
    trim.underside(kit, window)
    for part in (trim.mirror, trim.spoiler, trim.exhaust, trim.wipers):
        part(kit, window)
    for name, mat, m in wheels.build():
        y = m.p[:, 1].mean()
        if here(y - 330, y + 330):
            kit.add("wheels." + name, mat, m)
    return kit.rows


# Parts that stand on their own go to one section whole.
SINGLE = ("wheels", "wheelhouse", "spoiler", "exhaust", "wipers")
MARGIN = 70.0


def assembled(step=9.0, section=None):
    """Both sides, combined by group and material.

    A section is one length of the car. It is built with a margin and trimmed afterwards,
    so its ends carry no false edges and meet the next section point for point.
    """
    table = {}
    low, high = section or (-1e4, 1e4)
    for name, mat, m, copies in build(step, (low - MARGIN, high + MARGIN) if section else None):
        if section and name.split(".")[0] in SINGLE:
            middle = (m.p[:, 1].min() + m.p[:, 1].max()) / 2
            m = m if low <= middle < high else EMPTY
        elif section:
            m = clip(clip(m, lambda p: p[:, 1] - low), lambda p: high - p[:, 1])
        table.setdefault((name, mat), []).extend(m if side > 0 else m.mirrored() for side in copies)
    return {key: m for key, rows in table.items() if len((m := join(rows)).t)}
