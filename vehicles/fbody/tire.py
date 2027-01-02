"""Unloaded P245/50ZR16. RS-A family appearance, no OE mold or service markings.

Keep the project's bead and sidewall section. Each zone between the four main
grooves gets its own repeated pattern in (axial, arc length) coordinates. The
same physical outside shoulder faces outboard on all four instances.
"""

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from cabin.riviera97.typeface import lettering
from vehicles.common.kit import revolve, tire
from vehicles.common.mesh import Mesh, edge_frame, join, oriented, refine, ribbon, unit

from .design import D, INCH
from .profiles import flat

R = D["radius"]
DEPTH = D["grooveDepth"] * INCH
TURNS = 936
ZONES = ("inboard", "innerRib", "center", "outerRib", "outboard")
# Left to right in the tread reference. The outer two blocks differ deliberately.
BANDS = (
    (-104.5, -55, 4.5, 0.12), (-47, -19, 2.1, 0.61), (-13, 12, 1.5, 0.04),
    (18, 45.5, 2.8, 0.41), (54.5, 104.5, 4.8, 0.79),
)
CROWN = PchipInterpolator(
    [0, 8, 45, 62, 75, 86.5, 99.5, 108.5],
    R - np.array([0, 0, 0.4, 0.6, 0.9, 2, 7, 18]),
)
DEPRESS = PchipInterpolator([0, 86.5, 99.5, 104.5, 108.5], [DEPTH, DEPTH, 3.8, 1.2, 0])


def periods():
    """Three estimated pitch lengths. Close one full circle, independent of the zone phase."""
    order = np.array([0, 1, -1, 0, -1, 1, 1, 0, -1, 1, 0, -1])
    count = D["pitches"]
    if count % len(order):
        raise ValueError("Adjust the repeating pitch sequence first")
    return (1 + 0.08 * np.tile(order, count // len(order))) * (2 * np.pi * R / count)


def land(zone, length):
    """Developed top contour. Open notches stop inside each block and leave a rubber bridge."""
    a, b, gap, _ = BANDS[zone]
    # Path of one transverse groove, including the bend at the outer shoulder.
    line = np.array((
        [(a, -3), (-91, -1), (-73, 1), (-67, 4), (b, 4)],
        [(a, -7), (-32, -1), (b, 7)],
        [(a, 5), (0, 1), (b, -6)],
        [(a, -5), (30, 1), (35, 1), (b, 7)],
        [(a, -1), (65, -1), (70, 2), (94, 3), (b, 7)],
    )[zone], float)
    top = sh.Polygon(np.vstack([line + [0, gap / 2], line[::-1] + [0, length - gap / 2]]))
    slots = (
        [(0.27, [(-106, -3), (-80, 0), (-70, 0)]),
         (0.51, [(-103, -3), (-79, 0), (-69, 0), (-69, 4), (-54, 4)]),
         (0.76, [(-106, -3), (-80, 0), (-73, 0)])],
        [(0.29, [(-48, -7), (-32, -1), (-25, 3)]),
         (0.51, [(-43, -5), (-33, -1), (-30, 3), (-18, 7)]),
         (0.76, [(-48, -7), (-31, -1), (-26, 3)])],
        [(0.25, [(-14, 5), (-4, 2), (2, 0)]),
         (0.46, [(-9, 4), (4, 0), (4, -3), (13, -6)]),
         (0.72, [(-14, 5), (-1, 2), (6, -2)])],
        [(0.48, [(17, -5), (28, 0), (28, 3), (35, 3), (42, 7)]),
         (0.75, [(31, 1), (38, 2), (47, 7)])],
        [(0.48, [(53, -1), (66, -1), (66, 2), (91, 3), (102, 6)])],
    )[zone]
    for fraction, path in slots:
        cut = sh.LineString(np.array(path) + [0, fraction * length])
        top = top.difference(cut.buffer(0.58, quad_segs=4))
    contour = top.buffer(-0.43, quad_segs=4).buffer(0.43, quad_segs=4).simplify(0.005)
    if contour.geom_type != "Polygon" or not contour.is_valid or contour.is_empty:
        raise ValueError(f"Broken rubber land in zone {zone}")
    return sh.segmentize(contour, 2.4)


def subdivide(mesh, limit):
    """Split long chords before projecting to the crown or wrapped sidewall."""
    for _ in range(8):
        q = mesh.p[mesh.t]
        long = (np.linalg.norm(q - np.roll(q, 1, axis=1), axis=2) > limit).any(1)
        if not long.any():
            return mesh
        mesh = refine(mesh, long)
    raise ValueError("Tire subdivision did not converge")


def block(zone, length):
    # Offset from zero so edge_frame also keeps edges that cross the tire midplane.
    top = subdivide(flat(land(zone, length), 1), 4.2)
    edges, p, n, out = edge_frame(top)
    rows, tilt = [], []
    for angle in np.linspace(0, np.pi / 2, 4):
        c, s = np.cos(angle), np.sin(angle)
        rows.append(p + 0.18 * (out * s - n * (1 - c)))
        tilt.append(n * c + out * s)
    bottom = rows[-1].copy()
    bottom[:, 0] = 1 - DEPRESS(abs(bottom[:, 1])) - 0.12
    mesh = join([top, ribbon(edges, [*rows, bottom], [*tilt, out])])
    level, x, arc = mesh.p.T
    radius = CROWN(abs(x)) + (level - 1)
    c, s = np.cos(arc / R), np.sin(arc / R)
    # Inverse-transpose action of the unrolled to cylindrical map.
    radial, axial, along = mesh.n.T
    axial = axial - radial * CROWN(abs(x), 1) * np.sign(x)
    tangent = along * R / radius
    normals = unit(np.c_[axial, radial * c - tangent * s, radial * s + tangent * c])
    return Mesh(np.c_[x, radius * c, radius * s], normals, mesh.t[:, ::-1])


def tread(zone):
    lengths = periods()
    offset = BANDS[zone][-1]
    phase = np.r_[0, np.cumsum(lengths[:-1])]
    masters = {period: block(zone, period) for period in np.unique(lengths)}
    for arc, length in zip(phase + offset * lengths.mean(), lengths, strict=True):
        c, s = np.cos(arc / R), np.sin(arc / R)
        rot = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
        m = masters[length]
        yield Mesh(m.p @ rot, m.n @ rot, m.t)


def sidewall():
    """Read the original section directly at azimuth zero. Keep every sidewall vertex."""
    bead = D["beadWidth"] * INCH / 2
    common = tire(D["section"], R, D["rim"] * INCH / 2, bead, D["lip"], turns=TURNS)
    outline = common.p[::TURNS + 1, :2]
    shoulder = D["section"] / 2 - 14
    i, j = np.flatnonzero(np.isclose(abs(outline[:, 0]), shoulder, rtol=0, atol=1e-8))
    if not np.allclose(outline[[i, j]], [[-108.5, R - 18], [108.5, R - 18]]):
        raise ValueError("Shared tire section changed at the tread transition")
    x = np.linspace(-shoulder, shoulder, 129)[1:-1]
    bed = np.c_[x, CROWN(abs(x)) - DEPRESS(abs(x))]
    section = np.vstack([outline[:i + 1], bed, outline[j:]])
    return revolve(section, TURNS, flip=True), outline[j:]


def relief(section):
    """Original Riviera strokes wrapped over the common section. Plain raised black letters."""
    rr, xx = section[::-1, 1], section[::-1, 0]
    select = rr >= 230
    rr, xx = rr[select], xx[select]
    if not np.all(np.diff(rr) > 0):
        raise ValueError("Sidewall has a return in the lettering band")
    legends = []
    for text, angle, h, aspect, weight in (
        ("EAGLE RS-A", np.pi / 2, 26, 0.82, 0.19),
        ("GOODYEAR", -np.pi / 2, 28, 0.91, 0.2),
        ("P245/50ZR16", np.pi, 11, 0.68, 0.145),
    ):
        uv, faces = lettering(text, h, aspect, weight)
        top = Mesh(np.c_[np.ones(len(uv)), uv], np.tile([1., 0., 0.], (len(uv), 1)), faces)
        top = subdivide(top, 4.5)
        edges, p, n, out = edge_frame(top)
        m = join([top, ribbon(edges, [p, p - n], [out, out])])
        level, u, v = m.p.T
        radius = 267 + v
        theta = angle - (u + 0.16 * v) / 267
        c, s = np.cos(theta), np.sin(theta)
        x = np.interp(radius, rr, xx) + level - 0.23
        dx = (np.interp(radius + 0.1, rr, xx) - np.interp(radius - 0.1, rr, xx)) * 5
        axial, across, height = m.n.T
        radial = height - dx * axial - 0.16 * across
        tangent = -267 * across / radius
        norm = unit(np.c_[axial, radial * c - tangent * s, radial * s + tangent * c])
        legends.append(oriented(Mesh(np.c_[x, radius * c, radius * s], norm, m.t)))
    rings = []
    for radius in (236, 239, 292, 293.6):
        arc = np.linspace(-np.pi / 2, np.pi / 2, 10)
        r = radius + 0.54 * np.sin(arc)
        x = np.interp(r, rr, xx) - 0.15 + 0.55 * np.cos(arc)
        rings.append(revolve(np.c_[x, r], TURNS))
    return join([*legends, *rings])


def build():
    base, side = sidewall()
    parts = {"casing.tire": base, "sidewallLegend.tire": relief(side)}
    for i, name in enumerate(ZONES):
        parts[f"tread.{name}.tire"] = join(tread(i))
    return parts
