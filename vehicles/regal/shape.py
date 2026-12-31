"""The outer surface, fitted to the readings. Negative is inside the body.

A wall runs around the car, a lid covers the hood and the deck, and glass and roof stand
on top. Every sheet passes the solved landmarks and the drawn profiles within their
accuracy. Photographed silhouettes then pull the crown and the corners into place.
Radii between the sheets are estimates.
"""

import json
from pathlib import Path

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

from ..common import surface as S
from ..common.cameras import Views
from .datums import HEIGHT, HUB_HEIGHT, NOSE, TAIL, WIDTH

HERE = Path(__file__).parent
EVIDENCE = json.loads((HERE / "evidence.json").read_text(encoding="utf-8"))
LANDMARKS = json.loads((HERE / "landmarks.json").read_text(encoding="utf-8"))
VIEWS = Views(EVIDENCE)
SIDE = np.array(LANDMARKS["side_camera"])
FLOOR = -290.0


def mark(name):
    q = LANDMARKS["points"][name]
    return np.array(q["at"], dtype=float), np.array(q["sd"], dtype=float)


def marks(*names):
    """Landmarks by name. A name without a number takes the whole numbered series."""
    out = []
    for name in names:
        found = [n for n in LANDMARKS["points"] if n == name or (n.rstrip("0123456789") == name and n != name)]
        if not found:
            raise KeyError(name)
        out += [mark(n) for n in found]
    return np.array([p for p, _ in out]), np.array([sd for _, sd in out])


def drawn(name, x=0.0, step=12.0):
    """Curve of the side drawing as (Y, Z) at a distance x from the centre plane, evenly spaced."""
    p = VIEWS.from_side(SIDE, np.array(EVIDENCE["curves"][name]), x)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    t = np.linspace(0, d[-1], max(int(d[-1] / step), 2))
    return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]


def profile(name, low=None, high=None, axis=1):
    """Drawn silhouette on the centre plane as points in space."""
    p = drawn(name)
    keep = np.ones(len(p), dtype=bool)
    if low is not None:
        keep &= p[:, axis] > low
    if high is not None:
        keep &= p[:, axis] < high
    return np.c_[0 * p[keep, 0], p[keep]]


def crossing(first, second, x):
    """Point (x, Y, Z) that lies on two photographed edges at a distance x from the centre plane."""
    lines = []
    for name in (first, second):
        q = next(q for q in EVIDENCE["outlines"] if q["name"] == name)
        px = np.array(sh.LineString(q["pixels"]).segmentize(3.0).coords)
        eye, d = VIEWS.ray(LANDMARKS["cameras"][q["view"]], px, q["view"])
        eye, d = eye * [q["sign"], 1, 1], d * [q["sign"], 1, 1]
        lines.append(sh.LineString((eye + d * ((x - eye[0]) / d[:, 0])[:, None])[:, 1:]))
    a, b = sh.get_coordinates(sh.shortest_line(*lines))
    return np.r_[x, (a + b) / 2]


# ---- readings for each sheet ----------------------------------------------------------

# Reference outline seen from above, roughly along the accent line.
PLAN = S.Plan(
    [(0, -1080), (200, -1066), (400, -1012), (600, -905), (760, -730), (860, -520), (897, -200), (906, 300), (908, 1000),
     (908, 2000), (903, 2769), (884, 3150), (840, 3440), (740, 3680), (560, 3820), (300, 3885), (0, 3896)]
)  # fmt: skip


class Shelf:
    """The wall sheet plus the drawn shelf between the rear bumper and the lamps.

    The sheet alone is too smooth for the sharp corner under the lamps. The drawing gives its
    depth below an even rear face by height. Around the corner of the car it fades out, because
    the solved lamp tip lies flush with the quarter panel.
    """

    LOW, HIGH, STEP = 230.0, 632.0, 2.0

    def __init__(self, sheet=None):
        self.sheet = sheet

    @classmethod
    def fitted(cls, q):
        """Shelf and sheet that together pass the readings q."""
        q = np.array(q, dtype=float)
        q[:, 2] -= cls().step(q[:, 0], q[:, 1])[0]
        return cls(S.Sheet((-300, -340), (PLAN.length + 300, 760), (120, 60), q, (7, 2.5), [(0, 0.0), (0, PLAN.length)]))

    @classmethod
    def read(cls):
        p = np.vstack([drawn(k, 0.0, 2.0) for k in ("tail", "ledge", "lampEnd", "panel")])
        p = p[(p[:, 1] > 200) & (p[:, 0] > 3700)]
        p = p[np.argsort(p[:, 1], kind="stable")]
        z = np.arange(cls.LOW, cls.HIGH, cls.STEP)
        y = np.interp(z, p[:, 1], p[:, 0])
        t = np.clip((z - 260) / 360, 0, 1)
        deep = y - (y[0] + (y[-1] - y[0]) * t**3 * (10 - 15 * t + 6 * t**2))
        deep = gaussian_filter1d(deep * S.smooth((z - z[0]) / 30) * S.smooth((z[-1] - z) / 30), 1.6)
        cls.z, cls.deep, cls.slope = z, deep, np.gradient(deep, cls.STEP)

    def step(self, s, z):
        """Offset of the shelf at a length around the car and a height, with its slopes.

        It ends at the tip of the lamp. The outlines of the far corner in three photos agree.
        """
        t = np.clip((PLAN.length - s - 500) / 450, 0, 1)
        fade, turn = 1 - t * t * (3 - 2 * t), 6 * t * (1 - t) / 450
        d = np.interp(z, self.z, self.deep, 0, 0)
        return d * fade, d * turn, np.interp(z, self.z, self.slope, 0, 0) * fade

    def __call__(self, s, z, slopes=False):
        s, z = np.broadcast_arrays(s, z)
        own, more = self.sheet(s, z, slopes), self.step(s, z)
        return [a + b for a, b in zip(own, more)] if slopes else own + more[0]


Shelf.read()


class Creased:
    """The lid sheet plus the soft crease that runs along each side of the hood.

    Its line comes from the highlights in the front photos. The height is an estimate.
    """

    RISE = 3.0

    def __init__(self, sheet):
        self.sheet = sheet

    def step(self, x, y):
        inside = 0.97 * (795 - 0.2475 * (300 - y) - np.abs(x))
        ends = S.smooth((y + 960) / 160) * (1 - S.smooth((y - 340) / 160))
        return self.RISE * S.smooth(inside / 60) * (1 - S.smooth((inside - 60) / 280)) * ends

    def __call__(self, x, y, slopes=False):
        own, more = self.sheet(x, y, slopes), self.step(x, y)
        if not slopes:
            return own + more
        turn = [(self.step(x + a, y + b) - self.step(x - a, y - b)) / 2 for a, b in ((1.0, 0.0), (0.0, 1.0))]
        return [a + b for a, b in zip(own, (more, *turn))]


def across(p, sd, n, floor):
    """Accuracy along a direction n, never better than the floor."""
    return np.maximum(np.sqrt(((sd * n) ** 2).sum(1)), floor)


def rows_for(sheet, p, sd, out=0.0):
    """Sheet data from points in space: place on the sheet, value there, accuracy, the point and its depth."""
    p = np.abs(p * [1, 0, 0]) + p * [0, 1, 1]
    if sheet == "wall":
        q = PLAN.readings(p, sd)
    elif sheet == "glass":
        q = np.c_[p[:, 1], p[:, 2], p[:, 0], np.broadcast_to(sd, len(p))]
    else:
        q = np.c_[p, np.broadcast_to(sd, len(p))]
    return np.c_[q, p, np.broadcast_to(out, len(p))]


def brow():
    """Front edge of the hood above each lamp, from the upper edge of the glass in two photos."""
    return np.array([crossing("lampTopHigh", "lampTopFront", x) + [0, -1, 3] for x in (460.0, 510.0, 560.0, 610.0, 660.0, 705.0)])


def corners():
    """Wall at the edges of the bumper strips, each from a level photo and one that looks down on it.

    In front, the left side, the right side and a third photo agree within 3 mm, and so does the
    outline in the side photos. The rear photo is less steep. Two millimetres of reading error move
    its corner by about 15 mm, so its rows count less than the outlines of the far corners.
    """
    front = [("stripFrontTop40", "stripFrontTop20"), ("stripFrontTop40r", "stripFrontTop20r"), ("stripFrontTop40", "stripFrontTop19")]
    rear = [("stripRearTop35r", "stripRearTop26"), ("stripRearLow35r", "stripRearLow26")]
    return [
        rows_for("wall", np.array([crossing(a, b, float(x)) for x in at]), sd)
        for pairs, at, sd in ((front, range(330, 680, 40), 8.0), (rear, range(380, 750, 40), 20.0))
        for a, b in pairs
    ]


def wall_data():
    rows = corners()
    for names, floor, out in (
        (("accFup", "accFlow", "accR", "doorFacc", "seamAcc", "doorRacc", "accSideR"), 4, 0),
        # The level accent line gives its depth only through its height in the picture.
        (("accent", "accRear"), 18, 0),
        (("lip",), 6, 0),
        (("stripTip", "stripRtip", "moldF", "moldR"), 5, 0),
        # These two lie on the rounded inner ends of the strips, some way out from the bumper.
        (("stripIn", "stripRin"), 15, 0),
        # Lens and lamp edges sit a few millimetres below the paint around them.
        (("lampTip", "ambTop", "ambLow", "splitTop", "splitLow", "recessIn", "tailTip"), 6, 3),
        # Five or six photos of both cars place the joint through the tail lamp and the seam above it within 4 mm.
        (("gapTop", "gapLow"), 3, 3),
        (("lidRear", "lidHalf"), 3, 0),
        # The grille opening lies in the face above the bumper. The lamp glass does not: its
        # inner end sits about 100 mm deeper, see lamps.py.
        (("grilleL",), 6, 0),
        (("fasciaSeamTop", "fasciaCorner", "fasciaArch", "handleF", "handleR", "seamMold", "seamLow", "doorFlow"), 4, 0),
        (("quarterArch", "quarterCorner", "fuelF", "fuelR", "fuelT", "fuelB", "archRlow", "recessTop"), 5, 0),
        (("archF", "archR", "seamMid", "seamFront", "seamRear"), 6, 0),
        (("hoodFront", "lampTop", "hoodLamp"), 8, 0),
    ):
        p, sd = marks(*names)
        s = PLAN.at(p[:, 0], p[:, 1])
        k = np.searchsorted(PLAN.along, s).clip(1, len(PLAN.line) - 1)
        way = S.unit(PLAN.line[k] - PLAN.line[k - 1])
        sd = across(p, sd, np.c_[way[:, 1], -way[:, 0], 0 * s], floor)
        rows.append(rows_for("wall", p[sd < 60], sd[sd < 60], out))
    chin = profile("chin", -100)
    lip = profile("deck", 3778, None, 0)
    ends = [profile("nose", None, 425), chin[chin[:, 1] < -950], profile("lampEnd"), profile("ledge"), profile("tail", -60), profile("panel"), lip]
    rows.append(rows_for("wall", np.vstack(ends), 5.0))
    # Between grille and corner lamp the hood ends just above the glass, almost straight in plan.
    rows.append(rows_for("wall", brow(), 3.0))
    # The drawn end of the car is its outline, so nothing beside the centre may stand further
    # back. The rear face keeps its offset from the plan outline over the middle 400 mm.
    middle = rows_for("wall", np.vstack(ends[2:]), 7.0)
    for aside in (70.0, 140.0, 200.0):
        rows.append(middle - np.eye(8)[0] * aside)
    return np.vstack(rows)


def lid_data():
    p, sd = marks("hoodSeam", "hoodLamp", "hoodRear")
    rows = [rows_for("lid", p, sd[:, 2].clip(4))]
    p, sd = marks("hoodFront")
    rows.append(rows_for("lid", p, (sd[:, 2] + 0.5 * sd[:, 1].clip(0, 30)).clip(8)))
    rows.append(rows_for("lid", brow(), 3.0))
    rows.append(rows_for("lid", profile("nose", 425), 4.0))
    rows.append(rows_for("lid", profile("deck", None, 3770, 0), 4.0))
    # The drawn deck edge runs about where the rear drawing shows the lid seam.
    edge = drawn("deckSide", 690.0)
    edge = edge[(edge[:, 0] > 3080) & (edge[:, 0] < 3760)]
    rows.append(rows_for("lid", np.c_[np.interp(edge[:, 0], [3080, 3760], [700, 610]), edge], 5.0))
    p, sd = marks("deckCorner", "backLow", "deckLip")
    rows.append(rows_for("lid", p, (sd[:, 2] + 0.1 * sd[:, 1].clip(0, 100)).clip(6)))
    p, sd = marks("lidTurn", "lidLine", "lidRear")
    rows.append(rows_for("lid", p, sd[:, 2].clip(3)))
    # Between the hood and the deck the lid only carries the belt.
    belt = drawn("belt", 810.0, 60.0)
    belt = belt[(belt[:, 0] > 560) & (belt[:, 0] < 2700)]
    for x in (0, 400, 800):
        rows.append(rows_for("lid", np.c_[np.full(len(belt), float(x)), belt[:, 0], belt[:, 1] + 6], 8.0))
    return np.vstack(rows)


def window_edges(count=7):
    """Side edges of both windows, evenly spaced along smooth lines through the solved points.

    They run where the side of the cabin turns into the roof, so both sheets have to know them.
    """
    out = []
    for name in ("wsEdge", "backEdge"):
        p, _ = marks(name)
        p = p[np.argsort(p[:, 2])]
        z = np.linspace(p[0, 2], p[-1, 2], count)
        out.append(np.c_[PchipInterpolator(p[:, 2], p[:, :2])(z), z])
    return np.vstack(out)


def glass_data():
    p, sd = marks("doorTop", "belt", "dloRear", "dloR", "quarterLow", "quarterTop", "rearGlassLow", "rearGlassTop", "frontGlassLow", "frontGlassTop")
    firm = sd[:, 0] < 60
    return np.vstack([rows_for("glass", p[firm], sd[firm, 0].clip(4)), rows_for("glass", window_edges(), 2.5)])


def roof_data():
    line = np.vstack([profile("windshield"), profile("roof"), profile("backlight")])
    # The drawn roof line and the documented height share the difference.
    line[:, 2] += (HEIGHT - HUB_HEIGHT - line[:, 2].max()) * S.smooth((line[:, 2] - 800) / 200)
    p, sd = marks("wsLow", "backLow")
    sd = sd[:, 2] + 0.45 * sd[:, 1].clip(0, 40) + 0.3 * sd[:, 0].clip(0, 40)
    # The strips along the roof and the upper window corners carry its height out to the sides.
    q, wide = marks("roofStrip", "wsTop", "backTop")
    firm = (wide[:, 0] < 60) & (wide[:, 2] < 15)
    level = (wide[:, 2] + 0.2 * wide[:, 0]).clip(4)
    # Between the drawn centre line and those points the roof is an even arc. Estimated.
    centre = np.interp(q[firm, 1], *line[np.argsort(line[:, 1], kind="stable")][:, 1:].T)
    arc = [np.c_[t * q[firm, 0], q[firm, 1], centre + (q[firm, 2] - centre) * t * t] for t in (0.35, 0.65, 0.85)]
    # Behind the rear window the sheet runs on down inside the trunk.
    below = np.array([[x, y, z] for x in (0, 350, 700) for y, z in ((3250, 600), (3450, 440), (3700, 220), (3950, 0))], dtype=float)
    rows = [(line, 4.0), (p, sd.clip(6)), (window_edges(), 2.5), (q[firm], level[firm]), (np.vstack(arc), 6.0), (below, 15.0)]
    return np.vstack([rows_for("roof", a, b) for a, b in rows])


# ---- sheets ---------------------------------------------------------------------------

DATA = dict(wall=wall_data(), lid=lid_data(), glass=glass_data(), roof=roof_data())
MAKE = dict(
    wall=Shelf.fitted,
    lid=lambda q: Creased(S.Sheet((-1000, -1150), (1000, 3950), (120, 120), q, (6, 5), [(0, 0.0)])),
    glass=lambda q: S.Sheet((100, 480), (3300, 1140), (200, 80), q, (10, 6)),
    roof=lambda q: S.Sheet((-1000, -100), (1000, 4100), (120, 100), q, (6, 4), [(0, 0.0)]),
)

shoulder = S.monotone(
    [[-1100, 40], [-945, 38], [-905, 20], [-870, 12], [-770, 12], [-700, 28], [-600, 46], [-500, 60], [100, 60], [420, 35], [700, 16], [2500, 16], [2750, 45], [3050, 70], [3450, 55], [3620, 22], [3720, 11], [3800, 10]]
)
RAIL = 48.0
FILLET = 9.0


def assemble(sheets):
    """Body function for x >= 0 from the four sheets."""
    side, top, glass, roof = S.wall(PLAN, sheets["wall"]), S.lid(sheets["lid"]), S.flank(sheets["glass"]), S.lid(sheets["roof"])

    def lower(x, y, z):
        return np.maximum(S.eased(side(x, y, z), top(x, y, z), shoulder(y)), FLOOR - z)

    def cabin(x, y, z):
        # Below the belt the cabin volume leans inward and ends inside the lower body.
        inward = 0.7 * np.maximum(590 - z, 0)
        return np.maximum(S.eased(glass(x, y, z) + inward, roof(x, y, z), RAIL), np.maximum(520 - z, y - 3240))

    def body(x, y, z):
        return S.smin(lower(x, y, z), cabin(x, y, z), FILLET)

    body.lower, body.cabin, body.parts = lower, cabin, dict(wall=side, lid=top, glass=glass, roof=roof)
    return body


BOX = (NOSE, TAIL, WIDTH, -300.0, HEIGHT - HUB_HEIGHT + 40)


def on_strip(p, margin=5.0):
    """Whether points lie at the height of a bumper strip, about 56 mm high with a rounded foot."""
    x, y = np.abs(p[:, 0]), p[:, 1]
    front, rear = (y < -430) & (x > 285), (y > 3180) & (x > 212)
    middle = np.where(front, np.interp(x, [294, 550], [192, 200]), np.interp(x, [222, 500], [289, 281.5]))
    off = p[:, 2] - middle
    return (front | rear) & (off < 28 + margin) & (off > np.where(front, -47, -33) - margin)


def steadied(q):
    """Picture places of an outline, less the miss of the camera at that end of the car.

    A far corner lies near the edge of its picture, where few points hold the camera. Those read
    beside it show how far it is off. One of them counts by about half, several almost in full.
    """
    pixels = np.array(q["pixels"], dtype=float)
    if "beside" not in q:
        return pixels
    low, high = q["beside"]
    camera, points = np.array(LANDMARKS["cameras"][q["view"]]), LANDMARKS["points"]
    miss = [
        np.array(uv) - VIEWS.photo(camera, np.array([points[n]["at"]]) * [sign, 1, 1], view)[0]
        for view, sign, n, *uv in (r[:5] for r in EVIDENCE["points"])
        if view == q["view"] and sign == q["sign"] and low < points[n]["at"][1] < high
    ]
    return pixels - np.sum(miss, axis=0) / (len(miss) + 0.75) if miss else pixels


def tangents(body, name=None):
    """Where each photographed outline passes the body, with the gap there."""
    surface = S.Surface(body, BOX, VIEWS, LANDMARKS)
    chosen = [q for q in EVIDENCE["silhouettes"] if name in (None, q["name"])]
    return [(q["name"], q["view"], *surface.passing(q["view"], steadied(q)), q.get("sd", 10.0)) for q in chosen]


def pulled(body):
    """Outline points as extra readings for the sheets that form the outline there.

    The brochure photos show a few millimetres per pixel at best, the listing photos about two.
    """
    extra = {k: [np.zeros((0, 8))] for k in DATA}
    for _, _, p, gap, sd in tangents(body):
        near = np.abs(gap) < 120
        # The bumper strips stand proud of the sheet, so the outline at their height says
        # nothing about it. Errors along one outline go together: it counts as twelve readings.
        near &= ~on_strip(p)
        sd = sd * np.sqrt(max(near.sum() / 12, 1))
        for k in extra:
            extra[k].append(rows_for(k, p[near], sd))
    return {k: np.vstack(v) for k, v in extra.items()}


def corrected(k, q, body):
    """Allow for depth below the paint and for the rounding between sheets.

    A rounded edge lies inside both sheets that form it, so each has to pass further out.
    A reading counts for a sheet only as far as that sheet forms the surface there.
    """
    p = q[:, 4:7]
    f, partner = body.parts[k], body.parts[dict(wall="lid", lid="wall", glass="roof", roof="glass")[k]]
    own, other = f(*p.T), partner(*p.T)
    r = shoulder(p[:, 1]) if k in ("wall", "lid") else RAIL
    part = S.share(own, other, r)
    # The surface belongs to whichever volume reaches further out there.
    mine, theirs = (body.lower, body.cabin) if k in ("wall", "lid") else (body.cabin, body.lower)
    use = (part > 0.2) & (mine(*p.T) < theirs(*p.T) + 25)
    q = q[use].copy()
    out = (S.eased(own, other, r) - own)[use] + q[:, 7]
    # The offset is normal to the sheet, its value is measured along one axis.
    if k != "wall":
        h = np.eye(3)[0 if k == "glass" else 2]
        out = out * 2 / np.abs(f(*(p[use] + h).T) - f(*(p[use] - h).T)).clip(0.8, 2)
    q[:, 2] += out
    q[:, 3] /= part[use]
    return q


def fit(rounds=5):
    """Sheets from the landmarks, then again with rounded edges and photographed outlines."""
    sheets = {k: make(DATA[k]) for k, make in MAKE.items()}
    for _ in range(rounds):
        shape = assemble(sheets)
        extra = pulled(shape)
        sheets = {k: make(corrected(k, np.vstack([DATA[k], extra[k]]), shape)) for k, make in MAKE.items()}
    return sheets


def hood_edge(x):
    """Rear edge of the hood. Its ends are solved from the photos, the middle is drawn."""
    return 145 + 179 * (np.abs(x) / 803) ** 2


def cowl_floor(x):
    return 590 - 24 * S.smooth(np.abs(x) / 700)


# Last few millimetres to the documented width and length. The readings alone leave each side
# 2.9 mm too wide at the rear wheel, the nose 1.6 mm and the strips on the rear bumper 5.3 mm short.
SIDES, FORE, AFT = 2.9, 1.6, 5.3


def to_size(f):
    """The same volume, moved outward or inward at its ends. The move fades out within 250 mm."""

    def g(x, y, z):
        fore, aft = S.smooth((-y - 700) / 250), S.smooth((y - 3450) / 250)
        return f(x + SIDES * S.smooth((x - 650) / 200), y + FORE * fore - AFT * aft, z)

    return g


def opened(shape):
    """Two hollows that no sheet can follow.

    The trough between the hood and the windshield: the low photos show no gap there, so the
    glass must run on below the rear edge of the hood. Its depth is an estimate. The tray in
    the bumper below the plate: its rear edge and walls are read from the straight rear photo.
    """

    lower, cabin = to_size(shape.lower), to_size(shape.cabin)

    def f(x, y, z):
        x = np.abs(x)
        trough = np.minimum(np.minimum(y - hood_edge(x) - 8, 560 - y), np.minimum(z - cowl_floor(x), 786 - x))
        tray = np.minimum(np.minimum(0.78 * (148 + 0.8 * (z - 327) - x), z - 333 + 0.087 * np.clip(y - 3775, 0, 200)), y - 3690)
        low = np.maximum(lower(x, y, z), trough)
        # Between the lamps the tray opens upward into the plate recess, beside it into the gap
        # below the glass.
        gap = np.maximum(np.minimum(177 - x, 386 - z), np.minimum(192 - x, 377.5 - z))
        gap = np.minimum(gap, np.minimum(z - 362, y - 3690))
        return S.smin(S.smax(low, np.maximum(np.minimum(tray, 373 - z), gap), 5.0), cabin(x, y, z), FILLET)

    f.lower = lower
    return f


SHEETS = fit()
body = opened(assemble(SHEETS))
SURFACE = S.Surface(body, BOX, VIEWS, LANDMARKS)
# Views that unroll the surface: nose and tail around the vertical axis (length, Z), lid
# around the car's width (X, length).
SURFACE.rolls = {
    "nose": S.Roll(SURFACE, (0, -205, 0), (0, -1, 0), (1, 0, 0), 2, 280, (0, 100)),
    "tail": S.Roll(SURFACE, (0, 3230, 0), (0, 1, 0), (1, 0, 0), 2, 470, (0, 122)),
    "lid": S.Roll(SURFACE, (0, 3400, 300), (0, 0, 1), (0, 1, 0), 0, 0, (-62, 88)),
}
_LINES = {}


def line(name, x=880.0, step=12.0):
    """Drawn curve wrapped onto the body, as (Y, Z). The drawing is a view from 18 m, so depth matters."""
    key = name, x, step
    if key not in _LINES:
        uv = np.array(EVIDENCE["curves"][name])
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(uv, axis=0).T))]
        t = np.unique(np.r_[np.linspace(0, d[-1], max(int(d[-1] * 19.5 / step), 2)), d[:: max(1, len(d) // 12)], d[-1]])
        uv = np.c_[np.interp(t, d, uv[:, 0]), np.interp(t, d, uv[:, 1])]
        far = np.full(len(uv), x)
        for _ in range(3):
            q = VIEWS.from_side(SIDE, uv, far)
            far = SURFACE.lift(q, "side")[:, 0]
        _LINES[key] = VIEWS.from_side(SIDE, uv, far)
    return _LINES[key]


def averaged(name, view, centre):
    """Numbered outlines of one edge, read in photos of both cars, as one line in a flat view."""
    names = [n for n in SURFACE.outlines if n.rstrip("0123456789") == name]
    return S.gathered([SURFACE.flat(SURFACE.traced(n), view) for n in names], centre)


def trace(name, view, sign):
    """A traced photo edge placed on the body."""
    q = next(q for q in EVIDENCE["lines"] if (q["name"], q["view"], q["sign"]) == (name, view, sign))
    return SURFACE.seen(view, q["pixels"], sign)
