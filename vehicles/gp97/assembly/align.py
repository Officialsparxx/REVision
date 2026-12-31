"""Reversible alignment trials for the US GTP sedan. Units are mm.

Use the same smooth displacement for adjacent panels, trims and seals.
Only the loose joint moldings slide on the native roof separately. Each
trial stays in the original hub frame and retains each indexed triangle.
"""

import argparse
import json
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from ..mesh import Mesh, unit
from ..outline import Region, lift
from ..parts import windshield
from ..review.registration import us97
from ..review.source_check import require
from ..shape import normals
from . import archive, glazing, stations
from .source import PARENT, Surface, collect, read, report

AFFECTED = {
    "hood",
    "cowl",
    "backing",
    "quarterRoof",
    "decklid",
    "innerTrim",
    "insideMirror",
    "backlight",
    "windshield",
    "highStop",
    "heater",
    *(
        name + "." + side
        for name in (
            "mirror",
            "roofJoint",
            "doorFront",
            "doorRear",
            "fender",
            "glass.front",
            "glass.rear",
            "glass.quarter",
            "wiper.manual",
            "wiper.service",
        )
        for side in ("L", "R")
    ),
}


@dataclass(frozen=True)
class Shape:
    # The 1997 plan and grouped survey inform these trials. The millimetre
    # parameters are explicit modeling choices, never manufacturing limits.
    cowl: float = -85.0
    header: float = -85.0
    lower: float = -24.0
    upper: float = -24.0
    sweep: float = 7.8
    screen: float = -25.0
    top: float = -7.0
    outside: float = -0.044
    corner_drop: float = -6.5
    lip: float = 11.0
    rear_header: float = 143.0
    rear_drop: float = -4.0
    rear_base: float = 76.0
    ledge: float = 21.0
    rear_fall: float = 0.32
    rear_corner: float = -5.5
    joint: float = 8.5
    sill: float = -11.5
    rear_side: float = -10.0


def easing(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def span(x, a, b, c, d):
    return easing(x, a, b) * (1 - easing(x, c, d))


def park(p, s, *, rigid=False):
    """Rotate a parked blade in its local tangent plane. No length change.

    Carry the same displacement into the surrounding bonnet and screen.
    Join the two sides with an even centre transition on the body only.
    """
    x, y, z = p.T
    a, b = np.radians([s.sweep, 22.0])
    r, t, c, d = np.cos(a), np.sin(a), np.cos(b), np.sin(b)
    run = (y - 310) * c + (z - 610) * d
    side, distance = np.sign(x), abs(x)
    if not rigid:
        core = np.clip(x / 90, -1, 1)
        distance = np.where(abs(x) < 90, 45 * (1 + core * core), distance)
        side = core * (1.5 - 0.5 * core * core)
    lateral = x * (r - 1) - side * t * run
    chord = distance * t + (r - 1) * run
    return np.c_[lateral, s.cowl + c * chord, s.lower + d * chord]


def warp(p, s):
    """Leave registered pillar landmarks, road, center roof height and lamps alone."""
    signed, y, z = p.T
    x = np.abs(signed)
    delta = np.zeros_like(p)
    # The 1997 plan has a shorter nose-to-header dimension than the first
    # tracing. Ease the correction near the independently sighted A pillars.
    # Keep the entire parked blade sweep and both mirrors rigid.
    along = span(y, -600, 128, 1118, 1592) * easing(z, 380, 568)
    blend = easing(y, 385, 927)
    low = 1 - easing(x, 812, 941)
    high = (1 - (1 - s.outside) * easing(x, 147, 659)) * (1 - easing(x, 676, 906))
    shoulder = 1 - easing(x, 464, 776) * span(y, 382, 625, 890, 1114)
    low *= (1 - blend) * along * shoulder
    high *= blend * along * shoulder
    if np.any(low):
        use = low > 0
        zone = easing(y[use], -198, 232)
        v = park(p[use], s)
        v[:, 0] *= zone
        delta[use] = low[use, None] * v
    delta[:, 1] += s.header * high
    delta[:, 2] += s.upper * high
    corner = span(x, 195, 559, 705, 780) * span(y, 940, 1090, 1120, 1495)
    delta[:, 2] += s.corner_drop * corner * easing(z, 820, 935)
    # Retain the outer roof strip stations. Adjust the two poorly
    # constrained corner radii separately from the 5 observed side points.
    d = span(x, 702, 819, 829, 933) * span(y, 80, 315, 387, 630) * easing(z, 375, 567)
    h = span(x, 602, 688, 705, 835) * span(y, 890, 1080, 1118, 1390) * easing(z, 715, 904)
    delta[:, 0] += (s.screen * d + s.top * h) * np.sign(signed)
    # The plan's rear header discrepancy reverses near the C pillar.
    # Carry the upper part of the reveal down the centreline slope.
    rear = span(y, 1595, 2076, 2225, 2750) * (1 - easing(x, 380, 627)) * easing(z, 710, 940)
    lower = span(y, 2640, 2770, 3184, 3346) * (1 - easing(x, 115, 620)) * easing(z, 485, 620)
    # The forward edge of the lid was estimated. Absorb part of the
    # lower-band correction in the painted ledge after the glass seal.
    # Ease back to the unchanged spoiler mounts before y = 3351.
    ledge = easing(y + 0.00043 * x * x, 3114, 3164)
    delta[:, 1] += s.rear_header * rear + (s.rear_base - s.ledge * ledge) * lower
    delta[:, 2] += s.rear_drop * rear
    # At the oblique tangent the 1997 brochure sees through the C-pillar
    # gap to x ≈ 440–600. Blend toward the original pane slope there.
    # Keep the central high stop lamp and the roof crest undisturbed.
    rake = easing(x, 100, 420) * easing(y, 2120, 2440)
    delta[:, 2] -= s.rear_fall * s.rear_header * rear * rake
    corner = span(x, 100, 410, 662, 754) * span(y, 2290, 2620, 2990, 3270)
    delta[:, 2] += s.rear_corner * corner * easing(z, 610, 730)
    # C and D meet at the same lower opening. Move the adjacent door and
    # seal with it. Both exterior mirrors translate without stretching.
    belt = easing(x, 690, 778) * span(z, 365, 580, 755, 956) * span(y, 459, 627, 2040, 2760)
    quarter = easing(x, 608, 682) * span(z, 720, 833, 940, 1025) * span(y, 1700, 2300, 2520, 2770)
    delta[:, 2] += s.sill * belt + s.rear_side * quarter
    return delta


@lru_cache(None)
def reveal():
    rim = Region(windshield(), "top", step=2.0)
    smooth = Region(windshield(), "top", step=2.0)
    # The distance gradient is discontinuous on the medial axis of the
    # tiny corner fillets. Smooth only the direction at the scale of the
    # moulding. Keep the true cut distance in the width ramp.
    smooth.field.values = gaussian_filter(rim.field.values, 24 / rim.field.step)
    return rim, smooth


def border_delta(p, width):
    """Increase the old nominal 9 mm reveal along the top and each side.

    Use the local tangent of the original greenhouse and keep both edges
    of the moulding connected. The later comparison has no lower strip.
    Taper at the corners and retain every source vertex and triangle.
    """
    rim, smooth = reveal()
    d = rim(p)
    weight = easing(p[:, 1], 390, 560) * span(d, 0.5, 9, 11, 82)
    mask = weight > 0
    out = np.zeros_like(p)
    if mask.any():
        q = p[mask]
        gradient = np.column_stack([smooth(q + e * 2) - smooth(q - e * 2) for e in np.eye(3)]) / 4
        n = normals(q)
        tangent = gradient - n * np.sum(n * gradient, axis=1)[:, None]
        norm = np.linalg.norm(tangent, axis=1)
        out[mask] = tangent * (width * weight[mask] / np.maximum(0.86, norm))[:, None]
    return out


def rail_delta(p, shift):
    """Move a strip without lifting it off the curved roof or rescaling its section."""
    x, y = np.abs(p[:, 0]), p[:, 1]
    dz = lift(np.c_[x + shift, y], "top")[:, 2] - lift(np.c_[x, y], "top")[:, 2]
    return np.c_[np.sign(p[:, 0]) * shift, np.zeros_like(y), dz]


def move(row: Surface, params: Shape):
    if row.part not in AFFECTED:
        return row, None
    m = row.mesh
    rail = row.part.startswith("roofJoint.")

    def displacement(q):
        if row.part.startswith("wiper."):
            return park(q, params, rigid=True)
        if rail:
            slide = rail_delta(q, params.joint)
        elif row.part == "windshield" and params.lip:
            slide = border_delta(q, params.lip)
        else:
            return warp(q, params)
        return slide + warp(q + slide, params)

    d = displacement(m.p)
    mask = np.any(d != 0, axis=1)
    if not mask.any():
        return row, None
    p = m.p.copy()
    p[mask] += d[mask]
    # Apply J^(-T) to authored normals. Cofactors avoid an inverse per point.
    # Positions and indices are untouched outside the supported region.
    point = m.p[mask]
    h = 0.01
    u, v, w = [
        axis + (displacement(point + axis * h) - displacement(point - axis * h)) / (2 * h)
        for axis in np.eye(3)
    ]
    cofactor = np.stack((np.cross(v, w), np.cross(w, u), np.cross(u, v)), axis=1)
    det = (cofactor[:, 0] * u).sum(axis=1)
    require(
        np.all(det > 0.25),
        f"Excessive compression {det.min():.4f} at {row.part} {row.material} {point[det.argmin()]}",
    )
    n = m.n.copy()
    change = np.any(abs(cofactor - np.eye(3)) > 1e-10, axis=(1, 2))
    moved = np.flatnonzero(mask)[change]
    n[moved] = unit(np.einsum("ij,ijk->ik", m.n[moved], cofactor[change]))
    a, b, c = p[m.t].transpose(1, 0, 2)
    winding = np.einsum("ij,ij->i", np.cross(b - a, c - a), n[m.t].sum(1))
    require(np.all(winding > 0), f"{row.part} {row.material} inverted {np.count_nonzero(winding <= 0)} faces")
    return replace(row, mesh=Mesh(p, n, m.t)), dict(
        row=row.parent,
        part=row.part,
        moved=int(mask.sum()),
        total=int(len(m.p)),
        maxTravel=float(np.linalg.norm(d, axis=1).max()),
        minJacobian=float(det.min()),
    )


def check_attachments(before, rows, params):
    results = {}
    for old, new in zip(before, rows, strict=True):
        require(old.mesh.t is new.mesh.t and old.light is new.light, "Source order and lighting")
        # Recover one proper rigid pose per attached row from its full point set.
        if old.part.startswith("wiper."):
            x, y = old.mesh.p, new.mesh.p
            a, b = x.mean(0), y.mean(0)
            u, _, v = np.linalg.svd((x - a).T @ (y - b))
            rot = u @ v
            err = float(abs((x - a) @ rot - (y - b)).max())
            require(np.linalg.det(rot) > 0 and err < 1e-8, "Distorted parked blade")
            results[old.part + "." + old.material] = dict(
                rotation=rot.T.tolist(),
                translation=(b - a @ rot).tolist(),
                maxError=err,
            )
        if old.part.startswith(("mirror.", "insideMirror", "highStop")):
            delta = new.mesh.p - old.mesh.p
            error = float(np.max(np.abs(delta - delta[0])))
            require(error < 1e-8, f"Distorted {old.part}")
            results[old.part] = dict(offset=delta[0].tolist(), maxError=error)
    roof = collect(rows, "quarterRoof", ("paint",))
    nearest = cKDTree(roof.p)
    for side in "LR":
        part = "roofJoint." + side
        strip = collect(rows, part)
        distance, index = nearest.query(strip.p)
        signed = ((strip.p - roof.p[index]) * roof.n[index]).sum(1)
        require(signed.min() > -3 and signed.max() < 5, "Check roof strip seating")
        results[part] = dict(
            shift=params.joint, nearestVertexMax=distance.max(), tangentRange=[signed.min(), signed.max()]
        )
    return results


def projected(rows, control):
    """Reproject exact triangles at the unchanged, rim-only camera calibration."""
    result = {}
    for pane in control["glass"] + control["borders"]:
        key = pane["pane"]
        side = key in glazing.SIDES
        name = f"glass.{key}.L" if side else key
        m = collect(rows, name, ("solar",) if side else ())
        x, y = us97(m.p)
        points = np.c_[x, y] if side else np.c_[y, x]
        edges = points[m.t[:, [0, 1, 2, 0]]]
        edges = np.stack((edges[:, :-1], edges[:, 1:]), axis=2).reshape(-1, 2, 2)
        errors = []
        for reading in pane["rows"]:
            station = reading["x" if side else "y"]
            hit = glazing.crossings(edges, station)
            require(len(hit), f"Missing photo station {name}, {station}")
            if side:
                errors.append([hit.min() - reading["photoTop"], hit.max() - reading["photoBase"]])
            else:
                errors.append([hit.max() - reading["photo"]])
        err = np.array(errors)
        result[key] = dict(
            pixels=errors,
            bias=err.mean(axis=0).tolist(),
            meanAbs=float(abs(err).mean()),
            maxAbs=float(abs(err).max()),
        )
    return result


def compare(base, params, profile):
    revised, entries = [], []
    for row in base:
        surface, check = move(row, params)
        revised.append(surface)
        if check:
            entries.append(check)
    result = glazing.survey(revised)
    result.update(
        parameters=asdict(params),
        changed=entries,
        attachments=check_attachments(base, revised, params),
        photo=projected(revised, profile),
        archive=archive.check(revised),
        stations=stations.checks(revised),
    )
    return revised, result


def study(review, out, params):
    rows = list(read(review / "GTP-1997-native", AFFECTED | glazing.NAMES))
    old = json.loads((review / "Inspection.json").read_bytes())
    require(old["extents"]["tableSha256"] == PARENT, "Check rim registration")
    profile = old["photo"]["profile"]
    baseline = glazing.survey(rows)
    baseline["photo"] = projected(rows, profile)
    baseline["archive"] = archive.check(rows)
    baseline["stations"] = stations.checks(rows)
    for key in "BCDE":
        require(abs(old["inspection"][key] - baseline["survey"][key]) < 1e-7, f"Station {key}")
    _, proposed = compare(rows, params, profile)
    for case in (baseline, proposed):
        glazing.summarize(case)
        print(
            "Absolute mean photo deviations (px)",
            {k: round(v["meanAbs"], 2) for k, v in case["photo"].items()},
        )
    report(out, dict(parent=PARENT, comparison=glazing.SE, baseline=baseline, candidate=proposed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--trial", type=json.loads, default={})
    args = parser.parse_args()
    study(args.review, args.out, Shape(**args.trial))
