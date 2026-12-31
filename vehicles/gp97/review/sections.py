"""Measured 2D section charts for lightweight offline inspection. No renderer.

Cut the native assembled triangles. Keep both endpoints as doubles, as well
as the source row and face number of each segment for auditable distances.
"""

import argparse
import base64
import gzip
import json
from hashlib import sha256
from pathlib import Path

import numpy as np

from tools.grand_prix import REQUIRED, verify_table

from . import glass_edges, plan
from .pack import revision
from .panel_lines import TARGETS, diagram
from .reference import matches_revision
from .source_check import decode, require

# Millimetres aft of the front axle. Several planes pass through small details
# so that each original selection has a useful section in the worksheet.
PLANES = {
    -1085.9: "Front lettering",
    -1000: "Arrowhead",
    -952: "Grilles",
    -825: "Fog lamps",
    -705: "Headlamps",
    -430: "Hood",
    0: "Front axle",
    118: "Front calipers",
    310: "Wipers and cowl",
    520: "A-pillars",
    720: "GTP badges",
    876: "Door mirrors",
    1040: "Windshield header",
    1225: "Front doors",
    1630: "Center pillars",
    1880: "Rear doors",
    2120: "Roof joints",
    2400: "Quarter glass",
    2685: "Rear calipers",
    2807: "Rear axle",
    2980: "Center stop lamp",
    3155: "Fuel door",
    3410: "Trunk",
    3645: "Tail lamps",
    3751.5: "Deck lettering",
    3790: "Exhaust tips",
    3860: "Lower valance",
}


def intersect(p, t, y):
    """Half-open plane convention handles cuts through existing vertices exactly once."""
    high = p[:, 1] > y
    above = high[t]
    hit_rows = np.flatnonzero(above.any(1) & ~above.all(1))
    face = t[hit_rows]
    if not len(face):
        return np.empty((0, 2, 2)), hit_rows
    next_id = face[:, [1, 2, 0]]
    crosses = high[face] != high[next_id]
    u, v = face[crosses], next_id[crosses]
    # Process each shared edge in the same direction for a reproducible junction.
    i, j = np.minimum(u, v), np.maximum(u, v)
    a, b = p[i], p[j]
    hit = a + ((y - a[:, 1]) / (b[:, 1] - a[:, 1]))[:, None] * (b - a)
    # Make cuts through an existing vertex exact even for a fraction of 1.
    hit[b[:, 1] == y] = b[b[:, 1] == y]
    require(np.allclose(hit[:, 1], y, atol=1e-8, rtol=0), "plane coordinates")
    pairs = hit[:, [0, 2]].reshape(-1, 2, 2)
    keep = np.any(pairs[:, 0] != pairs[:, 1], axis=1)
    return pairs[keep], hit_rows[keep]


def lines(batches, box=None, station=None):
    """Share identical in-plane endpoints. Do not weld, round or decimate."""
    segments = np.concatenate([s for s, _, _ in batches])
    q, indices = np.unique(segments.reshape(-1, 2), axis=0, return_inverse=True)
    sources = np.vstack([np.c_[np.full(len(faces), row), faces] for _, row, faces in batches])
    references = np.column_stack((indices.reshape(-1, 2), sources)).astype("<u4")
    if box is not None:
        require(
            box[1] <= station <= box[4]
            and np.all(q.min(0) >= np.array([box[0], box[2]]) - 1e-9)
            and np.all(q.max(0) <= np.array([box[3], box[5]]) + 1e-9),
            "section outside part",
        )
    require(
        np.array_equal(q[references[:, :2]], segments) and np.array_equal(references[:, 2:], sources),
        "section lost source information",
    )

    def encode(a):
        return base64.b64encode(a.tobytes()).decode("ascii")

    return dict(
        points=encode(q.astype("<f8")), edges=encode(references), min=q.min(0).tolist(), max=q.max(0).tolist()
    )


def glass_sections(pane, materials):
    """Compare exposed width at five locations without inferring hidden endpoints.

    The cut is square to the center chord. The station follows the center
    arc from the forward edge. This is a reproducible choice, not a claim
    about the convention behind the parts catalog.
    """
    center = np.asarray(pane["centerYZ"])
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(center, axis=0), axis=1))]
    forward = (center[-1] - center[0]) / pane["bandedChord"]
    height = np.array([-forward[1], forward[0]])
    sections = []
    for fraction in (0.15, 0.25, 0.50, 0.75, 0.85):
        origin = np.array([np.interp(fraction * arc[-1], arc, axis) for axis in center.T])
        batch = []
        for row, p, t in materials:
            q = p[:, 1:] - origin
            local = np.column_stack([p[:, 0], q @ forward, q @ height])
            pieces, faces = intersect(local, t, 0.0)
            batch.append((pieces, row, faces))
        seg = np.concatenate([s for s, _, _ in batch])
        # Require a continuous, single-valued left-to-right section at every
        # join, including the two clear-to-band interfaces and center seam.
        order = np.argsort(seg[:, :, 0], axis=1)
        seg = seg[np.arange(len(seg))[:, None], order]
        seg = seg[np.argsort(seg[:, 0, 0])]
        require(np.array_equal(seg[1:, 0], seg[:-1, 1]), "discontinuous pane cut")
        chord = np.linalg.norm(seg[-1, 1] - seg[0, 0])
        width = np.linalg.norm(seg[:, 1] - seg[:, 0], axis=1).sum()
        require(width >= chord > 0, "pane arc")
        sections.append(
            dict(
                fraction=fraction,
                origin=origin.tolist(),
                width=width,
                chord=chord,
                rise=np.ptp(seg[:, :, 1]),
                trace=lines(batch),
            )
        )
    return dict(axisYZ=height.tolist(), profiles=sections)


def section_charts(folder):
    table = json.loads((folder / "gp97.json").read_bytes())
    verify_table(table)
    require(matches_revision(table, revision(table["source"])), "drawing source")
    panels = {k: [] for k in TARGETS}
    marks = plan.records()
    surrounds = {"A": [], "B": []}
    for name, field in [("gp97.gz", "geometrySha256"), ("gp97Normals.gz", "normalSha256")]:
        require(sha256((folder / name).read_bytes()).hexdigest() == table[field], "chart source")
    proof = json.loads((folder / "proof.json").read_bytes())
    require(proof["revision"] == table["revision"], "section measurements")
    survey = proof["measurements"]["survey"]
    glazing = {name: [] for name in survey["glazing"]}
    planes = {**PLANES, survey["station"]: "Tallest side glass", survey["roofStation"]: "Widest roof joints"}
    require(len(planes) == len(PLANES) + 2, "ambiguous measurement planes")
    sections = {station: {} for station in sorted(planes)}
    raw = 0
    with gzip.open(folder / "gp97.gz") as g, gzip.open(folder / "gp97Normals.gz") as normals:
        for index, row in enumerate(table["entries"]):
            name = row["group"].split("|")[2]
            p, _, t, _ = decode(g, normals, row)
            glass_edges.observe(surrounds, index, name, row["mat"], p, t, intersect)
            if row["mat"] == "paint":
                plan.observe(marks, name, index, p, t)
            if name in glazing and row["mat"] in ("gloss", "solar"):
                glazing[name].append((index, p, t))
            if name in panels and row["mat"] in TARGETS[name]:
                panels[name].append((row["mat"], p, t))
            low, high = p[:, 1].min(), p[:, 1].max()
            for y, slice_ in sections.items():
                if low <= y < high:
                    segments, faces = intersect(p, t, y)
                    raw += len(segments)
                    if len(segments):
                        slice_.setdefault(name, []).append((segments, index, faces))
        require(not g.read(1) and not normals.read(1), "unread chart bytes")
    chart = []
    keys = set()
    for y, parts in sections.items():
        require(bool(parts), "empty cross-section")
        traces = {k: lines(v, table["partBounds"][k], y) for k, v in parts.items()}
        keys.update(traces)
        chart.append(dict(station=y, label=planes[y], traces=traces))
    print(
        len(chart),
        "sections.",
        len(keys),
        "components.",
        raw,
        "input segments. Not intersected:",
        sorted(REQUIRED - keys),
    )
    return dict(
        revision=table["revision"],
        tableSha256=table["tableSha256"],
        materials=[row["mat"] for row in table["entries"]],
        glazing={name: glass_sections(survey["glazing"][name], pieces) for name, pieces in glazing.items()},
        surrounds=glass_edges.finish(surrounds, survey, lines),
        panelLines=diagram(panels),
        plan=plan.finish(marks),
        sourceSegments=raw,
        stations=chart,
    )


def save(value, path):
    with path.open("x", encoding="utf8") as stream:
        json.dump(value, stream, allow_nan=False, separators=(",", ":"))
    print(path.name, path.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    parser.add_argument("chart", type=Path)
    args = parser.parse_args()
    save(section_charts(args.pack), args.chart)
