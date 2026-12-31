"""Reversible wheel returns and independent brake studies in the front-hub frame."""

import json
from hashlib import sha256

import numpy as np
import shapely as sh
from scipy.interpolate import PchipInterpolator

from .. import wheels
from ..datums import TRACK, WB
from ..mesh import Mesh, grid, join, oriented, unit
from ..pack import visibility
from . import cover_specs
from .emblems import plaque, word
from .rotor_specs import OFFSET, design_id, recipe


def cad_reference(folder, key, filename, spec, source):
    """Accept only the checked STEP and its double-precision tessellation together."""
    info = json.loads((folder / (key + ".json")).read_text(encoding="utf8"))
    step = folder / filename
    raw = (folder / (key + ".bin")).read_bytes()
    n, count = info["vertices"], info["triangles"]
    if (
        info["recipe"] != spec
        or info["source"] != source
        or info["step"] != step.name
        or info["stepSha256"] != sha256(step.read_bytes()).hexdigest()
        or info["meshSha256"] != sha256(raw).hexdigest()
        or len(raw) != 48 * n + 12 * count
    ):
        raise ValueError(f"Recheck {key} source and STEP export")
    p, normal = np.frombuffer(raw, "<f8", 6 * n).reshape(2, n, 3)
    t = np.frombuffer(raw, "<u4", offset=48 * n).reshape(-1, 3).astype(np.int64)
    if t.max() >= len(p) or not np.isfinite(p).all():
        raise ValueError("Invalid CAD coordinates or indices")
    a, b, c = p[t].transpose(1, 0, 2)
    face = np.cross(b - a, c - a)
    volume = np.einsum("ij,ij->", a, face) / 6
    error = volume / info["imported"]["volume_mm3"] - 1
    if (
        not np.isfinite(error)
        or abs(error) >= 0.0001
        or np.any(np.linalg.norm(face, axis=1) < 1e-10)
        or np.any(np.einsum("ij,ij->i", face, normal[t].sum(1)) <= 0)
    ):
        raise ValueError("Invalid CAD volume, winding or collapsed triangle")
    info["relativeMeshVolumeChange"] = error
    # Local (u, v, outboard) becomes (left, aft, up) on the driver side.
    return Mesh(p[:, [2, 0, 1]], normal[:, [2, 0, 1]], t), info


def rotor(folder, axle):
    disc, info = cad_reference(
        folder, axle, f"GP97-{axle}-rotor-visual-reference.step", recipe(axle), design_id(axle)
    )
    disc.p += [OFFSET, 0, 0]
    return disc, info


def wheel_covers(folder):
    part, info = cad_reference(
        folder,
        "cover",
        "GP97-wheel-nut-cover-visual-reference.step",
        cover_specs.recipe(),
        cover_specs.design_id(),
    )
    # Locate the cover from the old shoulder. The seat and engagement are unknown.
    # Keep the entire cover inside the polygonal opening, including its flat chords.
    radial = np.linalg.norm(part.p[:, 1:], axis=1)
    if (
        radial.max() >= 14.5 * np.cos(np.pi / 30)
        or part.p[:, 0].min() + cover_specs.BASE_X <= OFFSET
        or part.p[:, 0].max() + cover_specs.BASE_X >= 225 / 2
    ):
        raise ValueError("Check visual cover against wheel pocket and offset")
    placement = [
        [cover_specs.BASE_X, wheels.PCR * np.sin(a), wheels.PCR * np.cos(a)]
        for a in np.arange(5) * 2 * np.pi / 5
    ]
    info["estimatedPlacement_mm"] = placement
    return join([Mesh(part.p + position, part.n, part.t) for position in placement]), info


def wheel_returns(original, centre, material):
    """Shorten unmeasured blind returns without moving the traced outlines.

    Remap depth only. Preserve both in-plane coordinates, the full barrel,
    center cap, lug pocket rims and the original 4 mm roll at each window.
    Apply the inverse-transpose Jacobian to the authored smooth normals.
    """
    p, n = original.p.copy(), original.n.copy()
    keep = np.ones(len(p), dtype=bool)
    crown = PchipInterpolator(*wheels.FACE)
    for sign in (1, -1):
        side = np.flatnonzero(sign * p[:, 0] > 0)
        if material == "gloss":
            # Only the long first wall in each original lug profile. The face
            # loops back to x=59, so a simple depth cutoff would move the caps.
            groups = side.reshape(5, -1)
            x = sign * p[groups, 0] - centre[0]
            end = np.argmax(x >= 59.5, axis=1)
            if not np.all(x[:, 0] == 38) or not (end[0] > 0 and np.all(end == end[0])):
                raise ValueError("Unrecognized lug profile")
            idx = groups[:, : end[0]].ravel()
            scale = (59.5 - OFFSET) / (59.5 - 38)
            p[idx, 0] = sign * (centre[0] + OFFSET + (x[:, : end[0]].ravel() - 38) * scale)
            n[idx, 0] /= scale
            # Stop on the inside edge of the dark rim. The rounded buttons
            # past that edge are superseded by separate stepped hex covers.
            rings = groups.reshape(5, -1, 31)
            centers = np.array([[np.sin(a), np.cos(a)] for a in np.arange(5) * 2 * np.pi / 5])
            rv = p[rings, 1:] - centre[1:] - wheels.PCR * centers[:, None, None, :]
            last = np.isclose(np.linalg.norm(rv, axis=-1), 14.5, atol=1e-7, rtol=0).all((0, 2))
            if last.sum() != 1 or not np.all(sign * p[rings[:, last], 0] == centre[0] + 62):
                raise ValueError("Unrecognized pocket rim")
            keep[rings[:, np.argmax(last) + 1 :]] = False
        elif material == "alloy":
            # Match all five 13-row crown returns before touching a single point.
            start = len(wheels.rim().p)
            hole = wheels.window(wheels.NOSE_HOLE, 0.822, 5)
            columns = len(sh.get_coordinates(sh.segmentize(hole.exterior, 3.0)))
            rows = np.r_[40 * (1 - np.cos(np.linspace(0, np.pi / 2, 11))), 52, 70]
            walls = side[start : start + 5 * len(rows) * columns].reshape(5, len(rows), columns)
            radius = np.linalg.norm(p[walls, 1:] - centre[1:], axis=-1)
            depth = crown(radius) - (sign * p[walls, 0] - centre[0])
            if not np.allclose(depth, rows[None, :, None], atol=1e-8, rtol=0):
                raise ValueError("Unrecognized spoke window profile")
            idx = walls[:, rows > 4].ravel()
            yz = p[idx, 1:] - centre[1:]
            r = np.linalg.norm(yz, axis=1)
            high = crown(r) - 4
            scale = (high - OFFSET) / (70 - 4)
            u = (high - (sign * p[idx, 0] - centre[0])) / (70 - 4)
            denom = scale + (1 - scale) * u
            if np.any(scale <= 0) or np.any(denom <= 0):
                raise ValueError("No positive return depth")
            p[idx, 0] = sign * (centre[0] + high - (high - OFFSET) * u / denom)
            nx = n[idx, 0] * (denom / scale) ** 2
            slope = crown(r, 1) * (1 - (scale**2 + u**2) / denom**2)
            n[idx, 0] = nx
            n[idx, 1:] -= (sign * nx * slope / r)[:, None] * yz
        else:
            raise ValueError("Unknown wheel finish")
        n[idx] = unit(n[idx])
    mesh = Mesh(p, n, original.t[keep[original.t].all(1)]).compact()
    if len(mesh.p) != keep.sum() or not np.array_equal(oriented(mesh).t, mesh.t):
        raise ValueError("Reversed wheel return")
    return mesh, keep


def cap_mark():
    """Small visual ABS mark from brochure page 15, C/D. Follow the original cap."""

    def crown(uv):
        r = np.linalg.norm(uv, axis=1)
        profile = wheels.cap().p
        # Collapse the duplicate seam in the revolved grid at angle zero.
        line = profile[(profile[:, 2] == 0) & (profile[:, 1] > 0) & (profile[:, 1] <= 26)][::-1]
        line = line[np.r_[True, np.any(np.diff(line, axis=0) != 0, axis=1)]]
        if r.max() >= line[-1, 1] or not np.all(np.diff(line[:, 1]) > 0):
            raise ValueError("Check center cap profile")
        x = np.interp(r, line[:, 1], line[:, 0])
        dx = np.gradient(line[:, 0], line[:, 1])
        slope = np.interp(r, line[:, 1], dx)
        return np.c_[x, uv], unit(np.c_[np.ones(len(r)), -unit(uv) * slope[:, None]])

    return plaque(word("ABS", 41, 10, 0.82, 0.17), crown, -0.09, 0.25)


def valve():
    """Valve silhouette only. No hole cut or implied. GM 274288 lists 1.25 in."""
    length = 1.25 * 25.4
    stem = wheels.revolve(
        wheels.rounded(
            [
                (-1.4, 7.5),
                (1.15, 7.4),
                (2.05, 7.0),
                (2.65, 5.85),
                (5.0, 5.65),
                (length - 9, 4.8),
                (length - 8, 4.5),
                (length - 8, 3.85),
                (length, 3.85),
            ],
            1.7,
        ),
        48,
        flip=True,
    )
    cap = wheels.revolve(
        [
            (length - 7.7, 3.75),
            (length - 7.7, 5.1),
            (length - 7.3, 5.35),
            (length - 6, 5.35),
            (length - 5.8, 5.1),
            (length - 5, 5.1),
            (length + 1.2, 5.05),
            (length + 1.65, 4.65),
            (length + 1.85, 3.75),
            (length + 1.85, 0.1),
        ],
        48,
        flip=True,
    )
    # The lower window on p. 15 D has a small dark detail near the lip.
    # Approximate normal of the existing rolled rim at r=197 mm in this window.
    axis = unit(np.array([1.0, 0.0, 0.79]))
    tangent = np.array([0.0, 1.0, 0.0])
    rotation = np.stack([axis, tangent, np.cross(axis, tangent)])
    m = join([stem, cap])
    return oriented(Mesh(m.p @ rotation + [76.55, 0.0, -197.0], m.n @ rotation, m.t))


def face_details():
    """Assemble lettering and valve once per wheel design, outside the native alloy."""
    for mat, item in (("graphite", cap_mark()), ("rubber", valve())):
        a, b, c = item.p[item.t].transpose(1, 0, 2)
        if (
            np.linalg.norm(np.cross(b - a, c - a), axis=1).min() <= 1e-8
            or np.any(item.p[:, 0] <= OFFSET)
            or np.max(item.p[:, 0]) >= 225 / 2
        ):
            raise ValueError("Check wheel trim geometry")
        yield mat, item


def tire_facing(pair, centre):
    """Reverse the original inside-out tire shells without moving a single vertex."""
    fixed = pair.flipped()
    for sign in (1, -1):
        mask = sign * fixed.p[:, 0] > 0
        p = fixed.p[mask] * [sign, 1, 1] - centre
        n = fixed.n[mask] * [sign, 1, 1]
        r = np.linalg.norm(p[:, 1:], axis=1)
        radial = np.einsum("ij,ij->i", p[:, 1:], n[:, 1:]) / r
        for dot in (
            n[p[:, 0] > 100, 0],
            -n[p[:, 0] < -100, 0],
            radial[(abs(p[:, 0]) < 63) & (r > 337)],
            -n[p[:, 2] < -330.799, 2],
        ):
            if not len(dot) or dot.min() < 0.5:
                raise ValueError("Review tire normals at the sidewalls, crown and contact patch")
    if not np.array_equal(oriented(fixed).t, fixed.t):
        raise ValueError("Unexpected tire winding")
    return fixed


def size_mark(tire, centre):
    """Conform the US brochure's QVG size to the black sidewall, as a visual estimate."""
    p = tire.p - centre
    profile = p[(p[:, 0] > 95) & (p[:, 1] > 250) & (p[:, 1] < 310) & (p[:, 2] == 0)]
    r, x = np.unique(profile[:, [1, 0]], axis=0).T
    if not np.all(np.diff(r) > 0) or r.min() >= 275 or r.max() <= 294:
        raise ValueError("Review the outer sidewall section")

    def surface(uv):
        # Typeface, clocking and relief are illustrative. No brand, load,
        # speed, DOT, pressure or date codes are inferred for the pictured car.
        radius = 284 + uv[:, 1]
        angle = 1.14 + uv[:, 0] / 284
        radial = np.c_[np.sin(angle), np.cos(angle)]
        slope = np.interp(radius, r, np.gradient(x, r))
        return np.c_[np.interp(radius, r, x), radius[:, None] * radial], unit(
            np.c_[np.ones(len(uv)), -slope[:, None] * radial]
        )

    m = plaque(word("P225/60R16", 121, 12, 0.86, 0.03), surface, -0.13, 0.58)
    if m.p[:, 0].max() >= 225 / 2 or np.linalg.norm(m.p[:, 1:], axis=1).max() > 295:
        raise ValueError("Sidewall relief changes an envelope")
    return m


def readable_pair(piece, centre):
    """Rotate the right-hand part about up instead of mirroring the letters."""
    turn = np.array([-1.0, -1.0, 1.0])
    left = Mesh(piece.p + centre, piece.n, piece.t)
    right = Mesh(piece.p * turn + centre * [-1, 1, 1], piece.n * turn, piece.t)
    return join([left, right])


def caliper(record):
    """Cut the original visual locator around the disc. No pad or mounting geometry.

    Keep the source's angular sector, 158 mm outside radius and front/rear
    orientation. The shell is schematic. Only the piston reference diameters
    come from the 1997 service data (G97Disc).
    """
    rear = record["axle"] == "rear"
    bore = 38.0 if rear else 63.5
    back = OFFSET - record["replacement"]["height"]
    front = back + record["service"]["thickness"]
    outer = record["service"]["diameter"] / 2
    inner = record["estimates"]["neck"] + 5
    # Keep the former inboard envelope. Leave both friction faces exposed.
    lo, hi = back - (19 if rear else 23), front + (18 if rear else 17)
    section = sh.box(lo, inner, hi, 158).buffer(-5).buffer(5, quad_segs=6)
    window = sh.box(back - 8, inner - 4, front + 8, outer + 4).buffer(-2).buffer(2, quad_segs=5)
    outline = sh.orient_polygons(sh.segmentize(section.difference(window), 4))
    x, r = sh.get_coordinates(outline.exterior)[:-1].T
    a = np.linspace(-0.42, 0.42, 49) + (np.pi if rear else 0.0)
    rows = np.stack([np.c_[x, r * np.cos(q), r * np.sin(q)] for q in a])
    parts = [grid(rows, flip=True, closed=True)]
    # Separate normals for both nonconvex end faces. A triangle fan would
    # close off the channel and run through the rotor again.
    tris = sh.get_parts(sh.constrained_delaunay_triangles(outline))
    u, v = sh.get_coordinates(tris).reshape(-1, 4, 2)[:, :3].reshape(-1, 2).T
    faces = np.arange(len(u)).reshape(-1, 3)
    for q, sign in ((a[0], -1), (a[-1], 1)):
        p = np.c_[u, v * np.cos(q), v * np.sin(q)]
        normal = np.tile(sign * np.array([0.0, -np.sin(q), np.cos(q)]), (len(p), 1))
        parts.append(Mesh(p, normal, faces))
    # The inboard boss is a visual envelope, without a claim about the casting
    # wall thickness, actual working bore, housing length or mounting position.
    rad = bore / 2 + 5
    tip = back - (31 if rear else 42)
    boss = wheels.revolve(
        wheels.rounded(
            [
                (lo + 1, rad),
                (lo - 3, rad),
                (lo - 6, rad - 2),
                (tip + 4, rad - 3),
                (tip + 1, rad - 6),
                (tip, rad - 11),
                (tip, 0.1),
            ],
            3,
        ),
        80,
    )
    boss.p[:, 1] += -123 if rear else 119
    parts.append(boss)
    return oriented(join(parts))


def envelope_samples(points, centre, low, high):
    """Count points within a common disc annulus as a diagnostic, never a clearance."""
    p = points[points[:, 0] > 0] - centre
    radius = np.linalg.norm(p[:, 1:], axis=1)
    return int(np.count_nonzero((radius >= 88) & (radius < 138) & (p[:, 0] > low) & (p[:, 0] < high)))


def outside_cylinder(mesh, centre, low, high, radius):
    """Conservative test of all triangle boxes against an open axial interval.

    The model can touch the hat plane. The epsilon only ignores roundoff in
    the reconstructed coordinates. No manufacturing tolerance is implied.
    """
    for sign in (1, -1):
        side = mesh.t[mesh.p[mesh.t[:, 0], 0] * sign > 0]
        points = mesh.p[side] * [sign, 1, 1] - centre
        lower, upper = points.min(1), points.max(1)
        nearest = np.maximum(0, np.maximum(lower[:, 1:], -upper[:, 1:]))
        overlap = (lower[:, 0] < high - 1e-7) & (upper[:, 0] > low + 1e-7)
        if not len(side) or np.any(np.linalg.norm(nearest[overlap], axis=1) <= radius):
            raise ValueError("Review triangle boxes overlapping a running gear envelope")


def install(tables, additions, folder, covers):
    """Update only the in-memory copy. Keep one audited replacement per axle."""
    result = {}
    trim = dict(face_details())
    five, cover_info = wheel_covers(covers)
    lettering = None

    def locate(part, mat):
        owners = [table for table in tables if (part, mat) in table]
        if len(owners) != 1:
            raise ValueError("Expected one complete source for " + part + " / " + mat)
        return owners[0]

    for i, axle in enumerate(("front", "rear")):
        centre = np.array([TRACK[i] / 2, i * WB, 0.0])
        prefix = "wheels." + axle + "."
        left = Mesh(five.p + centre, five.n, five.t)
        pair = join([left, left.mirrored()])
        additions[prefix + "covers", "capBlack"] = pair, np.full(len(pair.p), 0.86)
        tire = prefix + "tire", "tire"
        source = locate(*tire)
        original_tire, light = source[tire]
        source[tire] = tire_facing(original_tire, centre), light
        if lettering is None:
            lettering = size_mark(original_tire, centre)
        pair = readable_pair(lettering, centre)
        additions[tire[0], "tireMark"] = pair, visibility(tire[0], "tireMark", pair.p, pair.n)
        disc, info = rotor(folder, axle)
        recipe_data = info["recipe"]
        shell = caliper(recipe_data)
        back = OFFSET - recipe_data["replacement"]["height"]
        thickness = recipe_data["service"]["thickness"]
        radius = recipe_data["service"]["diameter"] / 2
        outboard = back + thickness
        wheel_bound = max(radius, np.linalg.norm(shell.p[:, 1:], axis=1).max())
        if shell.p[:, 0].max() >= OFFSET or np.linalg.norm(shell.p[:, 1:], axis=1).min() <= 0:
            raise ValueError("Unexpected caliper extent")
        before, after, changes = {}, {}, {}
        for name, mat, piece in (("brakes", "cast", disc), ("caliper", "steel", shell)):
            old = prefix + "brakes"
            previous, _ = locate(old, mat).pop((old, mat))
            left = Mesh(piece.p + centre, piece.n, piece.t)
            pair = join([left, left.mirrored()])
            key = prefix + name
            additions[key, mat] = pair, visibility(key, mat, pair.p, pair.n)
            if name == "caliper":
                outside_cylinder(pair, centre, back, outboard, radius)
                outside_cylinder(pair, centre, outboard, OFFSET, recipe_data["estimates"]["neck"] + 1)
                before[name] = envelope_samples(previous.p, centre, 6 - thickness, 6)
                after[name] = envelope_samples(pair.p, centre, back, back + thickness)
        key = prefix + "wheel"
        for mat, piece in trim.items():
            pair = readable_pair(piece, centre)
            additions[key, mat] = pair, np.full(len(pair.p), 0.86)
        for mat in ("alloy", "gloss"):
            owner = locate(key, mat)
            original, _ = owner[key, mat]
            updated, retained = wheel_returns(original, centre, mat)
            outside_cylinder(updated, centre, min(back, shell.p[:, 0].min()), OFFSET, wheel_bound)
            owner[key, mat] = updated, visibility(key, mat, updated.p, updated.n)
            before[mat] = envelope_samples(original.p, centre, 6 - thickness, 6)
            after[mat] = envelope_samples(updated.p, centre, back, back + thickness)
            changes[mat] = dict(
                original=sha256(original.p.tobytes()).hexdigest(),
                moved=int(np.count_nonzero(updated.p[:, 0] != original.p[retained, 0])),
                superseded=int((~retained).sum()),
            )
        if any(after.values()):
            raise ValueError("Check the brake study for a visible intersection")
        result[axle] = dict(
            rotor=info,
            wheelNutCover=cover_info,
            wheelChanges=changes,
            offsetEstimate_mm=OFFSET,
            tireFacing="Negated normals, reversed triangle corners. Positions unchanged.",
            triangleEnvelopeCheck="both sides passed, mounting plane excluded",
            leftDiscAnnulusSamples=dict(original=before, revised=after),
        )
    return result
