"""1997 door mirror study, in millimetres. Preserve the sail, arm and front of each housing.

The old implicit surface crossed itself where the thin rim met the glass recess.
Rebuild only the rim and recess on a single ordered section of the original cup.
Burco dimensions are for replacement glass. Shape, gap, pose and curvature are estimates.
"""

import numpy as np
import shapely as sh
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial.distance import pdist
from shapely import affinity

from ..mesh import Mesh, cut, join, oriented, rim, unit
from ..outline import fair, poly
from ..pack import visibility
from ..shape import traced
from .emblems import plaque, word

# The last full shell section after the arm, before the folded rim.
STATION = 846.0
CENTER = np.array([952.0, 679.5])
# Year-specific Burco references. Hold the stated longest diagonals out of the fit.
GLASS = {
    "L": ("12530001", "2668", 6.75, 4.875, 7.875),
    "R": ("12530002", "3573", 7.25, 4.875, 8.25),
}
# An illustrative midpoint of the 35-65 in interval, not an OE measurement.
RADIUS = 50 * 25.4


def split_original(mesh):
    """Distinguish the closed pods from the thin door mounts by connectivity."""
    t = mesh.t
    edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    graph = csr_matrix((np.ones(len(edges)), edges.T), shape=(len(mesh.p),) * 2)
    _, components = connected_components(graph, directed=False)
    left, right = components[np.array([mesh.p[:, 0].argmax(), mesh.p[:, 0].argmin()])]
    labels = components[t[:, 0]]
    mounts = ~np.isin(labels, [left, right])

    def extract(where):
        return Mesh(mesh.p, mesh.n, t[where]).compact()

    a, b = extract(labels == left), extract(labels == right).mirrored()
    if not all(np.array_equal(u, v) for u, v in [(a.p, b.p), (a.n, b.n), (a.t, b.t)]):
        raise ValueError("Review the side-specific original mirror housings")
    return extract(mounts), np.unique(t[mounts]), a


def shell_stats(m):
    a, b, c = m.p[m.t].transpose(1, 0, 2)
    area = np.cross(b - a, c - a)
    edges = np.concatenate([m.t[:, [0, 1]], m.t[:, [1, 2]], m.t[:, [2, 0]]])
    key = edges[:, 0] * len(m.p) + edges[:, 1]
    paired = np.isin(edges[:, 1] * len(m.p) + edges[:, 0], key)
    use = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)[1]
    return dict(
        vertices=len(m.p),
        triangles=len(m.t),
        unpaired=int((~paired).sum()),
        nonmanifoldEdges=int(np.count_nonzero(use > 2)),
        opposingFaces=int(np.count_nonzero(np.einsum("ij,ij->i", area, m.n[m.t].sum(1)) <= 0)),
        minArea_mm2=float(np.linalg.norm(area, axis=1).min() / 2),
        signedVolume_mm3=float(np.einsum("ij,ij->", a, area) / 6),
    )


def seam(source):
    split, sign = cut(source, STATION - source.p[:, 1], snap=0)
    base = Mesh(split.p, split.n, split.t[sign > 0]).compact()
    edges = rim(base)
    ring = edges[:, 0]
    s = base.p[ring][:, [0, 2]] - CENTER
    ring = ring[np.argsort(np.arctan2(s[:, 1], s[:, 0]))]
    # Every edge of the new ring will be shared, with the opposite direction.
    if (
        len(ring) < 32
        or not np.allclose(base.p[ring, 1], STATION, atol=1e-8, rtol=0)
        or set(map(tuple, edges)) != set(zip(ring, np.roll(ring, -1)))
    ):
        raise ValueError("Mirror seam is not a single ordered loop")
    return base, ring


def outline(side):
    # Reuse the original photographic tracing and inset. Independently constrain
    # the replacement's width and height. Do not use package or shipping sizes.
    raw = poly(fair(traced("mirror", 800.0)[:, [0, 2]], blur=6)).buffer(-9.5)
    loop = sh.line_interpolate_point(raw.exterior, np.arange(320) / 320, normalized=True)
    q = sh.get_coordinates(loop)
    size = np.array(GLASS[side][2:4]) * 25.4
    return sh.Polygon((q - (q.min(0) + q.max(0)) / 2) * size / np.ptp(q, axis=0))


def radial(shape, directions):
    points = sh.get_coordinates(shape.exterior)[:-1]
    theta = np.unwrap(np.arctan2(points[:, 1], points[:, 0]))
    if not (np.all(np.diff(theta) > 0) or np.all(np.diff(theta) < 0)):
        raise ValueError("Mirror outline folded across a radius")
    phi = np.arctan2(directions[:, 1], directions[:, 0])
    return unit(directions) * np.interp(phi, theta, np.linalg.norm(points, axis=1), period=2 * np.pi)[:, None]


def vehicle(uv, y):
    return np.column_stack((uv[:, 0] + CENTER[0], np.broadcast_to(y, len(uv)), uv[:, 1] + CENTER[1]))


def recess(base, ring, shape):
    """Cubic loft out of the original cut, rolled lip, return and a closed recess."""
    s = base.p[ring][:, [0, 2]] - CENTER
    n = base.n[ring]
    slope = -n[:, 1:2] * n[:, [0, 2]] / (1 - n[:, 1:2] ** 2)
    last = radial(shape.buffer(7), s)
    rows = []
    for v in np.linspace(0, 1, 16):
        w = v * v * (3 - 2 * v)
        pos = (1 - w) * s + w * last + 34 * v * (1 - v) ** 2 * slope
        rows.append(vehicle(pos, STATION + 34 * v))
    for y, offset in [
        (882, 6.8),
        (883.2, 6.25),
        (883.85, 5.5),
        (884, 4.8),
        (884, 4.1),
        (883.8, 3.5),
        (883.25, 2.95),
        (882.35, 2.65),
        (881, 2.6),
        (878, 2.55),
        (875, 2.5),
        (872, 2.45),
        (869, 2.4),
        (866, 2.3),
        (864, 2),
        (862.8, 1.3),
        (862.15, 0.5),
        (862, -0.6),
    ]:
        rows.append(vehicle(radial(shape.buffer(offset), s), y))
    # The recess is more concave than the front seam near the arm. Shrink
    # its own perimeter so every ray moves strictly inwards across the floor.
    floor = rows[-1][:, [0, 2]] - CENTER
    rows.extend(vehicle(floor * f, 862) for f in (0.93, 0.8, 0.66, 0.50, 0.33, 0.17, 0.06))
    q = np.stack(rows)
    tangent = np.roll(q, -1, axis=1) - np.roll(q, 1, axis=1)
    normal = unit(np.cross(np.gradient(q, axis=0), tangent))
    count = (len(rows) - 1) * len(ring)
    point = len(base.p) + count
    index = np.vstack([ring, np.arange(len(base.p), point).reshape(-1, len(ring))])
    a = index[:-1].ravel()
    b = np.roll(index[:-1], -1, axis=1).ravel()
    c = index[1:].ravel()
    d = np.roll(index[1:], -1, axis=1).ravel()
    end = np.c_[np.roll(index[-1], -1), index[-1], np.full(len(ring), point)]
    p = np.vstack([base.p, q[1:].reshape(-1, 3), vehicle(np.zeros((1, 2)), 862)])
    n = np.vstack([base.n, normal[1:].reshape(-1, 3), [0, 1, 0]])
    return Mesh(p, n, np.vstack([base.t, np.c_[a, c, b], np.c_[b, c, d], end]))


def pane(shape, side):
    """The left face is flat. The passenger face is a spherical cap, with a black carrier."""

    def surface(uv):
        if side == "L":
            return vehicle(uv, 875.5), np.tile([0.0, 1.0, 0.0], (len(uv), 1))
        h = np.sqrt(RADIUS**2 - np.einsum("ij,ij->i", uv, uv))
        return vehicle(uv, 879.5 + h - RADIUS), np.c_[uv[:, 0], h, uv[:, 1]] / RADIUS

    edge = sh.get_coordinates(shape)[:-1]
    # Triangulate in small radial steps so curvature is represented in the mesh.
    rows = edge[None, :, :] * np.linspace(1 / 40, 1, 40)[:, None, None]
    uv = np.vstack([[0, 0], rows.reshape(-1, 2)])
    ids = np.arange(1, len(uv)).reshape(-1, len(edge))
    other = np.roll(ids, -1, axis=1)
    a, b, c, d = ids[:-1].ravel(), other[:-1].ravel(), ids[1:].ravel(), other[1:].ravel()
    t = np.vstack([np.c_[np.zeros(len(edge), int), ids[0], other[0]], np.c_[a, c, b], np.c_[b, c, d]])
    glass = oriented(Mesh(*surface(uv), t))
    outer = sh.orient_polygons(shape.buffer(1.15))
    carrier = plaque(outer, surface, -5.8, -0.22)
    # The black surround sits just above the face. Lettering is a visual treatment.
    border = plaque(outer.difference(shape.buffer(-0.25)), surface, -0.4, 0.38)
    result = {"mirrorGlass": glass, "trim": join([carrier, border])}
    if side == "R":
        # A reflection of the completed right part will put +u to the reader's right.
        lines = []
        for msg, z, width in (("OBJECTS IN MIRROR ARE", -39, 100), ("CLOSER THAN THEY APPEAR", -46, 109)):
            glyphs = affinity.translate(word(msg, width, 5.1, 0.72, 0), 23, z)
            if not shape.buffer(-1).contains(glyphs):
                raise ValueError("Check the warning against the replacement mirror outline")
            lines.append(plaque(glyphs, surface, -0.025, 0.09))
        result["graphite"] = join(lines)
    return result


def install(tables, extra):
    (source,) = [t for t in tables if ("mirror", "chrome") in t]
    old, brightness = source[("mirror", "paint")]
    mounts, support, pod = split_original(old)
    # Preserve the assembly's mount and its authored shading verbatim.
    if not np.array_equal(old.p[support], mounts.p):
        raise ValueError("Ambiguous mirror mount")
    source["mirror", "paint"] = mounts, brightness[support]
    old_glass, _ = source.pop(("mirror", "chrome"))
    base, ring = seam(pod)
    report = dict(
        original=shell_stats(pod),
        retainedPodVertices=int((pod.p[:, 1] < STATION).sum()),
        retainedMountVertices=len(mounts.p),
        station_mm=STATION,
        originalGlassVertices=len(old_glass.p),
    )
    for side, (gm, burco, width, height, diagonal) in GLASS.items():
        key = "mirror." + side
        shape = outline(side)
        finish = pane(shape, side)
        shell = recess(base, ring, shape)
        stats = shell_stats(shell)
        if (
            stats["opposingFaces"]
            or stats["unpaired"]
            or stats["nonmanifoldEdges"]
            or stats["minArea_mm2"] < 1e-7
            or stats["signedVolume_mm3"] <= 0
        ):
            raise ValueError(f"Recheck {key} housing {stats}")
        finish["paint"] = shell
        for mat, m in finish.items():
            instance = m if side == "L" else m.mirrored()
            extra[key, mat] = instance, visibility("mirror", mat, instance.p, instance.n)
        uv = sh.get_coordinates(shape.exterior)[:-1]
        span = np.ptp(finish["mirrorGlass"].p[:, [0, 2]], axis=0)
        delta = pdist(uv).max() - diagonal * 25.4
        if not np.allclose(span, np.array([width, height]) * 25.4, rtol=0, atol=1e-8):
            raise ValueError("Unexpected exterior mirror chord")
        report[side] = dict(
            gm=gm,
            burco=burco,
            reference_in=[width, height, diagonal],
            widthHeight_mm=span.tolist(),
            diagonalError_mm=delta,
            shape="flat" if side == "L" else "convex",
            estimatedRadius_mm=None if side == "L" else RADIUS,
            housing=stats,
        )
    return report
