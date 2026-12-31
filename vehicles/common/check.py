"""Compare an exterior study with documented sizes, held-out measurements and its readings.

A small difference shows agreement with the named reference only. It is not a tolerance
and does not establish fit.
"""

import sys

import numpy as np
from scipy.spatial import cKDTree

from .pack import load, sections

# Seen almost head-on in the photos, so their depth is only known within this many mm.
LOOSE = 15.0


def landmark_gaps(surface, landmarks, skip):
    """Distance from each solved landmark to the surface that was shaped to them."""
    rows = []
    for name, q in landmarks["points"].items():
        if name in skip or name.rstrip("0123456789") in skip:
            continue
        p = np.array(q["at"])[None]
        n = surface.normals(p)[0]
        rows.append((name, float(surface(p)[0]), float(np.linalg.norm(n * q["sd"]))))
    return rows


def unseen(views, landmarks):
    """Misses in photos that had no part in the solution, as (view, name, miss in mm along the picture).

    Only the camera is fitted to each photo. The landmarks stay where the other sources put
    them, so the misses show how well those predict a car that was never used.
    """
    out = []
    for name, q in views.evidence.get("held_out", {}).items():
        camera, rows, p, miss = views.settled(q, landmarks)
        size = np.linalg.norm(p - camera[4:7] * 1000, axis=1) / np.exp(camera[0])
        out += [(name, r[1], g) for r, g in zip(rows, miss * size[:, None])]
    return out


def upper_outlines(surface):
    """Upper outline of the car in held-out photos, as (view, places, common height, rest by part).

    Side photos fix the height of their camera only to about 10 cm. That moves the outline as a
    whole by about a centimetre, so the common height is taken out first. What stays compares
    the shape of the outline with the body.
    """
    out = []
    for view, q in surface.views.evidence.get("held_out", {}).items():
        parts = q.get("outline", {})
        if parts:
            p, gap = surface.passing(view, np.vstack(list(parts.values())))
            up = surface.normals(p)[:, 2]
            lift = (gap * up).sum() / (up**2).sum()
            rest = np.split(gap - up * lift, np.cumsum([len(a) for a in parts.values()])[:-1])
            out.append((view, len(gap), lift, {name: float(np.median(a)) for name, a in zip(parts, rest)}))
    return out


def joins(car, folder):
    """Widest distance from a cut point to the matching part of the next section, at each join."""
    tables, _, _ = sections(car, folder)
    out = []
    for y, before, after in zip(car.sections[1:-1], tables, tables[1:]):
        gap, place, count = 0.0, "", 0
        for key in sorted({*before, *after}):
            if key[0].split(".")[0] in car.single:
                continue
            ends = [rows[key][0].p if key in rows else np.zeros((0, 3)) for rows in (before, after)]
            a, b = (p[np.abs(p[:, 1] - y) < 0.07] for p in ends)
            count += len(a)
            for p, q in ((a, b), (b, a)):
                if len(p):
                    d = cKDTree(q).query(p)[0].max() if len(q) else np.inf
                    gap, place = max((gap, place), (float(d), " ".join(key)))
        out.append((y, gap, place, count))
    return out


def built(car, folder, documented, tire_diameter):
    """Sizes, joins and basic mesh health of the saved sections."""
    rows, source, step = load(car, folder)
    points = {key: m.p for key, (m, _) in rows.items()}
    on_body = np.vstack([p for (part, _), p in points.items() if part.split(".")[0] not in ("mirror", "wheels")])
    wheels = {end: points[f"wheels.{end}.wheel", "alloy"] for end in ("front", "rear")}
    middle = {end: (p.min(0) + p.max(0)) / 2 for end, p in wheels.items()}
    tire = points["wheels.front.tire", "tire"]
    sizes = [
        ("length", np.ptp(on_body[:, 1]), documented["length"][0]),
        ("width without mirrors", np.ptp(on_body[:, 0]), documented["width"][0]),
        ("height", on_body[:, 2].max() + car.hub_height, documented["height"][0]),
        ("wheelbase", middle["rear"][1] - middle["front"][1], documented["wheelbase"][0]),
        ("tire diameter", 2 * tire[:, 2].max(), tire_diameter),
    ]
    faults, count = [], 0
    for (part, mat), (m, seen) in rows.items():
        count += len(m.t)
        length = np.linalg.norm(m.n, axis=1)
        face = np.cross(m.p[m.t[:, 1]] - m.p[m.t[:, 0]], m.p[m.t[:, 2]] - m.p[m.t[:, 0]])
        turned = ((face * m.n[m.t].sum(1)).sum(1) < 0) & (np.linalg.norm(face, axis=1) > 0.5)
        if not (np.isfinite(m.p).all() and np.isfinite(seen).all()):
            faults.append(f"{part} {mat}: a point is not finite")
        if np.abs(length - 1).max() > 0.02:
            faults.append(f"{part} {mat}: {(np.abs(length - 1) > 0.02).sum()} normals are not unit length")
        if turned.mean() > 0.005:
            faults.append(f"{part} {mat}: {100 * turned.mean():.1f} % of triangles face away from their normals")
    return {"sizes": sizes, "faults": faults, "joins": joins(car, folder), "triangles": count, "source": source, "step": step}


def report(car, landmarks, held_out, outlines, skip, documented, tire_diameter, limit=1.5):
    """Command line: no argument checks the surface, a folder of saved sections the parts too."""
    folder = sys.argv[1] if len(sys.argv) > 1 else None
    print("Held out: Transport Canada, whole centimetres")
    for name, value, known, text in held_out:
        print(f"  {name}  {value:7.0f}  recorded {known:5.0f}  difference {value - known:+5.0f} mm  {text}")
    rows = landmark_gaps(car.surface, landmarks, skip)
    for label, group in (("firm", [r for r in rows if r[2] <= LOOSE]), ("loose", [r for r in rows if LOOSE < r[2] < 100])):
        gaps = np.abs([gap for _, gap, _ in group])
        print(f"Fitted: {len(group)} {label} landmarks, median gap to the surface {np.median(gaps):.1f} mm, rms {np.sqrt((gaps**2).mean()):.1f} mm")
        for name, gap, sd in group:
            if abs(gap) > max(12, 1.5 * sd):
                print(f"  {name:16s} {gap:+6.1f} mm  reading sd {sd:.1f}")
    fresh = unseen(car.surface.views, landmarks)
    if fresh:
        far = np.array([np.hypot(*g) for _, _, g in fresh])
        print(f"Held out: {len(far)} point readings in {len({v for v, _, _ in fresh})} photos that no fit has used, median miss {np.median(far):.1f} mm, rms {np.sqrt((far**2).mean()):.1f} mm")
        for (view, name, g), d in sorted(zip(fresh, far), key=lambda q: -q[1])[:8]:
            print(f"  {view:8s} {name:16s} {g[0]:+5.0f} {g[1]:+5.0f} mm across and down the picture")
    for view, count, lift, parts in upper_outlines(car.surface):
        print(f"Held out: upper outline in {view}, {count} places. The photo shows all of it {lift:+.0f} mm higher, which the camera height leaves open")
        print("  after that, photo outside the body in mm: " + ", ".join(f"{part} {gap:+.1f}" for part, gap in parts.items()))
    print("Fitted: photographed outlines, mean and extremes in mm")
    for name, view, _, gap, _ in outlines:
        print(f"  {name:14s} {view:8s} {gap.mean():+6.1f}  {gap.min():+6.1f} to {gap.max():+6.1f}")
    if not folder:
        return 0
    result = built(car, folder, documented, tire_diameter)
    print(f"Finished parts: {result['triangles']} triangles at {result['step']:g} mm, source {result['source'][:12]}")
    for name, value, known in result["sizes"]:
        print(f"  {name:22s} {value:8.1f}  documented {known:7.1f}  difference {value - known:+5.1f} mm")
    for y, gap, place, count in result["joins"]:
        print(f"  join at Y {y:6.0f}  {count} points, widest gap {gap:.3f} mm  {place if gap > 0.2 else ''}")
    for fault in result["faults"]:
        print("  FAULT", fault)
    bad = result["faults"] or any(abs(v - k) > limit for _, v, k in result["sizes"]) or any(join[1] > 0.2 for join in result["joins"])
    return 1 if bad else 0
