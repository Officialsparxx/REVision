"""Measure the saved finished surfaces, with explicit endpoints for the CVS comparison."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from ..datums import CVS, FRONT, HUB_HEIGHT, TRACK, WB
from ..mesh import join, rim
from ..pack import sections
from .details import details
from .reference import saved_source


def part(tables, name, material):
    return join([table[name, material][0] for table in tables if (name, material) in table])


def centerline(tables, name, material):
    """The two authored halves meet at X=0. Reject a change to unsplit geometry."""
    m = part(tables, name, material)
    x = m.p[m.t, 0]
    if np.any((x.min(1) < -1e-5) & (x.max(1) > 1e-5)):
        raise ValueError(f"Missing center seam on {name}, slice the crossing faces")
    line = m.p[np.abs(m.p[:, 0]) < 1e-5, 1:]
    if not len(line):
        raise ValueError(f"No center samples for {name}")
    return np.unique(line, axis=0)


def projected_hood(hood, border):
    """Linear continuation of the last crown samples, never the curled-under hem."""
    # The crown ends at the highest point of the trailing section. Sample the same
    # longitudinal span uniformly so a refinement near the lip has no extra weight.
    end = hood[hood[:, 1].argmax(), 0]
    hood = hood[hood[:, 0] <= end]
    border = border[border[:, 0] < border[:, 0].min() + 25]
    glass_m, glass_b = np.polyfit(*border.T, 1)
    cases = []
    for distance in (30, 60, 100):
        y = np.linspace(end - distance, end, 51)
        hood_m, hood_b = np.polyfit(y, np.interp(y, *hood.T), 1)
        meet = (hood_b - glass_b) / (glass_m - hood_m)
        cases.append(
            dict(
                span=distance,
                intersection=meet,
                aheadOfGlass=border[:, 0].min() - meet,
                hoodLine=[hood_m, hood_b],
                glassLine=[glass_m, glass_b],
                crownEnd=end,
            )
        )
    return cases


def crossings(edges, station):
    """Height where each YZ edge crosses the given longitudinal station."""
    (y, z), (v, w) = edges.transpose(1, 2, 0)
    hit = (np.minimum(y, v) <= station) & (np.maximum(y, v) >= station)
    slope = hit & (y != v)
    a = (station - y[slope]) / (v[slope] - y[slope])
    return np.r_[z[slope] + a * (w[slope] - z[slope]), z[hit & ~slope], w[hit & ~slope]]


def tallest_pane(tables, piece):
    """On a linear triangle boundary the span is piecewise linear between vertex stations."""
    pane = part(tables, piece, "solar")
    edges = pane.p[rim(pane)]
    edges = edges[(edges[:, :, 0] > 0).all(axis=1), :, 1:]
    best = (0, 0, 0)
    for station in np.unique(edges[:, :, 0]):
        z = crossings(edges, station)
        if len(z):
            best = max(best, (np.ptp(z), station, z.min()))
    height, y, low = best
    # A division bar or a hole cannot count toward the clear vertical opening.
    if len(np.unique(np.round(crossings(edges, y), 6))) != 2:
        raise ValueError(f"Ambiguous opening at {piece}")
    return dict(piece=piece, height=height, station=y, bottom=low)


def pane_comparison(tables, name):
    """Trace the assembled center seam along real triangle edges, excluding the channel.

    NAGS 1999 p. 135, Pontiac Grand Prix 1997–99 sedan. Units appear to be inches.
    The industry catalog is a part reference. Its size convention is unresolved.
    """
    rows = {
        "windshield": (["DW01288", "DW01289"], [40.4, 61.8]),
        "backlight": (["DB09114", "DB09115"], [36.8, 55.0]),
    }
    numbers, size = rows[name]
    clear = centerline(tables, name, "solar")
    band = centerline(tables, name, "gloss")
    surface = np.unique(np.vstack((clear, band)), axis=0)
    vertices = []
    edges = set()
    for finish in ("solar", "gloss"):
        mesh = part(tables, name, finish)
        vertices.append(mesh.p)
        for a, b in ((0, 1), (1, 2), (2, 0)):
            line = mesh.p[mesh.t[:, [a, b]]]
            on_seam = line[(abs(line[:, :, 0]) < 1e-5).all(1), :, 1:]
            edges.update(tuple(sorted((tuple(u), tuple(v)))) for u, v in on_seam)
    if not all((tuple(a), tuple(b)) in edges for a, b in zip(surface[:-1], surface[1:])):
        raise ValueError("Discontinuous glass center section " + name)

    def arc(points):
        return np.linalg.norm(np.diff(points, axis=0), axis=1).sum()

    return dict(
        catalogParts=numbers,
        catalogSize=size,
        assumedUnit="in",
        catalogMM=(np.array(size) * 25.4).tolist(),
        note="Full replacement size. No measurement definition or equivalence to the exposed surface established.",
        clearArc=arc(clear),
        bandedArc=arc(surface),
        bandedChord=np.linalg.norm(surface[-1] - surface[0]),
        transverseSpan=np.ptp(np.vstack(vertices)[:, 0]),
        clearEnds=clear[[0, -1]].tolist(),
        centerYZ=surface.tolist(),
    )


def survey(tables, extra):
    nose = centerline(tables, "fasciaFront", "paint")[:, 0].min()
    tail = centerline(tables, "fasciaRear", "paint")[:, 0].max()
    hood = centerline(tables, "hood", "paint")
    band = centerline(tables, "windshield", "gloss")
    projections = projected_hood(hood, band)
    a = dict(
        outerSeal=centerline(tables, "windshield", "seal")[:, 0].min() - nose,
        lowerBand=band[:, 0].min() - nose,
        upperBand=centerline(tables, "windshield", "solar")[:, 0].min() - nose,
    )
    b = dict(
        outerSeal=tail - centerline(tables, "backlight", "seal")[:, 0].max(),
        lowerBand=tail - centerline(tables, "backlight", "gloss")[:, 0].max(),
        upperBand=tail - centerline(tables, "backlight", "solar")[:, 0].max(),
    )
    panes = [tallest_pane(tables, "glass." + name) for name in ("front", "rear", "quarter")]
    tallest = max(panes, key=lambda pane: pane["height"])
    rocker = part(tables, "rocker", "paint")
    edge = rocker.p[rocker.t[:, [0, 1, 2, 0]], 1:]
    bottom = crossings(
        np.stack((edge[:, :-1], edge[:, 1:]), axis=2).reshape(-1, 2, 2), tallest["station"]
    ).min()
    roof = extra["roofJoint.L", "seal"][0]
    span = roof.p[:, 0].max() - extra["roofJoint.R", "seal"][0].p[:, 0].min()
    # A requires a real intersection. The black band boundary is only a proxy.
    checks = dict(A=None, B=b["upperBand"], C=tallest["height"], D=tallest["bottom"] - bottom, E=span)
    if not all(q["aheadOfGlass"] > 0 for q in projections):
        raise ValueError("Review the changed hood continuation before reporting A")
    return dict(
        nose=nose,
        tail=tail,
        projections=projections,
        windshield=a,
        backlight=b,
        glazing={key: pane_comparison(tables, key) for key in ("windshield", "backlight")},
        panes=panes,
        station=tallest["station"],
        rocker=bottom,
        roofStation=roof.p[roof.p[:, 0].argmax(), 1],
        model=checks,
        reference={k: CVS[k] for k in checks},
        difference={k: v - CVS[k] if v is not None else None for k, v in checks.items()},
    )


def rolling(tables):
    results = {}
    for end, y, track in (("front", 0, TRACK[0]), ("rear", WB, TRACK[1])):
        name = f"wheels.{end}."
        tire = part(tables, name + "tire", "tire").p
        wheel = part(tables, name + "wheel", "alloy").p
        disc = part(tables, name + "brakes", "cast").p
        lugs = part(tables, name + "wheel", "gloss").p
        for sign, side in ((1, "L"), (-1, "R")):
            p, w, d, h = (q[sign * q[:, 0] > 0] for q in (tire, wheel, disc, lugs))
            hub = np.array([(p[:, 0].max() + p[:, 0].min()) / 2, (p[:, 1].max() + p[:, 1].min()) / 2, 0.0])
            radial = lambda q: np.hypot(q[:, 1] - hub[1], q[:, 2])  # noqa: E731
            rotor = d[radial(d) > 130]
            cap = w[radial(w) < 1]
            if np.linalg.norm(hub - [sign * track / 2, y, 0]) > 0.1 or not len(cap):
                raise ValueError(f"Axle or center cap changed on {end} {side}")
            # The five covered fasteners are separate repeated groups, not measured seats.
            samples = np.split(h, 5)
            # The seam vertex repeats at the end of each revolution. A mean
            # would count it twice and bias the bolt circle by almost a mm.
            centers = np.array([(s[:, 1:].min(0) + s[:, 1:].max(0)) / 2 - hub[1:] for s in samples])
            results[end + side] = dict(
                center=hub.tolist(),
                capOffset=np.max(sign * (cap[:, 0] - hub[0])),
                section=np.ptp(p[:, 0]),
                loadedRadius=-p[:, 2].min(),
                envelopeDiameter=2 * radial(p).max(),
                discDiameter=2 * radial(d).max(),
                discThickness=np.ptp(rotor[:, 0]),
                hatOffset=np.max(sign * (d[:, 0] - hub[0])),
                lugCircle=(2 * np.linalg.norm(centers, axis=1)).tolist(),
            )
    return results


def dimensions(tables, extra):
    cloud = [
        m.p
        for rows in [*tables, extra]
        for (name, _), (m, _) in rows.items()
        if not name.startswith(("wheels.", "mirror", "wipers", "wiper.service"))
    ]
    minimum = np.min([p.min(0) for p in cloud], axis=0)
    maximum = np.max([p.max(0) for p in cloud], axis=0)
    size = maximum - minimum
    mirror_x = [
        m.p[:, 0]
        for rows in [*tables, extra]
        for (name, _), (m, _) in rows.items()
        if name == "mirror" or name.startswith("mirror.")
    ]
    return dict(
        length=size[1],
        width=size[0],
        height=maximum[2] + HUB_HEIGHT,
        withMirrors=np.ptp(np.concatenate(mirror_x)),
    )


def inspection(tables, extra, measured):
    """Compact mesh results to show with the selected car. No assumed tolerances."""
    values = dimensions(tables, extra)
    for k, value in measured["model"].items():
        if value is not None:
            values[k] = value
    values.update(
        station=measured["station"],
        base=measured["rocker"] + values["D"] + HUB_HEIGHT,
        F=-measured["nose"],
        G=measured["tail"] - WB,
        rearSeal=measured["backlight"]["outerSeal"],
        frontBand=measured["windshield"]["upperBand"],
        frontExtension=measured["projections"][1]["intersection"] - measured["nose"],
    )
    # Keep native values here. Round only after the viewer has converted units.
    return {key: float(value) for key, value in values.items()}


def side_diagram(tables):
    """Sparse YZ envelope for the dimension diagram, separate from the unchanged mesh."""
    outlines = []
    panels = {
        "hood",
        "cowl",
        "quarterRoof",
        "rocker",
        "fender",
        "doorFront",
        "doorRear",
        "decklid",
        "spoiler",
        "fasciaFront",
        "fasciaRear",
        "valance",
        "windshield",
        "backlight",
        "headlamp",
        "taillamp",
    }
    for names in [
        panels,
        {"glass.front"},
        {"glass.rear"},
        {"glass.quarter"},
        {"wheels.front.tire"},
        {"wheels.rear.tire"},
    ]:
        body = len(names) > 1
        step = 12 if body else 6
        low, high = np.full(1000, np.inf), np.full(1000, -np.inf)
        for table in tables:
            for (key, mat), (m, _) in table.items():
                if key not in names or (key.startswith("glass.") and mat != "solar"):
                    continue
                # Use intersected edges, including the closing edge of each triangle.
                for j in range(3):
                    a, b = m.t[:, j], m.t[:, (j + 1) % 3]
                    y, z = (m.p[a, 1:] + [FRONT, HUB_HEIGHT]).T
                    v, w = (m.p[b, 1:] + [FRONT, HUB_HEIGHT]).T
                    lo = np.ceil(np.minimum(y, v) / step).astype(int)
                    hi = np.floor(np.maximum(y, v) / step).astype(int)
                    for shift in range(1 + (hi - lo).max()):
                        k = lo + shift
                        hit = (k <= hi) & (v != y)
                        idx = k[hit]
                        q = z[hit] + (idx * step - y[hit]) / (v[hit] - y[hit]) * (w[hit] - z[hit])
                        np.minimum.at(low, idx, q)
                        np.maximum.at(high, idx, q)
        idx = np.flatnonzero(np.isfinite(low))
        ring = np.vstack([np.c_[idx * step, high[idx]], np.c_[idx * step, low[idx]][::-1]])
        outlines.append(np.rint(ring).astype(int).tolist())
    return outlines


def seating(tables, extra):
    """Signed distance to nearby tangent planes. This diagnoses floaters, never physical fit."""
    out = {}
    checks = {
        "noseEmblem": ("fasciaFront", "paint"),
        "frontScript": ("fasciaFront", "paint"),
        "deckScript": ("decklid", "paint"),
        "valanceScript": ("valance", "trim"),
        "doorEmblem.L": ("doorFront", "paint"),
        "roofJoint.L": ("quarterRoof", "paint"),
    }
    for name, (panel, finish) in checks.items():
        m = part(tables, panel, finish)
        p = np.vstack([mesh.p for (key, _), (mesh, _) in extra.items() if key == name])
        distance, index = cKDTree(m.p).query(p)
        normal = (m.n[index] * (p - m.p[index])).sum(axis=1)
        out[name] = dict(
            surface=panel, nearestVertexMax=distance.max(), tangentRange=[normal.min(), normal.max()]
        )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    saved, source, step = sections(args.folder)
    if not saved_source(args.folder, source) or step != 9:
        raise ValueError("Unexpected source revision or section spacing")
    additions, _ = details()
    print(
        json.dumps(
            dict(
                dimensions=dimensions(saved, additions),
                survey=survey(saved, additions),
                rolling=rolling(saved),
                seating=seating(saved, additions),
            ),
            indent=2,
            allow_nan=False,
        )
    )
