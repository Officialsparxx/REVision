"""Write the exterior study as a viewer pack: NAME.json with NAME.gz beside it.

Positions keep a 0.1 mm grid in the same frame as the front cradle pack. The pack
records its own status, so it cannot be mistaken for a verified or complete body.

The car is built in five short sections, so no single step needs much time or memory.
Run `python -m vehicles.gp97.pack OUTPUT_FOLDER SECTION` for each section from 0 to 4,
then `python -m vehicles.gp97.pack OUTPUT_FOLDER join`.
"""

import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from .datums import HUB_HEIGHT, PIVOT
from .mesh import Mesh, join
from .parts import PALETTE, assembled
from .shape import body
from .trim import TIP

# How deep one can look into each opening before it falls dark, in mm.
DEPTH = {"headlamp": 95, "taillamp": 60, "grille": 38, "intake": 55, "fogLamp": 95, "fasciaRear": 60, "fasciaFront": 26,
         "exhaust": 60, "mirror": 60, "valance": 40, "windshield": 60, "backlight": 60, "wheels": 130, "decklid": 8}  # fmt: skip
STATUS = "Visual exterior study. Not fit, collision or manufacturing evidence."


def visibility(name, mat, p, n):
    """Share of open surroundings at each point, from the outer surface alone."""
    part = name.split(".")[0]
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
    if part == "exhaust":
        # The body function does not know the tip, so its bore darkens with its own depth.
        bore = (np.abs(p[:, 0]) - TIP[0]) * n[:, 0] * np.sign(p[:, 0]) + (p[:, 2] - TIP[2]) * n[:, 2] < 0
        inside = np.where(bore, np.maximum(inside, TIP[1] - 2 - p[:, 1]), inside)
    seen = 1 / (1 + (inside / DEPTH.get(part, 6.0)) ** 2)
    # Sample the distance to the body along the normal. Corners and ledges come out darker.
    free = sum(w * np.clip(body(p + n * h) / h, 0, 1) for h, w in ((12.0, 0.3), (40.0, 0.35), (110.0, 0.35)))
    seen = np.where(inside > 0.5, seen, 0.25 + 0.75 * free)
    # Surfaces that face the ground receive little light.
    low = np.clip(-n[:, 2], 0, 1) * np.exp(-np.clip(p[:, 2] + HUB_HEIGHT, 0, None) / 450)
    return np.clip(seen * (1 - 0.6 * low), 0, 1)


def encode(mesh, seen):
    """One table row in the viewer's delta-coded layout."""
    # Order points along the car so neighbouring values stay similar.
    order = np.lexsort((mesh.p[:, 2], np.round(mesh.p[:, 0] / 40), np.round(mesh.p[:, 1] / 25)))
    rank = np.empty(len(order), dtype=np.int64)
    rank[order] = np.arange(len(order))
    p, n, seen = mesh.p[order] + PIVOT, mesh.n[order], seen[order]
    t = rank[mesh.t]
    t = np.take_along_axis(t, (t.argmin(1)[:, None] + np.arange(3)) % 3, axis=1)
    t = t[np.lexsort((t[:, 2], t[:, 1], t[:, 0]))]
    turn = lambda q: np.c_[q[:, 0], q[:, 2], -q[:, 1]]  # noqa: E731
    grid = np.round(turn(p) * 10).astype(np.int64)
    if np.abs(grid).max() > 32767:
        raise ValueError("Part lies outside the 16-bit position range.")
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


# Section ends in mm. They keep clear of lamps, mirrors, handles and the fuel door.
SECTIONS = (-1200.0, -70.0, 930.0, 1760.0, 2690.0, 4000.0)


def fingerprint():
    """Identifies the source that a saved section came from. The checks do not affect it."""
    digest = hashlib.sha256()
    for path in sorted(Path(__file__).parent.glob("*.*")):
        if path.suffix in (".py", ".json") and path.stem != "check":
            digest.update(path.name.encode() + path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def save(folder, k, step=9.0):
    """Build one section and keep it on disk, so an interruption costs little work."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    data = {"source": np.array(fingerprint()), "step": np.array(step)}
    for (part, mat), m in assembled(step, SECTIONS[k : k + 2]).items():
        key = f"{part}|{mat}|"
        seen = visibility(part, mat, m.p, m.n)
        data |= {key + "p": m.p, key + "n": m.n, key + "t": m.t.astype(np.int32), key + "seen": seen}
    np.savez(folder / f"section{k}.npz", **data)
    return sum(len(v) for key, v in data.items() if key.endswith("|t"))


def sections(folder):
    """Saved sections in order, each as {(part, material): (mesh, visibility)}. They must share one source."""
    tables, source = [], set()
    for k in range(len(SECTIONS) - 1):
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


def load(folder):
    """The whole car as {(part, material): (mesh, visibility)}."""
    tables, source, step = sections(folder)
    table = {}
    for rows in tables:
        for key, row in rows.items():
            table.setdefault(key, []).append(row)
    rows = {key: (join([m for m, _ in v]), np.concatenate([s for _, s in v])) for key, v in table.items()}
    return rows, source, step


def write(folder, name="gp97-exterior"):
    """Join the saved sections into one pack."""
    folder = Path(folder)
    rows, source, step = load(folder)
    entries, blocks = [], []
    for (part, mat), (mesh, seen) in sorted(rows.items(), key=lambda row: row[0]):
        data, size = encode(mesh, seen)
        entries.append({"group": f"gp97|body|{part}", "mat": mat, **size})
        blocks.append(data)
    raw = b"".join(blocks)
    meta = {"name": "1997 Grand Prix GTP sedan exterior study", "status": STATUS, "source": source, "step_mm": step}
    meta |= {"bytes": len(raw), "palette": PALETTE, "entries": entries}
    (folder / f"{name}.gz").write_bytes(gzip.compress(raw, 6, mtime=0))
    (folder / f"{name}.json").write_text(json.dumps(meta, separators=(",", ":")) + "\n", encoding="utf-8")
    return meta


if __name__ == "__main__":
    out, what = sys.argv[1:3]
    if what == "join":
        done = write(out)
        print(len(done["entries"]), "rows,", sum(e["t"] for e in done["entries"]), "triangles,", done["bytes"], "bytes")
    else:
        print("section", what, save(out, int(what), *map(float, sys.argv[3:4])), "triangles")
