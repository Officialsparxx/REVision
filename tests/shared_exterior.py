"""One local exterior for several catalog cars. Uses a single triangle, so no vehicle data is needed.

Run python tests/shared_exterior.py at the repository root.
"""

import gzip
import json
import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from build_app import add_exterior_review  # noqa: E402

from tools.native_geometry import encode_surface, native_summary, row_bytes  # noqa: E402


def application(year, trim="GS"):
    return dict(
        vehicle=f"US {year} Buick Regal {trim}",
        target=dict(make="Buick", model="Regal", year=year, origin="US", trim=trim, body="Sedan", engine="L67",
                    transmission="4T65-E HD", profile="reg97", tire="225/60R16"),
        reference=dict(trims=[trim], body="Sedan", label=f"Test {year}", unit="mm", source="reg98ca",
                       values=dict(length=4984, width=1845, height=1438, wheelbase=2769, frontTrack=1576, rearTrack=1556), note="Test"),
    )  # fmt: skip


def example():
    """The smallest table and payload the builder accepts."""
    points = np.array([[0.0, 0.0, 0.0], [100.0, 0.0, 0.0], [0.0, 100.0, 0.0]], dtype="<f8")
    row, data = encode_surface(points, np.array([[0, 1, 2]], dtype="<u4"), np.full(3, 255, dtype=np.uint8))
    entries = [dict(**row, group="review|hood|hood", mat="review.pearl", shading="corner")]
    payload = gzip.compress(data, mtime=0)
    table = dict(
        vehicle="US 1997½ and 1998 Buick Regal GS",
        applications=[application(1997), application(1998)],
        assessment=dict(accuracy="Visual study", confidence="Low", scope="Test", basis="Test", limits="Test"),
        quality="visual study", units="mm", axes="X left, Y up, Z forward", origin="Midpoint of the front hubs",
        sources=[["Test", "reg98ca"]], palette={"review.pearl": [0.2, 0.0, 0.0, 0.5, 0.2, 1]},
        layers={"hood": "Hood"}, layerNotes={"hood": "Test"}, separation={"hood": [0, 1, 0]},
        entries=entries, nativeSurfaces=native_summary(entries), geometrySha256=sha256(payload).hexdigest(),
        bytes=sum(map(row_bytes, entries)), faces=1,
    )  # fmt: skip
    return table, payload


def regal(fleet, year):
    (car,) = (
        c
        for c in fleet["cars"]
        if (c["make"], c["model"], c["year"], c["origin"]) == ("Buick", "Regal", year, "US")
    )
    return car


def main():
    fleet = json.loads((ROOT / "packs/gm-3800.json").read_text(encoding="utf-8"))
    table, payload = example()

    bound = deepcopy(fleet)
    add_exterior_review(bound, table, payload)
    for before, after in zip(fleet["cars"], bound["cars"], strict=True):
        extra = after["dimensionSets"][: len(after["dimensionSets"]) - len(before["dimensionSets"])]
        shared = [
            a["reference"] for a in table["applications"] if before is regal(fleet, a["target"]["year"])
        ]
        assert extra == shared and after["dimensionSets"][len(extra) :] == before["dimensionSets"]

    def rejects(change, cars=fleet):
        test = deepcopy(table)
        change(test)
        try:
            add_exterior_review(deepcopy(cars), test, payload)
        except ValueError:
            return
        raise AssertionError("Accepted an ambiguous shared exterior")

    apps = lambda *rows: lambda t: t.update(applications=list(rows))  # noqa: E731
    rejects(apps())
    rejects(apps(application(1997)))
    rejects(apps(application(1997), application(1997)))
    rejects(apps(application(1997), application(1996)))
    rejects(apps(application(1997), application(1998, "LS")))
    rejects(apps(application(1997), application(1998) | {"layers": {"hood": "Hood"}}))
    rejects(apps(application(1997), application(1998) | {"assessment": table["assessment"]}))
    rejects(lambda t: t.update(target=application(1997)["target"]))
    rejects(lambda t: t.update(geometrySha256="0" * 64))
    for key in ("asset", "exteriorStudy"):
        taken = deepcopy(fleet)
        next(v for v in regal(taken, 1998)["variants"] if v["trim"] == "GS")[key] = "existing"
        rejects(lambda t: None, taken)

    # A study for a single car still names its target itself.
    single = {k: v for k, v in table.items() if k != "applications"} | application(1998)
    add_exterior_review(deepcopy(fleet), single, payload)
    print(
        "One body bound to two catalog cars. Rejected missing, repeated, conflicting and occupied applications."
    )


if __name__ == "__main__":
    main()
