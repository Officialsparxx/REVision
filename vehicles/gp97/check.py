"""Compare the exterior study with documented sizes, held-out measurements and photo readings.

Run `python -m vehicles.gp97.check` for the surface alone. Add the folder of saved sections
to check the finished parts as well. A small difference shows agreement with the named
reference only. It is not a tolerance and does not establish fit.
"""

import sys

import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

from .cameras import EVIDENCE, HALF, photo_ray
from .datums import CVS, DOCUMENTED, HUB_HEIGHT, NOSE, TAIL, TIRE_RADIUS, WB
from .outline import lift
from .pack import SECTIONS, load, sections
from .parts import SINGLE, backlight, lower_outline, openings
from .shape import LANDMARKS, body, hood_edge, normals

# Landmarks that do not lie on the outer surface, or only fix a camera.
OFF_SURFACE = {"ground", "roofTop", "wheelF", "wheelR", "lampInMid", "mirrorOut", "outlet", "spoiler", "plate"}
# Read on the lens or edge inside an opening, behind the outer surface.
RECESSED = {"fog", "grilleInLow"}
# Seen almost head-on in the photos, so their depth is only known within this many mm.
LOOSE = 15.0


def held_out():
    """Legacy construction-line proxies. Use review.measure for finished panel readings."""
    _, glass, _, _, _ = openings()
    sill = lower_outline()

    def cut(shape, y):
        low, high = shape.intersection(sh.LineString([(y, -400), (y, 1400)])).bounds[1::2]
        return low, high

    stations = np.arange(900, 2260, 10.0)
    low, high = np.array([cut(glass, y) for y in stations]).T
    k = int(np.argmax(high - low))
    door = openings()[0]
    seam = lift([(stations[k], cut(door, stations[k])[1])], "side")[0, 0]
    rear = np.array(backlight().exterior.coords)
    base = rear[np.abs(rear[:, 0]) < 200][:, 1].max()
    model = {
        "A": (float(hood_edge(0)) - NOSE, "nose to hood edge, no projected glass intersection"),
        "B": (TAIL - base, "tail to the drawn rear opening, before seals and shadow bands"),
        "C": (high[k] - low[k], f"tallest drawn opening on 10 mm samples, at Y {stations[k]:.0f}"),
        "D": (low[k] - cut(sill, stations[k])[0], "sill to drawn opening at that place"),
        "E": (2 * seam, "door seam span at that place, before roof moldings"),
    }
    return [(name, value, CVS[name], text) for name, (value, text) in model.items()]


def landmark_gaps():
    """Distance from each solved landmark to the surface that was shaped to them."""
    rows = []
    for name, q in LANDMARKS["points"].items():
        if name in OFF_SURFACE:
            continue
        p = np.array(q["at"])[None]
        n = normals(p)[0]
        rows.append((name, float(body(p)[0]), float(np.linalg.norm(n * q["sd"]))))
    return rows


def silhouette_gaps():
    """Closest approach of each photographed edge ray. Negative means the body is too large."""
    out = []
    for q in EVIDENCE["silhouettes"]:
        eye, d = photo_ray(LANDMARKS["cameras"][q["view"]], q["pixels"], q["view"])
        t = np.repeat(np.linspace(2200, 9500, 240)[None], len(d), 0)
        width = 7300 / 240
        for _ in range(3):
            f = body((eye + d[:, None] * t[..., None]).reshape(-1, 3)).reshape(t.shape)
            best = t[np.arange(len(t)), f.argmin(1)]
            t, width = best[:, None] + np.linspace(-width, width, 24), width / 12
        out.append((q["name"], q["view"], f.min(1)))
    return out


def built(folder):
    """Sizes, joins and basic mesh health of the saved sections."""
    rows, source, step = load(folder)
    points = {key: m.p for key, (m, _) in rows.items()}
    on_body = np.vstack([p for (part, _), p in points.items() if part.split(".")[0] not in ("mirror", "wheels")])
    wheels = {end: points[f"wheels.{end}.wheel", "alloy"] for end in ("front", "rear")}
    middle = {end: (p.min(0) + p.max(0)) / 2 for end, p in wheels.items()}
    tire = points["wheels.front.tire", "tire"]
    sizes = [
        ("length", np.ptp(on_body[:, 1]), DOCUMENTED["length"][0]),
        ("width without mirrors", np.ptp(on_body[:, 0]), DOCUMENTED["width"][0]),
        ("height", on_body[:, 2].max() + HUB_HEIGHT, DOCUMENTED["height"][0]),
        ("wheelbase", middle["rear"][1] - middle["front"][1], WB),
        ("tire diameter", 2 * tire[:, 2].max(), 2 * TIRE_RADIUS),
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
    return {"sizes": sizes, "faults": faults, "joins": joins(folder), "triangles": count, "source": source, "step": step}


def joins(folder):
    """Widest distance from a cut point to the matching part of the next section, at each join."""
    tables, _, _ = sections(folder)
    out = []
    for y, before, after in zip(SECTIONS[1:-1], tables, tables[1:]):
        gap, place, count = 0.0, "", 0
        for key in sorted({*before, *after}):
            if key[0].split(".")[0] in SINGLE:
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


def main(folder=None):
    print("Construction proxies only. Compare finished sections via vehicles.gp97.review.measure.")
    for name, value, known, text in held_out():
        print(f"  {name}  {value:7.0f}  recorded {known:5.0f}  difference {value - known:+5.0f} mm  {text}")
    rows = [r for r in landmark_gaps() if r[0] not in RECESSED]
    for label, group in (("firm", [r for r in rows if r[2] <= LOOSE]), ("loose", [r for r in rows if r[2] > LOOSE])):
        gaps = np.abs([gap for _, gap, _ in group])
        print(f"Fitted: {len(group)} {label} landmarks, median gap to the surface {np.median(gaps):.1f} mm, rms {np.sqrt((gaps**2).mean()):.1f} mm")
        for name, gap, sd in group:
            if abs(gap) > max(10, sd):
                print(f"  {name:16s} {gap:+6.1f} mm  reading sd {sd:.1f}")
    print("Fitted: photographed outlines, mean and extremes in mm")
    for name, view, gap in silhouette_gaps():
        print(f"  {name:14s} {view:6s} {gap.mean():+6.1f}  {gap.min():+6.1f} to {gap.max():+6.1f}")
    if not folder:
        return 0
    result = built(folder)
    print(f"Finished parts: {result['triangles']} triangles at {result['step']:g} mm, source {result['source'][:12]}")
    for name, value, known in result["sizes"]:
        print(f"  {name:22s} {value:8.1f}  documented {known:7.1f}  difference {value - known:+5.1f} mm")
    for y, gap, place, count in result["joins"]:
        print(f"  join at Y {y:6.0f}  {count} points, widest gap {gap:.3f} mm  {place if gap > 0.2 else ''}")
    for fault in result["faults"]:
        print("  FAULT", fault)
    bad = result["faults"] or any(abs(v - k) > 1.5 for _, v, k in result["sizes"]) or any(join[1] > 0.2 for join in result["joins"])
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:2]))
