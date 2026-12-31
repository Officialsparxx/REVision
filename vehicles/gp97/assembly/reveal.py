"""Correct folded windshield, back glass and side window seal returns.

The original fixed glass split one sheet into a surround and a pane and rolled
the indexed boundary of their concatenation. Both copies of the internal
cut acquired full-depth opposing hems. Join them at half of the established
2 mm surface step. Three pinched side window corners per side have a
separate construction below. These visual estimates preserve the native
vertex and face sets. Physical profiles remain unknown.
"""

from dataclasses import replace

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from ..mesh import Mesh, oriented, unit
from ..review.source_check import require
from .align import move


def components(mesh):
    faces = mesh.t
    i, j = faces.ravel(), faces[:, [1, 2, 0]].ravel()
    adj = csr_matrix((np.ones(len(i)), (i, j)), shape=(len(mesh.p),) * 2)
    count, labels = connected_components(adj, directed=False)
    require(count == 8, "Expected two frames with three edge strips on each")
    return labels


def section_blend(p, n, roles, valid, station):
    """Recover the original clipped vertices on an edge spanning the two saved sections.

    Both position and source normal must agree. Keep each cut point's original
    fraction along its source edge. This preserves triangles, including slivers.
    """
    ids = np.flatnonzero(~valid)
    require(np.all(abs(p[ids, 1] - station) < 1e-7), "Unexpected unmatched strip vertex")
    edges = []
    for k in ids:
        candidates = valid & (roles == roles[k]) & (np.linalg.norm(p - p[k], axis=1) < 19)
        left = np.flatnonzero(candidates & (p[:, 1] < station))
        right = np.flatnonzero(candidates & (p[:, 1] > station))
        a, b = np.meshgrid(left, right)
        a, b = a.ravel(), b.ravel()
        w = ((station - p[a, 1]) / (p[b, 1] - p[a, 1]))[:, None]
        distance = np.linalg.norm(p[a] * (1 - w) + p[b] * w - p[k], axis=1)
        error = np.linalg.norm(unit(n[a] * (1 - w) + n[b] * w) - n[k], axis=1)
        hits = np.flatnonzero((distance < 1e-7) & (error < 1e-7))
        require(len(hits) == 1, f"Edge recovery at {p[k]} found {len(hits)} matches")
        j = hits[0]
        edges.append((k, a[j], b[j], w[j, 0]))
    return edges


def edges(position, normal, labels, band, center):
    """Identify the five stations of each original rolled strip analytically."""
    shell = labels < 2
    c = position[shell]
    n = normal[shell]
    # A unit quarter-roll has position minus normal equal to the
    # generating center. After the roll the old straight depth is 9 mm.
    distance, index = cKDTree(np.vstack((c, c - 9 * n))).query(position - normal)
    complete = ~shell & (distance < 1e-7)
    root = index % len(c)
    tip = complete & (index >= len(c))
    dot = (normal * n[root]).sum(1).clip(-1, 1)
    fraction = np.arccos(dot) * 6 / np.pi
    phases = fraction.round().astype(int)
    require(np.max(abs(fraction[complete] - phases[complete])) < 1e-5, "Roll sampling")
    require((phases[tip] == 3).all(), "Return direction")
    phases[tip] = 4
    roles = np.zeros(len(position), int)
    evidence = cKDTree(band)
    for k in np.unique(labels[~shell]):
        ids = tip & (labels == k)
        require(ids.sum() >= 200, "Truncated seal")
        matching = evidence.query(c[root[ids]] - 2 * n[root[ids]])[0]
        inward = ((center - c[root[ids]]) * normal[ids]).sum(1)
        if np.max(matching) < 1e-7:
            require(np.all(inward > 0) or np.all(inward < 0), "Inconsistent inner-edge orientation")
            roles[labels == k] = 1 if np.all(inward > 0) else -1
        else:
            require(np.min(matching) > 1, "Ambiguous outer-edge role")
            roles[labels == k] = 2
    for sign in (-1, 1, 2):
        require(len(np.unique(labels[roles == sign])) == 4, "Strip identity")
    return c[root], n[root], roles, phases, complete | shell


def stable_tangent(c, n, n0, role, phase, valid, width):
    """Limit direction changes along sub-millimetre slivers. Never smooth a position."""
    rim = (role == 1) & (phase == 4) & valid
    centers = c[rim]
    axes = n0[rim]
    ref = n[rim]
    # Gaussian average of nearby transverse axes, projected back onto
    # each tangent plane. Both strips use the very same direction field.
    tree = cKDTree(centers)
    weights = tree.sparse_distance_matrix(tree, 4 * width, output_type="coo_matrix").tocsr()
    weights.data = np.exp(-0.5 * (weights.data / width) ** 2)
    avg = weights @ ref
    tangent = unit(avg - axes * (avg * axes).sum(1, keepdims=True))
    require(np.min((tangent * ref).sum(1)) > 0.95, "Inconsistent local frame")
    inner = (abs(role) == 1) & valid
    distance, which = tree.query(c[inner])
    require(distance.max() < 1e-7, "Different seal edges")
    return tangent[which] * role[inner, None]


def reprofile(rows, part, *, shape):
    """Reshape the two seal strips together, then apply the common body warp."""
    roll = 1.0
    width = 0.8
    strips = [s for s in rows if s.part == part and s.material == "seal"]
    require(len(strips) == 2, "The pinned batch layout changed")
    # The two frame components in each section have index 0 and 1.
    # Keep that test independent of strip numbering across the two sections.
    labels = np.concatenate([components(s.mesh) + i * 8 for i, s in enumerate(strips)])
    labels[labels % 8 < 2] %= 8
    band = np.vstack([s.mesh.p for s in rows if s.part == part and s.material == "gloss"])
    p = np.vstack([s.mesh.p for s in strips])
    n = np.vstack([s.mesh.n for s in strips])
    station, center = {"windshield": (930, [0, 640, 822]), "backlight": (2690, [0, 2710, 822])}[part]
    c, n0, role, phase, valid = edges(p, n, labels, band, center)
    clips = section_blend(p, n, role, valid, station)

    v = p.copy()
    normal = n.copy()
    # Move the start of the outside roll onto the existing frame.
    # Keep its innermost edge and the one-millimetre radius.
    mask = (role == 2) & (phase < 4) & valid
    v[mask] -= n0[mask]
    inner = (abs(role) == 1) & valid
    axis = n0[inner]
    sign = role[inner, None]
    q = stable_tangent(c, n, n0, role, phase, valid, width)

    # Two cubic halves share the same centerline. Start and finish tangent
    # to the original sheet. Keep all five samples on each old wall.
    t = phase[inner, None] / 8
    a = 2 * t * t * (3 - 2 * t)
    b = roll * t * (1 - t) * (1 - 2 * t)
    v[inner] = c[inner] - (1 + sign * (a - 1)) * axis + b * q
    normal[inner] = unit(axis * (roll * (1 - 6 * t + 6 * t * t)) + q * sign * (12 * t * (1 - t)))
    # The old paint and glass inserts were clipped after different offsets.
    # Match their actual section knots. Keep a spanning edge linear after
    # deformation if the other surface has no corresponding clip vertex.
    line = []
    h = p[:, 1] - station
    for k, i, j, w in clips:
        if phase[i] == phase[j] == 0:
            d = v[[i, j], 1] - station
            if d[0] < -0.06 and d[1] > 0.06:
                h[[i, j]] = d
            else:
                line.append((k, i, j, w))
        if phase[i] == phase[j] == 4 and role[k] != 2:
            line.append((k, i, j, w))
    for k, i, j, w in clips:
        t = h[i] / (h[i] - h[j])
        require(0 < t < 1, "Clip reversed")
        v[k] = v[i] * (1 - t) + v[j] * t
        normal[k] = unit((1 - t) * normal[i] + t * normal[j])
    require(np.array_equal(v[role == 0], p[role == 0]), "Moved seal frame")
    changes = {}
    start = 0
    for s in strips:
        stop = start + len(s.mesh.p)
        mesh = oriented(Mesh(v[start:stop], normal[start:stop], s.mesh.t))
        revised = replace(s, mesh=mesh)
        changes[s.parent] = move(revised, shape)[0]
        start = stop
    mapped = np.vstack([s.mesh.p for s in changes.values()])
    for k, i, j, w in line:
        mapped[k] = mapped[i] * (1 - w) + mapped[j] * w
    start = 0
    for s in list(changes.values()):
        stop = start + len(s.mesh.p)
        changes[s.parent] = replace(s, mesh=Mesh(mapped[start:stop], s.mesh.n, s.mesh.t))
        start = stop
    stats = dict(
        rolled=int(inner.sum()),
        clipped=len(clips),
        moved=int(np.sum(np.any(v != p, axis=1))),
        maxTravel=float(np.linalg.norm(v - p, axis=1).max()),
    )
    return changes, stats


# One five-row, 0.8 mm roll with a six-mm return on each of these original
# batches. The other two window sections do not pass through the pinches.
PANE_ARCS = {
    "front": (138, 143, 7, 144, 146),
    "rear": (146, 145, 138, 144),
    "quarter": (13, 12, 11, 14),
}
PANE_ROWS = {100, 101, 104, 105, 130, 131}


def side_return(row):
    """Re-form a tiny fold where an offset turns inside its own radius."""
    require(row.material == "seal" and row.parent in PANE_ROWS, "Side roll identity")
    kind = row.part.split(".")[1]
    nodes = np.array(PANE_ARCS[kind])
    m = row.mesh
    k = len(m.p) // 5
    require(len(m.p) == 5 * k and len(m.t) == 8 * (k - 1), "Side roll layout")
    links = {tuple(sorted(set(face % k))) for face in m.t[: k - 1]}
    require(all(tuple(sorted(pair)) in links for pair in zip(nodes, nodes[1:])), "Side roll edges")
    radius = 0.8
    p = m.p[:k].copy()
    n = m.n[:k]
    q = m.n[-k:].copy()
    require(abs(p - 6.8 * n + radius * q - m.p[-k:]).max() < 1e-7, "Side roll radius or return")
    a, b = nodes[0], nodes[-1]
    change = nodes[1:-1]
    if kind == "front":
        # Remove the out-and-back cusp at the tip, retaining the original
        # endpoints and sampling three interior stations on a tangent cubic.
        require((0, 138) in links and (145, 146) in links, "Front tangencies")
        span = np.linalg.norm(p[a] - p[b])
        require(0.6 < span < 0.8, "Front seal corner")
        first = p[a] + unit(p[a] - p[0]) * span / 3
        last = p[b] - unit(p[145] - p[b]) * span / 3
        t = np.arange(1, len(nodes) - 1)[:, None] / (len(nodes) - 1)
        s = 1 - t
        p[change] = s**3 * p[a] + 3 * s * s * t * first + 3 * s * t * t * last + t**3 * p[b]
        direction = s * s * (first - p[a]) + 2 * s * t * (last - first) + t * t * (p[b] - last)
        side = np.sign(np.cross(p[a] - p[0], n[a]) @ q[a])
        q[change] = unit(side * np.cross(direction, n[change]))
    else:
        # Here the cut is continuous. Interpolate just the two interior
        # transverse axes by arc length, then restore their tangent planes.
        lengths = np.cumsum(np.linalg.norm(np.diff(p[nodes], axis=0), axis=1))
        w = (lengths[:-1] / lengths[-1])[:, None]
        axis = q[a] * (1 - w) + q[b] * w
        q[change] = unit(axis - n[change] * (axis * n[change]).sum(1, keepdims=True))
    out = m.p.copy()
    normals = m.n.copy()
    for step in range(5):
        angle = min(step, 3) * np.pi / 6
        tilt = n[change] * np.cos(angle) + q[change] * np.sin(angle)
        ids = change + step * k
        out[ids] = p[change] + radius * (tilt - n[change])
        if step == 4:
            out[ids] -= 6 * n[change]
        normals[ids] = tilt
    return replace(row, mesh=oriented(Mesh(out, normals, m.t)))
