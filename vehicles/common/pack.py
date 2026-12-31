"""Write an exterior study as a viewer pack: NAME.json with NAME.gz beside it.

Positions keep a 0.1 mm grid. The pack records its own status, so it cannot be mistaken
for a verified or complete body. A car is built in short sections, so no single step needs
much time or memory, and an interruption costs little work.
"""

import gzip
import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .kit import BOTH
from .mesh import EMPTY, Mesh, clip, join

STATUS = "Visual exterior study. Not fit, collision or manufacturing evidence."
MARGIN = 70.0


@dataclass
class Car:
    """What the packing code has to know about one car."""

    key: str
    name: str
    title: str
    folder: Path
    surface: object
    build: object
    palette: dict
    # Section ends along Y. They keep clear of lamps, mirrors, handles and small parts.
    sections: tuple
    # Parts that stand on their own go to one section whole.
    single: tuple
    hub_height: float
    pivot: tuple = (0.0, 0.0, 0.0)
    # How deep one can look into each opening before it falls dark, in mm.
    depth: dict = field(default_factory=dict)
    # Tubes the body function does not know: name, centre (X, Z), rear end Y and whether it runs aft.
    bores: tuple = ()
    step: float = 9.0


def assembled(car, step, section=None):
    """Both sides, combined by group and material.

    A section is one length of the car. It is built with a margin and trimmed afterwards,
    so its ends carry no false edges and meet the next section point for point.
    """
    table = {}
    low, high = section or (-1e4, 1e4)
    # Evening out the net moves points up to five steps from its end, so the overlap covers more.
    margin = max(MARGIN, 5.5 * step)
    for name, mat, m, copies in car.build(step, (low - margin, high + margin) if section else None):
        if section and name.split(".")[0] in car.single:
            middle = (m.p[:, 1].min() + m.p[:, 1].max()) / 2
            m = m if low <= middle < high else EMPTY
        elif section:
            m = clip(clip(m, lambda p: p[:, 1] - low), lambda p: high - p[:, 1])
        table.setdefault((name, mat), []).extend(m if side > 0 else m.mirrored() for side in copies or BOTH)
    return {key: m for key, rows in table.items() if len((m := join(rows)).t)}


def visibility(car, name, mat, p, n):
    """Share of open surroundings at each point, from the outer surface alone."""
    part, body = name.split(".")[0], car.surface
    if part in ("wheelhouse", "backing"):
        return np.full(len(p), 0.35)
    if mat in ("solar", "outerlens"):
        return np.ones(len(p))
    if part == "innerTrim":
        return np.full(len(p), 0.45)
    if part == "wheels":
        # The body function ignores the wheel openings, so shade by depth behind the arch.
        out = np.clip((np.abs(p[:, 0]) - 700) / 160, 0, 1)
        return (0.22 + 0.78 * out * out * (3 - 2 * out)) * (1 - 0.5 * np.clip((p[:, 2] - 150) / 190, 0, 1))
    inside = np.clip(-body(p) - 1.5, 0, None)
    for bore, (x, z), end in car.bores:
        if part == bore:
            wall = (p[:, 0] - x) * n[:, 0] + (p[:, 2] - z) * n[:, 2] < 0
            inside = np.where(wall, np.maximum(inside, end - 2 - p[:, 1]), inside)
    seen = 1 / (1 + (inside / car.depth.get(part, 6.0)) ** 2)
    # Sample the distance to the body along the normal. Corners and ledges come out darker.
    free = sum(w * np.clip(body(p + n * h) / h, 0, 1) for h, w in ((12.0, 0.3), (40.0, 0.35), (110.0, 0.35)))
    seen = np.where(inside > 0.5, seen, 0.25 + 0.75 * free)
    # Surfaces that face the ground receive little light.
    low = np.clip(-n[:, 2], 0, 1) * np.exp(-np.clip(p[:, 2] + car.hub_height, 0, None) / 450)
    return np.clip(seen * (1 - 0.6 * low), 0, 1)


def encode(mesh, seen, pivot):
    """One table row in the viewer's delta-coded layout."""
    # Order points along the car so neighbouring values stay similar.
    order = np.lexsort((mesh.p[:, 2], np.round(mesh.p[:, 0] / 40), np.round(mesh.p[:, 1] / 25)))
    rank = np.empty(len(order), dtype=np.int64)
    rank[order] = np.arange(len(order))
    p, n, seen = mesh.p[order] + pivot, mesh.n[order], seen[order]
    t = rank[mesh.t]
    t = np.take_along_axis(t, (t.argmin(1)[:, None] + np.arange(3)) % 3, axis=1)
    t = t[np.lexsort((t[:, 2], t[:, 1], t[:, 0]))]
    turn = lambda q: np.c_[q[:, 0], q[:, 2], -q[:, 1]]  # noqa: E731
    grid = np.round(turn(p) * 10).astype(np.int64)
    if np.abs(grid).max() > 32767:
        raise ValueError("Part lies outside the 16-bit position range. Set the car's pivot near its middle.")
    tilt = np.round(turn(n) * 2047).astype(np.int64)
    delta = lambda q: np.diff(q, axis=0, prepend=0)  # noqa: E731
    light = np.round(np.clip(seen, 0, 1) * 255).astype(np.uint8)
    data = b"".join(
        [
            delta(grid).astype(np.int16).tobytes(),
            delta(tilt).astype(np.int16).tobytes(),
            delta(t).astype(np.uint32).tobytes(),
            light.tobytes() + b"\0" * (-len(light) % 4),
        ]
    )
    return data, {"n": len(p), "t": len(t)}


def fingerprint(car):
    """Identifies the source that a saved section came from. Checks, year records and writers do not affect it."""
    digest = hashlib.sha256()
    for folder in (Path(__file__).parent, car.folder):
        for path in sorted(folder.glob("*.*")):
            if path.suffix in (".py", ".json") and path.stem not in ("check", "cameras", "garage", "years"):
                digest.update(path.name.encode() + path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def save(car, folder, k, step=None):
    """Build one section and keep it on disk."""
    folder, step = Path(folder), step or car.step
    folder.mkdir(parents=True, exist_ok=True)
    data = {"source": np.array(fingerprint(car)), "step": np.array(step)}
    for (part, mat), m in assembled(car, step, car.sections[k : k + 2]).items():
        key = f"{part}|{mat}|"
        seen = visibility(car, part, mat, m.p, m.n)
        data |= {key + "p": m.p, key + "n": m.n, key + "t": m.t.astype(np.int32), key + "seen": seen}
    np.savez(folder / f"section{k}.npz", **data)
    return sum(len(v) for key, v in data.items() if key.endswith("|t"))


def sections(car, folder):
    """Saved sections in order, each as {(part, material): (mesh, visibility)}. They must share one source."""
    tables, source = [], set()
    for k in range(len(car.sections) - 1):
        with np.load(Path(folder) / f"section{k}.npz") as f:
            source.add((str(f["source"]), float(f["step"])))
            table = {}
            for key in f.files:
                if key.endswith("|p"):
                    key = key[:-1]
                    m = Mesh(f[key + "p"], f[key + "n"], f[key + "t"].astype(np.int64))
                    table[tuple(key.split("|")[:2])] = (m, f[key + "seen"])
            tables.append(table)
    if len(source) != 1:
        raise ValueError("The saved sections come from different sources. Build them all again.")
    return tables, *source.pop()


def load(car, folder):
    """The whole car as {(part, material): (mesh, visibility)}."""
    tables, source, step = sections(car, folder)
    table = {}
    for rows in tables:
        for key, row in rows.items():
            table.setdefault(key, []).append(row)
    rows = {key: (join([m for m, _ in v]), np.concatenate([s for _, s in v])) for key, v in table.items()}
    return rows, source, step


def write(car, folder):
    """Join the saved sections into one pack."""
    folder = Path(folder)
    rows, source, step = load(car, folder)
    entries, blocks = [], []
    for (part, mat), (mesh, seen) in sorted(rows.items(), key=lambda row: row[0]):
        data, size = encode(mesh, seen, car.pivot)
        entries.append({"group": f"{car.key}|body|{part}", "mat": mat, **size})
        blocks.append(data)
    raw = b"".join(blocks)
    # Stored = vehicle position plus pivot, in tenths of a millimetre, turned to (X, up, -aft).
    meta = {"name": car.title, "status": STATUS, "source": source, "step_mm": step, "pivot_mm": list(car.pivot)}
    meta |= {"bytes": len(raw), "palette": car.palette, "entries": entries}
    (folder / f"{car.name}.gz").write_bytes(gzip.compress(raw, 6, mtime=0))
    (folder / f"{car.name}.json").write_text(json.dumps(meta, separators=(",", ":")) + "\n", encoding="utf-8")
    return meta


def main(car):
    """Command line: OUTPUT_FOLDER SECTION [STEP] for each section, then OUTPUT_FOLDER join."""
    out, what = sys.argv[1:3]
    if what == "join":
        done = write(car, out)
        print(len(done["entries"]), "rows,", sum(e["t"] for e in done["entries"]), "triangles,", done["bytes"], "bytes")
    else:
        print("section", what, save(car, out, int(what), *map(float, sys.argv[3:4])), "triangles")
