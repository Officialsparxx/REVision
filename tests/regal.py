"""Check the native Regal assembly and independent assembled GLB readback."""

import json
import struct
import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from build_app import add_exterior_review, generate  # noqa: E402

from vehicles.reg97.datums import CAP, NOSE, OPENINGS, RADIUS, TAIL, WB, value  # noqa: E402
from vehicles.reg97.export import PALETTE, STEM, STUDY, assembled, export  # noqa: E402
from vehicles.reg97.garage import review  # noqa: E402


def review_boundaries(directory):
    table, payload = review(directory)
    fleet = json.loads(
        (Path(__file__).resolve().parents[1] / "packs/gm-3800.json").read_text(encoding="utf8")
    )

    def rejects(fn):
        try:
            fn()
        except ValueError:
            return
        raise AssertionError("Unexpected review accepted")

    def check_patch(**values):
        rejects(lambda: add_exterior_review(deepcopy(fleet), {**table, **values}, payload))

    check_patch(target={**table["target"], "year": 1996})
    check_patch(target={**table["target"], "trim": "LS"})
    check_patch(geometrySha256="0" * 64)
    check_patch(assessment={})
    check_patch(layerNotes={})
    check_patch(extraSources={"reg97book": ["Test", "https://example.org", "Test"]})
    check_patch(entries=[dict(e, group="all|hood|shell") for e in table["entries"]])
    for key in ("asset", "exteriorStudy"):
        occupied = deepcopy(fleet)
        car = next(c for c in occupied["cars"] if c["year"] == 1997 and c["model"] == "Regal" and c["origin"] == "US")
        next(v for v in car["variants"] if v["trim"] == "GS")[key] = "existing"
        rejects(lambda: add_exterior_review(occupied, table, payload))
    for key in ("desktop", "community_models", "bench", "archive", "engine_study", "stock_zip", "grand_prix", "grand_prix_cradle"):
        args = {"bench": None, key: "excluded"}
        rejects(lambda: generate(edition=None, modules=None, exterior_review=(table, payload), **args))
    add_exterior_review(fleet, table, payload)
    print("Exact application, private and public build boundaries, evidence and integrity rejection passed.")


def check(directory):
    assert np.isclose(-NOSE, value("front", "mm", "derived"))
    assert np.isclose(TAIL - WB, value("rear", "mm", "derived"))
    assert RADIUS == value("tireRadius", "mm", "derived")
    assert OPENINGS == 9 and CAP == 100
    path = directory / STEM
    meta = json.loads(path.with_suffix(".json").read_text(encoding="utf8"))
    glb = path.with_suffix(".glb").read_bytes()
    assert sha256(path.with_suffix(".gz").read_bytes()).hexdigest() == meta["geometrySha256"]
    (size,) = struct.unpack_from("<I", glb, 12)
    doc = json.loads(glb[20 : 20 + size])
    assert meta["palette"] == json.loads(json.dumps(PALETTE))
    assert meta["units"] == "mm"
    for k, v in STUDY.items():
        assert meta[k] == doc["extras"][k] == v
    assert doc["extras"]["units"] == "m"
    data = memoryview(glb)[28 + size :]

    def array(i, width, dtype):
        spec = doc["accessors"][i]
        view = doc["bufferViews"][spec["bufferView"]]
        assert view["byteLength"] == spec["count"] * width * 4
        return np.frombuffer(data, dtype, spec["count"] * width, view["byteOffset"]).reshape(-1, width)

    groups = {mesh["name"]: iter(mesh["primitives"]) for mesh in doc["meshes"]}
    expected = set()
    worst = 0.0
    for row, ((name, mat, c), p, f) in zip(meta["rows"], assembled().rows(), strict=True):
        expected.add(name)
        assert (row["part"], row["material"], row["corners"]) == (name, mat, c)
        assert row["n"] == len(p) and row["t"] == len(f) * (c - 2)
        assert np.isfinite(p).all() and f.min() >= 0 and f.max() < len(p)
        native = np.ascontiguousarray(p[:, [0, 2, 1]] * [1, 1, -1], dtype="<f8")
        assert row["sha256"] == [
            sha256(x).hexdigest() for x in (native, f.astype("<u4"), bytes([255]) * len(p))
        ]
        # Folded quads or collapsed triangles cannot be fixed by shading.
        a, b, d = p[f[:, :3]].transpose(1, 0, 2)
        n = np.cross(b - a, d - a)
        assert np.all(np.linalg.norm(n, axis=1) > 1e-8), name
        if c == 4:
            n2 = np.cross(d - a, p[f[:, 3]] - a)
            assert np.all((n * n2).sum(1) > 0), name
            triangles = f[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
        else:
            triangles = f
        prim = next(groups[name])
        assert doc["materials"][prim["material"]]["name"] == mat
        pos = array(prim["attributes"]["POSITION"], 3, "<f4")
        indices = array(prim["indices"], 1, "<u4").reshape(-1, 3)
        assert np.array_equal(indices, triangles), name
        assert np.array_equal(pos, (native / 1000).astype("<f4")), name
        worst = max(worst, float(abs(pos.astype(float) * 1000 - native).max()))
    assert set(groups) == expected and all(not list(v) for v in groups.values())
    assert worst == doc["extras"]["maxAxisConversionErrorMM"] and worst < 0.00013
    print(
        f"Original topology and positions checked on {len(groups)} parts. Maximum GLB axis error {worst:g} mm."
    )
    with TemporaryDirectory() as tmp:
        keep = Path(tmp) / "earlier"
        keep.write_text("unchanged", encoding="utf8")
        try:
            export(Path(tmp))
        except FileExistsError:
            assert keep.read_text(encoding="utf8") == "unchanged"
        else:
            raise AssertionError("Non-empty target accepted")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
    review_boundaries(Path(sys.argv[1]))
