"""Cut the outer surface into panels and place glass, lamps and trim.

Outlines come from the side drawing and the photo readings. The left side is modelled and
mirrored. Comments mark what is estimated. Structure behind the visible surface is a dark
backing, not a measured inner panel.
"""

from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely as sh

from ..common import kit as K
from ..common.mesh import hem, join, relief, split
from ..common.pack import Car
from ..common.surface import fair, half, monotone, poly, smooth, soft
from . import badges, lamps, mirror, trim, wheels
from .datums import HUB_HEIGHT, PIVOT
from .shape import SURFACE, averaged, body, cowl_floor, hood_edge, line, mark, trace

S = SURFACE
# Dark red over silver, as on the photographed 1998 car. The colours are matched by eye.
PALETTE = {
    **K.PALETTE,
    "paint": [[0.215, 0.010, 0.024], 0.54, 0.235],
    "lower": [[0.27, 0.275, 0.262], 0.62, 0.3],
    "shieldRed": [[0.42, 0.010, 0.022], 0.2, 0.25],
    "shieldPlain": [[0.40, 0.42, 0.44], 0.7, 0.3],
    "shieldBlue": [[0.018, 0.060, 0.40], 0.2, 0.25],
    "wire": [[0.16, 0.074, 0.043], 0.46, 0.55],
}


def ahead(p):
    return -250 - p[:, 1]


def behind(p):
    return p[:, 1] - 3150


def outboard(p):
    return np.abs(p[:, 0]) - 430


# ---- outlines -------------------------------------------------------------------------


@lru_cache(None)
def lower_outline():
    """Drawn lower edge: front bumper, wheel openings, rocker and rear bumper."""
    chin = line("chin", 700.0)[::-1]
    chin = chin[np.argmax(chin[:, 1] < -42) :]
    aft = line("archFrontAft")
    low = int(np.argmin(aft[:, 1]))
    arc = aft[np.arange(len(aft)) > low]
    arc = arc[arc[:, 1] > 105]
    front = np.vstack([line("archFrontFore"), arc[::-1], aft[: low + 1]])
    rear = np.vstack([line("rocker"), line("archRear"), line("archRearAft")])
    # The painted rear bumper ends at its own drawn line.
    tail = line("lipRear", 700.0)
    tail = np.vstack([tail[np.argsort(tail[:, 0])], [[3770, 0], [3860, 5], [4000, 5]]])
    edge = [fair(q, False, blur=4) for q in (chin, front, rear, tail)]
    a, b = edge[0][0], edge[-1][-1]
    return poly(np.vstack([[[-1400, a[1]]], *edge, [[4300, b[1]], [4300, 1500], [-1400, 1500]]]))


# Width of the bright edges of the accent strip.
BRIGHT = 2.6


def _hood_seam():
    """Hood side seam as (X, Y): one smooth curve through its solved landmarks."""
    q = [mark(k) for k in ("hoodLamp", *(f"hoodSeam{i}" for i in range(7)), "hoodRear")]
    x, y = np.array([[p[0], p[1]] for p, _ in q]).T
    curve = np.poly1d(np.polyfit(y / 1000, x, 4, w=[1 / sd[0] for _, sd in q]))
    at = np.linspace(y[0] - 4, y[-1], 12)
    return np.c_[curve(at / 1000), at]


SEAM = _hood_seam()


@lru_cache(None)
def _glass_base():
    x, y = np.linspace(0, 780, 27), np.linspace(90, 540, 91)
    q = np.stack(np.meshgrid(x, y, indexing="ij"), axis=-1)
    z = S.lift(q.reshape(-1, 2), "top")[:, 2].reshape(q.shape[:2])
    # The glass meets the floor of the trough where the surface starts to climb.
    at = [y[np.max(np.flatnonzero(row < cowl_floor(a) + 7))] for a, row in zip(x, z)]
    return monotone(np.c_[x, np.convolve(np.pad(at, 2, mode="edge"), np.ones(5) / 5, "valid")])


def glass_base(x):
    """Lower edge of the windshield, down in the trough behind the hood."""
    return _glass_base()(np.abs(x))


@lru_cache(None)
def hood_outline():
    lip = trace("hoodFront", "gs20", 1)
    lip = lip[np.argsort(lip[:, 0])]
    lip = lip[(lip[:, 0] > 20) & (lip[:, 0] < 430)][::3, :2]
    # From the inner corner of the lamp on, the hood ends at its opening, which is cut before.
    over = [[448, lip[-1, 1] - 6], [470, -965], [550, -932], [625, -889], [690, -831], [714, -795]]
    x = np.linspace(803, 0, 30)
    return half(fair(np.vstack([[[0, lip[0, 1]]], lip, over, SEAM, np.c_[x, hood_edge(x)]]), False, blur=8))


# Moulding between the paint and the glass, and the black border printed on the glass.
SEAL, BORDER = 8.0, 55.0


def around(p, centre, width):
    """The same line, moved away from a centre."""
    q = p - centre
    return p + q * (width / np.hypot(*q.T))[:, None]


@lru_cache(None)
def windshield():
    """Edge of the paint around the glass, just outside the edge of the glass in four photos."""
    glass = around(averaged("windshieldEdge", "top", (0, 780)), (0, 780), SEAL)
    glass = glass[(glass[:, 0] > 20) & (glass[:, 1] > 575)]
    x = np.linspace(776, 0, 24)
    foot = np.vstack([[[790, 520]], np.c_[x, glass_base(x)]])
    return soft(half(fair(np.vstack([[[0, glass[0, 1]]], glass, foot]), False, 60, 10)), 30)


# Lower edge of the rear window as (X, Y). The corner is solved, the middle is drawn. The
# straight rear photo sees over the lid and puts the visible edge 25 mm ahead of the drawing.
WINDOW_FOOT = [[645, 3056], [570, 3078], [421, 3112], [273, 3136], [126, 3149], [0, 3152]]


@lru_cache(None)
def backlight():
    """The same for the rear window, from seven outlines in five photos of both cars."""
    glass = around(averaged("rearWindowEdge", "top", (0, 2780)), (0, 2780), SEAL)[::-1]
    glass = glass[(glass[:, 0] > 20) & (glass[:, 1] < 2990)]
    return soft(half(fair(np.vstack([[[0, glass[0, 1]]], glass, WINDOW_FOOT]), False, 60, 10)), 45)


@lru_cache(None)
def lid_outline():
    """Side seam from the rear photos. The front edge lies at the seal of the rear window."""
    corner = mark("deckCorner")[0]
    middle = S.flat(np.array([[0.0, 3400.0, 720.0]]), "lid")[0]
    side = averaged("lidSeam", "lid", middle)
    side = side[::-1] if side[0, 1] > side[-1, 1] else side
    # A short edge runs down from the corner of the window. There the seam turns to the rear. Up
    # to the rear edge it is solved at fixed stations, because every photo sees it at a flat angle.
    flat = lambda q: S.flat(np.atleast_2d(q), "lid")  # noqa: E731
    solved = flat(np.vstack([mark("lidTurn")[0], *(mark(f"lidLine{i}")[0] for i in range(6))]))
    side = np.vstack([solved, side[side[:, 1] > solved[-1, 1] + 100]])
    glass = np.array(backlight().exterior.coords)
    x = np.linspace(0, corner[0] - 40, 9)
    y = [glass[np.abs(glass[:, 0] - a) < 25][:, 1].max() + 1 for a in x]
    front = np.array([S.lift([(a, b)], "top")[0] for a, b in zip(x, y)])
    # Below the seam the lid follows the joint through the lamp and ends under the glass.
    joint = lamps.lens_joint(9.0)
    end = flat(S.lift(np.c_[np.linspace(joint[-1, 0] - 60, 215, 4), np.full(4, joint[-1, 2])], "rear"))
    p = np.vstack([flat(front), flat(corner), side, flat(joint[1:]), end, [[0, end[-1, 1]]]])
    return soft(half(fair(p, False, 60, 8)), 12)


@lru_cache(None)
def openings():
    """Door opening, glass openings, panes and seams in the side view."""
    door = np.vstack([line("doorFront"), line("doorRear")[::-1], line("frame", 700.0)[::-1]])
    door = soft(poly(fair(door, corner=50, blur=4)), 14)
    low, top = line("glassLow", 760.0), line("glassFront", 650.0)
    pillar = line("pillarFront", 700.0)
    front = soft(poly(fair(np.vstack([low, pillar[::-1], top[::-1]]), corner=50, blur=4)), 14)
    rear = line("glassRear", 700.0)
    rear = soft(poly(fair(rear[rear[:, 1] < rear[:, 1].max() - 4], corner=50, blur=4)), 14)
    bar = [line(k, 700.0) for k in ("quarterFront", "quarterRear")]
    bars = [np.array([q[0] + (q[0] - q[-1]) * 0.6, q[-1] + (q[-1] - q[0]) * 0.6]) for q in bar]
    aft = poly(np.vstack([bars[0], [[4000, -500], [4000, 2000]]]))
    fore = poly(np.vstack([bars[1], [[-2000, -500], [-2000, 2000]]]))
    panes = {"front": front, "rear": soft(rear.intersection(fore), 10), "quarter": soft(rear.intersection(aft), 10)}
    seam = line("doorMid")
    seam = monotone(np.vstack([seam[:, ::-1], [[-300, seam[-1, 0]], [1120, seam[0, 0]]]]))
    return door, front, rear, panes, seam


@lru_cache(None)
def groove_band():
    """Lower and upper edge of the accent groove by length around the car.

    Its middle follows the drawn lines along the sides and the solved photo points around
    both ends. The drawn width is kept constant.
    """
    from .shape import PLAN

    rows, width = [], []
    for a, b, x in (("accentFrontLow", "accentFrontHigh", 700.0), ("accentLow", "accentHigh", 880.0), ("accentRearLow", "accentRearHigh", 700.0)):
        p, q = line(a, x), line(b, x)
        p, q = p[np.argsort(p[:, 0])], q[np.argsort(q[:, 0])]
        y = np.linspace(max(p[0, 0], q[0, 0], -760) + 5, min(p[-1, 0], q[-1, 0], 3560) - 5, 24)
        u, v = np.interp(y, *p.T), np.interp(y, *q.T)
        width.append(np.median(v - u))
        at = S.lift(np.c_[y, (u + v) / 2], "side")
        rows.append(np.c_[PLAN.at(at[:, 0], at[:, 1]), (u + v) / 2])
    for name, sd in (("accent", 6.0), ("accRear", 12.0)):
        for i in range(6):
            p, s = mark(f"{name}{i}")
            if s[2] < sd:
                rows.append(np.c_[PLAN.at(p[:1], p[1:2]), p[2:]])
    q = np.vstack(rows)
    q = q[np.argsort(q[:, 0])]
    s = np.arange(0, PLAN.length, 20.0)
    # Distance-weighted average over about 250 mm irons out reading errors.
    w = np.exp(-(((s[:, None] - q[:, 0]) / 250) ** 2)) + 1e-9
    z = np.array([np.polyval(np.polyfit(q[:, 0] - a, q[:, 1], 1, w=np.sqrt(k)), 0) for a, k in zip(s, w)])
    half_width = np.mean(width) / 2
    return monotone(np.c_[s, z - half_width]), monotone(np.c_[s, z + half_width])


# ---- raised and sunken lines ----------------------------------------------------------


def dress(rest):
    """Door mouldings and the accent strip, which are shaped into the panels themselves."""
    from .shape import PLAN

    low, high = groove_band()

    def band(p):
        s = PLAN.at(np.abs(p[:, 0]), p[:, 1])
        return np.minimum(p[:, 2] - low(s), high(s) - p[:, 2])

    rest = relief(rest, band, lambda d: 1.3 * smooth(d / 1.8), (0, 0.45, 0.9, 1.35, 1.8))
    # The door mouldings stand out to the documented overall width.
    rounded = lambda d: MOULDING * np.sin(np.pi / 2 * np.clip(d / 14, 0, 1)) ** 0.8  # noqa: E731
    for name in ("moldFront", "moldRear"):
        outline = soft(poly(fair(line(name), corner=50)), 7)
        rest = relief(rest, S.region(outline, "side", outboard, 2.0), rounded, (-0.5, 0, 0.7, 2.2, 5, 9, 14))
    return rest


# How far the bumper strips stand out along their crest. The outline of both ends in two side
# photos gives 15 mm in front and 10 mm at the rear, the documented length asks for a little more.
STRIPS = (("bumperStripFront", "stripFront", "nose", ahead, 15.0), ("bumperStripRear", "stripRear", "tail", behind, 12.0))
MOULDING = 7.0


def strips(kit, rest):
    """Bumper strips: inserts with a narrow seam around them and a crest along the middle."""
    for name, outline, view, where, height in STRIPS:
        shape = soft(poly(fair(S.flat(S.traced(outline), view), blur=7)), 14)
        region = S.region(shape, view, where, 2.0)
        piece, rest = split(rest, region, 3.6)
        if len(piece.t):
            # The edge stands 1.5 mm proud. From there the face rises evenly to the crest.
            rise = lambda d, h=height: 1.5 + (h - 1.5) * (1 - (1 - np.clip((d - 1.8) / 25, 0, 1)) ** 1.5)  # noqa: E731
            kit.panel(name, relief(piece, region, rise, (3.5, 6, 10, 15, 20, 24, 26.8)), depth=8.0, radius=0.6)
    return rest


# ---- assembly -------------------------------------------------------------------------


def glazing(kit, rest):
    for name, outline, where in (
        ("windshield", windshield(), lambda p: np.minimum(1500 - p[:, 1], p[:, 2] - 560)),
        ("backlight", backlight(), lambda p: np.minimum(p[:, 1] - 1950, p[:, 2] - 690)),
    ):
        pane, rest = split(rest, S.region(outline, "top", where), 5.0)
        frame, pane = split(pane, lambda p, r=S.region(outline.buffer(-SEAL), "top", where): -r(p), 0)
        kit.add(name, "seal", frame.moved(-1.0))
        kit.add(name, "seal", hem(join([frame, pane]), 9.0, 1.0))
        clear, border = split(pane, S.region(soft(outline.buffer(-SEAL - BORDER), 40), "top", where), 0)
        kit.add(name, "solar", clear.moved(-3.0))
        kit.add(name, "gloss", border.moved(-3.0))
    return rest


def doors(kit, rest):
    opening, front, rear, panes, seam = openings()
    door, rest = split(rest, S.region(opening, "side", outboard), 6.0)
    cutter = lambda p: seam(p[:, 2]) - p[:, 1]  # noqa: E731
    for k, name, hole in ((0, "doorFront", front), (1, "doorRear", rear)):
        leaf = split(door, cutter, 6.0)[k]
        inside, leaf = split(leaf, S.region(hole, "side", outboard, 2.0), 3.0)
        # Strip below the windows as high as the drawing shows it. Its colour is an estimate.
        high = lambda p: np.minimum(trim.belt(p[:, 1]) - p[:, 2], p[:, 2] - trim.belt_low(p[:, 1]))  # noqa: E731
        strip, leaf = split(leaf, high, 1.0)
        kit.add(name, "trim", strip.moved(1.2))
        kit.add(name, "trim", hem(strip.moved(1.2), 7.0, 1.0))
        # Everything above the belt is black: the post and the frames around the glass.
        frame, leaf = split(leaf, lambda p: p[:, 2] - trim.belt(p[:, 1]), 1.0)
        if len(frame.t):
            kit.panel(name, frame.moved(-0.8), mat="gloss", depth=9.0, radius=0.8)
        kit.add(name, "seal", S.bead(hole, "side", 1.0, 13.0, 3.6) if _covers(rest, door, hole) else K.EMPTY)
        if k == 0:
            # Painted corner panel that carries the mirror, with the black glass channel behind it.
            edge = lambda p, back=0.0: 790 + back + 0.55 * (p[:, 2] - 775) - p[:, 1]  # noqa: E731
            corner, inside = split(inside, edge, 0)
            corner = corner.moved(-1.5)
            kit.add(name, "paint", corner)
            kit.sheets.append((name, corner))
            bar, inside = split(inside, lambda p, edge=edge: edge(p, 14.0), 0)
            kit.add(name, "seal", bar.moved(-1.0))
            kit.add(name, "seal", hem(bar.moved(-1.0), 6.0, 0.8))
        for key in (("front",) if k == 0 else ("rear", "quarter")):
            pane, inside = split(inside, S.region(panes[key].buffer(-3), "side", outboard, 2.0), 0)
            kit.add("glass." + key, "solar", pane.moved(-4.5))
        kit.add(name, "seal", inside.moved(-2.5))
        leaf = trim.handle(kit, name, leaf, k == 0)
        paint_low(kit, name, leaf)
    return rest


def _covers(rest, door, hole):
    """Whether this section holds the whole window outline."""
    p = np.vstack([door.p, rest.p]) if len(door.t) else rest.p
    return len(p) and p[:, 1].min() < hole.bounds[0] - 20 and p[:, 1].max() > hole.bounds[2] + 20


def coloured(mesh):
    """Cut a panel at the accent strip: body colour, a black strip with bright edges, lower colour."""
    from .shape import PLAN

    if not len(mesh.t) or mesh.p[:, 2].min() > 160:
        return [("paint", mesh)]
    low, high = groove_band()
    place = lambda p: PLAN.at(np.abs(p[:, 0]), p[:, 1])  # noqa: E731
    out = []
    for mat, edge in (("paint", lambda p: p[:, 2] - high(place(p))), ("chrome", lambda p: p[:, 2] - high(place(p)) + BRIGHT),
                      ("trim", lambda p: p[:, 2] - low(place(p)) - BRIGHT), ("chrome", lambda p: p[:, 2] - low(place(p)))):  # fmt: skip
        part, mesh = split(mesh, edge, 0)
        out.append((mat, part))
    return [*out, ("lower", mesh)]


def paint_low(kit, name, mesh, **options):
    """Panel in body colour above the accent strip and in the second colour below it."""
    if not len(mesh.t):
        return
    before = len(kit.rows)
    kit.panel(name, mesh, **options)
    rows, kit.rows[before:] = kit.rows[before:], []
    for part, mat, m, copies in rows:
        for colour, piece in coloured(m) if mat == "paint" else [(mat, m)]:
            kit.add(part, colour, piece, copies)


# Centre line of the roof strips as (Y, X), from the corner of the windshield to the corner of the
# rear window. Five photos of both cars agree on it within about 15 mm.
ROOF_STRIP = monotone([[940, 541], [1070, 528], [1130, 519], [1200, 509], [1300, 497], [1400, 487], [1600, 478], [1900, 474], [2100, 477], [2200, 482], [2300, 487], [2400, 494], [2700, 506]])
STRIP_WIDTH = 18.0


def roof_strip(kit, rest):
    """Narrow painted strip in the joint between the roof and each side."""
    y = np.arange(850.0, 2761, 30)
    x, w = ROOF_STRIP(y), STRIP_WIDTH / 2
    band = poly(np.vstack([np.c_[x - w, y], np.c_[x + w, y][::-1]]))
    strip, rest = split(rest, S.region(band, "top", lambda p: p[:, 2] - 800, 2.0), 2.2)
    if len(strip.t):
        kit.panel("roofStrip", strip.moved(-1.0), depth=5.0, radius=0.8)
    return rest


def joint(rest):
    """Shallow line from the door to the corner of the trunk lid, below the rear pillar."""
    p = line("belt", 780.0)
    p = p[(p[:, 0] > mark("dloR")[0][1] + 4) & (p[:, 0] < mark("deckCorner")[0][1])]
    outline = sh.LineString(p).buffer(2.4)
    return relief(rest, S.region(outline, "side", outboard, 1.0), lambda d: -1.8 * smooth(d / 1.8), (0, 0.6, 1.2, 1.8))


def build(step=9.0, window=None):
    """All parts as (group, material, mesh, copies)."""
    kit = K.Kit(S, S.region(lower_outline(), "side", step=6.0))
    rest = S.skin(step, window)
    here = lambda a, b: window is None or (window[0] < b and window[1] > a)  # noqa: E731

    if here(-1120, -480):
        rest = trim.mouth(kit, rest)
    rest, _ = split(rest, kit.below, 0)
    rest = dress(rest)
    rest = strips(kit, rest)
    rest = glazing(kit, rest)
    if here(850, 2760):
        rest = roof_strip(kit, rest)
    if here(2600, 3080):
        rest = joint(rest)
    if here(-1120, -400):
        rest = lamps.head(kit, rest)
        rest = trim.grille(kit, rest)
    if here(-1000, 520):
        hood, rest = split(rest, S.region(hood_outline(), "top", lambda p: np.minimum(p[:, 2] - 330, 700 - p[:, 1])), 6.0)
        hood = S.placed(hood, body.lower)
        kit.panel("hood", hood)
        side = monotone(np.vstack([SEAM[:, ::-1], [[430, 800], [470, 797]]]))
        cover = lambda p: np.minimum(np.minimum(side(p[:, 1]) - p[:, 0], 500 - p[:, 1]), np.minimum(p[:, 1] - 150, p[:, 2] - 500))  # noqa: E731
        cowl, rest = split(rest, cover, 4.0)
        kit.add("cowl", "trim", cowl)
        kit.add("cowl", "trim", hem(cowl, 12.0, 1.0))
    if here(3300, 3960):
        rest = lamps.tail(kit, rest)
    if here(2850, 3960):
        lid, rest = split(rest, S.region(lid_outline(), "lid", lambda p: p[:, 1] - 2850), 6.0)
        lid = trim.lock(kit, lid)
        kit.panel("decklid", lid)
    if here(400, 2760):
        rest = doors(kit, rest)

    if here(-1120, -100):
        seam = line("fasciaSeam")
        # Above the lamp the fender and the hood meet, so the cover ends inside the lamp opening.
        front = np.vstack([[[-1400, -500], [-1400, 700], [-930, 700], [-900, 350], [seam[-1, 0] - 60, 345], [seam[-1, 0] - 4, 325]], seam[::-1], [[-100, seam[0, 1]], [-100, -500]]])
        fascia, rest = split(rest, S.region(poly(fair(front, corner=30)), "side"), 6.0)
        paint_low(kit, "fasciaFront", fascia)
    if here(2950, 3960):
        # The seam leaves the wheel opening, runs to the lamp and turns up to it. Behind
        # that, the cover ends at the lamps and the lid, which are already cut out.
        seam = line("bumperSeam")
        back = np.vstack([[[2900, seam[-1, 1]]], seam[::-1], [[seam[0, 0] + 4, 470], [seam[0, 0] + 60, 520], [4300, 520], [4300, -500], [2900, -500]]])
        fascia, rest = split(rest, S.region(poly(fair(back, corner=30)), "side", lambda p: p[:, 1] - 2900), 6.0)
        for side, copies in ((1, K.BUILT), (-1, K.MIRRORED)):
            paint_low(kit, "fasciaRear", badges.sunk_word(fascia, side), copies=copies)
        badges.lamp_badge(kit, lamps.sunk)
    if here(-800, 640):
        # The fender ends at the door and at the base of the windshield pillar.
        top = lambda p: 632 - 0.16 * (p[:, 1] - 480) - p[:, 2]  # noqa: E731
        fender, rest = split(rest, lambda p: np.minimum(np.minimum(640 - p[:, 1], top(p)), p[:, 2] + 62), 5.0)
        paint_low(kit, "fender", fender)
    sill_top = line("doorRear")[:, 1].min() + 2
    sill, rest = split(rest, lambda p: np.minimum(sill_top - p[:, 2], 2560 - p[:, 1]), 5.0)
    kit.panel("rocker", sill, mat="lower")
    if here(3000, 3260):
        # The fuel door is on the left only, so the two quarter panels differ.
        flap, left = split(rest, S.region(soft(poly(fair(line("fuelDoor"))), 24), "side", outboard), 5.0)
        kit.panel("fuelDoor", flap, depth=7.0, radius=1.2, copies=K.BUILT)
        paint_low(kit, "quarterRoof", left, copies=K.BUILT)
        paint_low(kit, "quarterRoof", rest, copies=K.MIRRORED)
    else:
        paint_low(kit, "quarterRoof", rest)

    upper = [m for k, m in kit.sheets if k in ("doorFront", "doorRear", "fender") and len(m.t)]
    trim.cabin(kit, [*upper, rest], backlight())
    if here(420, 760):
        badges.script(kit)
    if here(2450, 3150):
        badges.heater(kit, backlight(), SEAL + BORDER)
    if here(2850, 3060):
        badges.stop_lamp(kit)
    trim.underside(kit, window)
    for part in (trim.exhaust, trim.wipers):
        part(kit, window)
    if here(700, 900):
        mirror.build(kit)
    for name, mat, m in wheels.build():
        y = m.p[:, 1].mean()
        if here(y - 330, y + 330):
            kit.add("wheels." + name, mat, m)
    return kit.rows


CAR = Car(
    key="regal",
    name="regal-exterior",
    title="1997 1/2 and 1998 Regal GS sedan exterior study",
    folder=Path(__file__).parent,
    surface=SURFACE,
    build=build,
    palette=PALETTE,
    sections=(-1200.0, -70.0, 930.0, 1810.0, 2700.0, 4000.0),
    single=("wheels", "wheelhouse", "exhaust", "wipers", "crest", "fenderScript", "GS", "stopLamp"),
    hub_height=HUB_HEIGHT,
    pivot=PIVOT,
    depth={"headlamp": 95, "taillamp": 60, "platePocket": 80, "grille": 45, "intake": 60, "fogLamp": 80, "fasciaRear": 60, "fasciaFront": 26, "exhaust": 60,
           "mirror": 60, "windshield": 60, "backlight": 60, "wheels": 130, "decklid": 14, "doorFront": 14, "doorRear": 14},
    bores=trim.BORES,
)  # fmt: skip
__all__ = ["CAR", "PALETTE", "build"]
