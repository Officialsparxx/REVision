"""Rear cover and trim for the standard coupe. No license image or assumed underbody."""

import numpy as np
import shapely as sh
from scipy.interpolate import CubicSpline, PchipInterpolator

from vehicles.common.kit import ring_points
from vehicles.common.mesh import grid, join, tube, unit

from . import badges, shape
from .design import HERE, INCH, read
from .optics import BACK, dome, prismatic, return_wall, shrink
from .panels import boundary, brightwork, face, line, outline, paired, panel_area, rect

TAIL = outline([
    (3352, 380), (3361, 406), (3404, 436), (3495, 469), (3620, 492),
    (3768, 501), (3921, 502), (3981, 493), (4016, 467), (4028, 415),
    (4018, 378), (3988, 355), (3923, 350), (3707, 354), (3524, 356),
    (3401, 359), (3363, 366),
])
MARKER = rect(3276, 146, 115, 44, 5)
WELL = rect(shape.REAR, 66, 383, 176, 18)
KEY = sh.Point(shape.REAR, 411).buffer(15, quad_segs=40)
SCRIPT = badges.camaro(shape.REAR, 367, scale=1.38, spacing=21)


def lamps():
    """Rounded red outer field and the stacked clear/amber inboard pair."""
    aperture = shrink(TAIL, 0.074)
    # The break leans very slightly outward at the top of the reversing lens.
    split = sh.Polygon([(3754, 325), (4040, 325), (4040, 526), (3726, 526)])
    red = aperture.difference(split.buffer(5))
    # The LIG-111 face has a smooth red patch beside the black divider.
    # Its forward edge follows the lean of the clear and amber fields.
    smooth = red.intersection(sh.Polygon([(3660, 325), (3820, 325), (3820, 526), (3613, 526)]))
    fluted = red.difference(smooth)
    white = aperture.intersection(split).intersection(sh.box(3700, 426, 4100, 545))
    amber = aperture.intersection(split).intersection(sh.box(3700, 321, 4100, 418))
    white = white.buffer(-11).buffer(11)
    amber = amber.buffer(-8).buffer(8)
    fields = [
        ("running", fluted, "lampred", 9, 12),
        ("reverse", white, "silver", 7.5, 16),
        ("direction", amber, "signal", 6.8, 6.8),
    ]
    result = {
        "tailRim.gloss": return_wall(TAIL, [(0, -0.8), (0.016, 1), (0.035, 3.8), (0.066, 4.5),
                                             (0.083, 1), (0.09, -17)], BACK),
        "tailDivider.lampdark": face(aperture, -11, axis=BACK),
        "runningInset.lampred": face(smooth, -6.6, axis=BACK),
        "running.candy": dome(red, 1.7, 4.5, BACK),
        "reverse.outerlens": dome(white, 1.7, 4.5, BACK),
        "direction.citrine": dome(amber, 1.7, 4.5, BACK),
        "reflector.trim": return_wall(MARKER, [(0, 0), (0.035, -1.1), (0.06, -5)], [1, 0, 0]),
        "reflector.lampred": prismatic(shrink(MARKER, 0.04), -4.1, 4, 0.45, [1, 0, 0]),
        "reflector.candy": dome(shrink(MARKER, 0.035), 0, 1.4, [1, 0, 0], pitch=1.4),
    }
    for name, window, color, pitch, cross in fields:
        result[name + "." + color] = prismatic(window, -6.5, pitch, 1.05, BACK, cross)
    return result


def trim():
    """Centerline features appear once. Preserve the empty recess in all views."""
    parts = {
        "registrationLip.paint": return_wall(WELL, [(0, 0), (0.025, -1.8), (0.045, -6), (0.072, -32),
                                                     (0.095, -36)], BACK),
        "registrationWell.trim": face(shrink(WELL, 0.095), -36, axis=BACK),
        "tailScript.gloss": face(SCRIPT, -3, step=1.3, axis=BACK),
        "lockBase.gloss": face(KEY, -3.5, step=1.2, axis=BACK),
    }
    parts.update(brightwork(shrink(KEY, 0.21), "lockRing", "chrome", -3.5, 5, 1.2))
    parts.update(brightwork(rect(shape.REAR, 411, 3, 12, 1.1), "keyway", "liner", 1.6, 0.6, 0.75))
    return parts


def spoiler():
    """Low bridge at the hatch edge, with rolled ends flowing down into the quarters."""
    # Section chord and height vary across the hatch. The feet are exterior
    # returns only. The mounting lands and fastening pattern remain unknown.
    stations = [0, 200, 416, 570, 634, 682, 716, 751, 782]
    values = np.array([
        [3408, 3612, 686], [3405, 3608, 684], [3384, 3590, 677],
        [3356, 3550, 670], [3337, 3526, 663], [3311, 3497, 659],
        [3296, 3467, 649], [3280, 3420, 639], [3265, 3350, 616],
    ])
    x = np.linspace(-782, 782, 489)
    front, rear, z = PchipInterpolator(stations, values)(np.abs(x)).T
    # Closed airfoil around Y/Z, from the leading edge over the crown.
    controls = [(0, -13), (0.12, -6), (0.47, 0), (0.89, 0), (1, -6),
                (0.994, -24), (0.947, -43), (0.75, -53), (0.25, -39), (0.04, -23), (0, -13)]
    t = np.linspace(0, 1, len(controls))
    u, h = CubicSpline(t, controls, bc_type="periodic")(np.arange(124) / 124).T
    qy = front[:, None] + u * (rear - front)[:, None]
    qz = z[:, None] + h[None, :] * (1 + 0.47 * np.exp(-((np.abs(x)[:, None] - 685) / 65) ** 2))
    foil = grid(np.stack([np.broadcast_to(x[:, None], qy.shape), qy, qz], axis=-1), closed=True)

    # The standard high stop narrows along the lower edge of the bridge.
    w = np.linspace(-1, 1, 241)[:, None]
    a = np.linspace(0, 1, 43)[None, :]
    wing = PchipInterpolator(stations, values)

    def field(border, lift, rib):
        sx = w * (112 + 48 * a**1.6 + border)
        _, y, h = np.moveaxis(wing(np.abs(sx)), -1, 0)
        z = h - 62 + 53 * a + 8 * (1 - a) * w**8 + border * (2 * a - 1)
        y += lift + 4 * a * (1 - a) + rib * np.cos(sx * 1.2)
        return grid(np.stack([sx, y, z], axis=-1), flip=True)

    return {
        "bridge.paint": foil,
        "stopRim.lampdark": field(4.6, 2.7, 0),
        "stop.lampred": field(0, 4.8, 0.45),
        "stop.candy": field(0, 6.2, 0),
    }


def outlet():
    """Rolled, flattened exit only. The LS1 non-WU8 muffler and pipe run are absent."""
    def loop(y, w, h, r, z):
        xz = ring_points(sh.orient_polygons(rect(548, z, w, h, r)), 220)
        return np.c_[xz[:, 0], np.full(len(xz), y), xz[:, 1]]

    # From the exterior to the dark inner face. No welded joint is inferred.
    edge = [
        loop(3355, 145, 63, 22, -111), loop(3470, 199, 50, 11, -122),
        loop(3560, 209, 50, 10, -130), loop(3565, 208, 49, 9, -130),
        loop(3567, 205, 46, 8, -130), loop(3565, 201, 42, 7, -130),
        loop(3490, 193, 42, 7, -122),
    ]
    return {
        "outlet.steel": grid(edge, closed=True),
        "outletInside.liner": grid([edge[-1], loop(3355, 137, 55, 19, -111)], closed=True),
    }


def mast():
    """Right quarter only. Fixed mast length estimated from a 31-inch service alternative."""
    y = 3022
    z = shape.heights(y)[2] - 8
    base = shape.skin(y, z)
    p = base + np.c_[[0, 0, 0, -1, -1], [0, 0, 0, 0, 0], [0, 8, 13, 21, 29]]
    proxy = next(d["value"] for d in read(HERE / "body.json")["dimensions"] if d["id"] == "aerial")
    end = p[-1] + unit(np.array([-12, 10, 787])) * (INCH * proxy - 5)
    return {
        "aerialBase.trim": tube(p, [22, 21, 16, 10, 8], n=56),
        "aerial.gloss": join([tube([p[-1], end], [2.7, 1.55], n=24),
                             tube([end, end + [0, 0, 5]], [3, 2.5], n=24)]),
    }


def build():
    s = boundary(shape.QUARTER, shape.REAR)
    region = panel_area(s)
    for cut in (TAIL, MARKER, WELL, KEY, SCRIPT):
        region = region.difference(cut)
    # The actual edge between the molded bumper and upper cover.
    _, crease, _ = shape.heights(s)
    upper_edge = shape.heights(np.linspace(3980, shape.REAR, 145))[2]
    finish = np.linspace(3980, shape.REAR, 145)
    cover = {
        "skin.paint": face(region, step=3.4),
        "separation.seal": line(s, crease + 13, 0.1, 2.3, 0.9),
        "panelBreak.seal": line(finish, np.minimum(upper_edge - 36, 461), 0.3, 2.0, 0.8),
        **lamps(), **outlet(),
    }
    right = {**mast(), **badges.lettering(3710, 316, -1, 0.95, rear=True)}
    return {**paired(cover, right=right), **trim(), **spoiler()}
