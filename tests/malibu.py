"""Build against the native source before comparing any derivatives.

Run python tests/malibu.py <export-directory> at repository root.
"""

import gzip
import json
import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build_app import add_exterior_review, bind_review_family

from vehicles.mal14.applications import APPLICATIONS, HUB, NOMINAL, TF, TR, WB, WHEELS
from vehicles.mal14.catalog import evidence, review
from vehicles.mal14.export import encode, original_exterior
from vehicles.mal14.garage import inputs
from vehicles.mal14.master import active, build
from vehicles.mal14.measure import compare
from vehicles.mal14.native import finish, read
from vehicles.mal14.photos import analyze

# Trim order is deliberate, with two explicit packages after the eight series.
EXPECTED = {
    "1LS": ("1B", "LKW", "R1H"),
    "1FL": ("1A", "LKW", "R1H"),
    "1LT": ("1C", "LKW", "R1H"),
    "2LT": ("1E", "LKW", "Q48"),
    "3LT": ("1G", "LTG", "Q48"),
    "1LZ": ("1H", "LKW", "PZJ"),
    "2LZ": ("1J", "LTG", "PZJ"),
    "2SA": ("1F", "LUK", "R1U"),
    "1LT-PC": ("1C", "LKW", "R1U"),
    "2LZ-EE": ("1J", "LTG", "Q68"),
}


def check_mesh(name, p, f):
    assert len(p) > 0 and len(f) > 0 and np.isfinite(p).all()
    assert f.max() < len(p) and len(np.unique(f)) == len(p), name
    a, b, c = p[f[:, :3]].transpose(1, 0, 2)
    n = np.cross(b - a, c - a)
    assert np.all(np.sum(n * n, axis=1) > 1e-20), name
    if f.shape[1] == 4:
        # Check the exact diagonal used by the Garage and GLB.
        second = np.cross(c - a, p[f[:, 3]] - a)
        assert np.all(np.sum(n * second, axis=1) > 0), name


def check_source(source, table, rows):
    error = 0
    exterior = sha256()
    assert set(table["cabinLayers"]).issubset(table["layers"])
    assert len(table["layers"]) == 51 and len(table["cabinLayers"]) == 21
    assert len(table["cabinViews"]) == 8
    for i, (item, _, _) in enumerate(source):
        assert (item["layer"] in table["cabinLayers"]) == (i >= 938)
    assert len(rows) == table["nativeSurfaces"]["rows"]
    for (item, p, f), (row, q, g) in zip(source, rows, strict=True):
        name = item["part"]
        encoded, data = encode(item, p, f)
        if item["layer"] not in table["cabinLayers"]:
            exterior.update(data)
        assert encoded == row, name
        assert np.array_equal(p, q) and np.array_equal(f, g), name
        check_mesh(name, p, f)
        converted = (p * 0.001).astype("f4").astype(float) * 1000
        error = max(error, float(np.max(np.abs(converted - p))))
        check_mesh(name, converted, f)
    assert error < 0.00013
    assert original_exterior(table["entries"], exterior) == table["preservedExterior"]
    print(table["nativeSurfaces"], f"Max float32 component change {error:.8f} mm", flush=True)


def check_cabin(app, selection, chosen, parts):
    stock = selection["equipment"]
    ls = app.code in ("1LS", "1FL")
    single = ls or app.code.startswith("1LT")
    power = app.code not in ("1LS", "1FL", "1LT")
    assert ("cd.display" in parts) == ls
    assert ("touch.glass" in parts) == (not ls)
    assert ("single.fan" in parts) == single
    assert ("dual.fan" in parts) == (not single)
    assert ("handwheel.lace" in parts) == (not single)
    assert ("driverSeat.power" in parts) == power
    assert ("passengerSeat.power" in parts) == app.luxury
    assert ("heated.pad" in parts) == app.luxury
    assert ("ac.cover" in parts) == (app.code == "2LZ-EE")
    assert ("ceiling.open" in parts) == app.sunroof
    assert ("ceiling.solid" in parts) == (not app.sunroof)
    assert ("assist.economy" in parts) == (app.engine == "LUK")
    assert ("stopStart.legend" in parts) == (app.engine == "LKW")
    assert ("turbo.scale" in parts) == (app.engine == "LTG")
    assert stock["upholstery"] == ("cloth" if ls else "leather" if app.luxury else "premium")
    for item, row, _ in chosen:
        if item["part"] == "seat.back.insert.L":
            assert finish(row, selection) == "review." + stock["upholstery"]
    wheel = parts["handwheel.grip"]
    np.testing.assert_allclose(np.ptp(wheel[:, 0]), 14.5 * 25.4, atol=1e-9, rtol=0)
    if not ls:
        from vehicles.mal14.headunit import COSINE, SINE

        screen = parts["touch.glass"]
        diagonal = np.hypot(np.ptp(screen[:, 0]), np.ptp(screen[:, 2] * COSINE - screen[:, 1] * SINE))
        np.testing.assert_allclose(diagonal, 7 * 25.4, atol=1e-8, rtol=0)


def check_selection(app, selection, source, rows):
    assert EXPECTED[app.code] == (app.series, app.engine, app.wheel)
    assert app.code == selection["code"]
    assert "Low" == selection["assessment"]["confidence"]
    stock = selection["equipment"]
    assert (stock["lamps"] == "reflector") == (app.code == "1LS")
    assert (
        (stock["handles"] == "chrome")
        == (stock["rearLights"] == "led")
        == (stock["valance"] == "brightTips")
        == app.luxury
    )
    assert (stock["mirrors"] == "black") == (app.code in ("1FL", "1LS"))
    assert (stock["roof"] == "sunroof") == app.code.startswith("2LZ")
    assert (stock["inserts"] == "roundFog") == app.fog
    assert (stock.get("molding") == "molding") == (app.code == "1LT-PC")
    assert (stock["camera"] == "camera") == bool(app.package)
    chosen = []
    for (item, _, _), (row, p, _) in zip(source, rows, strict=True):
        key = finish(row, selection)
        assert active(item, app) == bool(key)
        if key:
            expected = item.get("finishes", {}).get(stock[item["slot"]], item["material"])
            assert key == "review." + expected
            chosen.append((item, row, p))
    assert len(chosen) == selection["selectedRows"]
    assert sum(row["t"] for _, row, _ in chosen) == selection["selectedFaces"]
    assert {i["layer"] for i, _, _ in chosen} == selection["layerNotes"].keys()
    parts = {i["part"]: p for i, _, p in chosen}
    check_cabin(app, selection, chosen, parts)
    assert parts["driver.key"][:, 0].min() > 0
    if app.engine == "LKW":
        from vehicles.mal14.body import BOOT
        from vehicles.mal14.form import base

        z = 830
        seam = base(np.interp(z, BOOT[:, 1], BOOT[:, 0]), z)[0]
        eco = parts["ecoLeft.face"]
        assert abs(eco[:, 2].min() + HUB - z) < 1e-8
        # Small corner fillet and curved skin. Check near the lower corner.
        assert abs(seam - eco[eco[:, 2] < z + 2 - HUB, 0].max() - 38) < 0.25
    elif app.engine == "LUK":
        assert parts["ecoRight.face"][:, 0].max() < 0
    else:
        assert parts["turbo.letters"][:, 0].min() > 0
    assert {k for k in parts if k.startswith("fuel.")} == {"fuel.lid.R", "fuel.edge.R", "fuel.reveal.R"}
    assert parts["fuel.lid.R"][:, 0].max() < 0 and parts["fuel.lid.R"][:, 1].min() > WB
    wheel = WHEELS[app.wheel]
    for axle, y, t in (("front", 0, TF), ("rear", WB, TR)):

        def feature(tag, side):
            (p,) = [
                v for k, v in parts.items() if k.startswith(axle + ".") and k.endswith("." + tag + "." + side)
            ]
            return p

        for sign, side in ((1, "L"), (-1, "R")):
            center = np.array([sign * t / 2, y, 0])
            wall = feature("wall", side)
            lo, hi = wall[:, 0].min(), wall[:, 0].max()
            np.testing.assert_allclose(
                [(hi + lo) / 2, hi - lo], [center[0], wheel.section], atol=1e-9, rtol=0
            )
            tread = feature("tread", side) - center
            np.testing.assert_allclose(
                [tread[:, 1].min(), tread[:, 1].max(), tread[:, 2].min(), tread[:, 2].max()],
                [-wheel.radius, wheel.radius, -HUB, wheel.radius],
                atol=1e-7,
                rtol=0,
            )
            # Axes of the cosmetic recesses only. These aren't drilled seats.
            lug = (feature("lugRim", side) - center).reshape(5, 2, 48, 3).mean(axis=2)
            phase = np.arange(5) * (2 * np.pi / 5)
            target = 60 * np.column_stack((np.sin(phase), np.cos(phase)))
            for ring in (0, 1):
                np.testing.assert_allclose(lug[:, ring, 1:], target, atol=1e-9, rtol=0)
            np.testing.assert_array_equal(feature("wall", "R"), feature("wall", "L") * [-1, 1, 1])
    body = [p for i, _, p in chosen if i["layer"] != "mirrors"]
    span = np.max([p.max(axis=0) for p in body], axis=0) - np.min([p.min(axis=0) for p in body], axis=0)
    # A drawing check only. The numerical threshold is not a vehicle tolerance.
    np.testing.assert_allclose(span, [NOMINAL[k] for k in ("width", "length", "height")], atol=0.1, rtol=0)
    print(app.code, selection["selectedFaces"], "triangles, W/L/H in mm", span.round(4), flush=True)


def binding_tests(table, blob):
    t = table.copy()
    catalog = t.pop("localCatalog")
    fleet = {"cars": [], "sources": {}}
    profiles = {}
    add_exterior_review(fleet, t, blob, profiles=profiles, catalog=catalog)
    assert len(fleet["cars"]) == 1 and list(profiles) == [catalog["id"]]
    assert len(fleet["cars"][0]["dimensionSets"]) == len(t["applications"]) + 1
    assert len(catalog["car"]["dimensionSets"]) == 1

    def reject(change):
        info, cat = deepcopy(t), deepcopy(catalog)
        test = {"cars": [], "sources": fleet["sources"]}
        profiles = {}
        change(info, cat, test, profiles)
        try:
            bind_review_family(test, profiles, info, cat)
        except ValueError:
            return
        raise AssertionError("Accepted conflicting application")

    for prop, val in (
        ("asset", "stock"),
        ("exteriorStudy", "active"),
        ("host", "host"),
        ("engine", "L67"),
        ("transmission", "other"),
        ("body", "coupe"),
    ):
        reject(lambda t, c, f, p: c["car"]["variants"][2].update({prop: val}))
    for prop, val in (("tire", "P0"), ("pcd", 115), ("face", "Q68"), ("origin", "CA")):
        reject(lambda t, c, f, p: t["applications"][0]["target"].update({prop: val}))
    reject(lambda t, c, f, p: c["profile"].update(diagramOnly=False))
    reject(lambda t, c, f, p: p.update({c["id"]: {}}))
    reject(lambda t, c, f, p: f["cars"].append(c["car"]))
    reject(lambda t, c, f, p: t["applications"][0].update(code="1FL"))
    reject(lambda t, c, f, p: t["applications"][7]["equipment"].update(tires="17A"))
    reject(lambda t, c, f, p: t["applications"][9].update(selectedFaces=1))
    reject(lambda t, c, f, p: t["applications"][2].update(layers={}))
    reject(lambda t, c, f, p: t["applications"][3]["layerNotes"].pop("fuelDoor"))
    reject(lambda t, c, f, p: t["entries"][0].update(finishes={"common": "review.unknown"}))
    reject(lambda t, c, f, p: t["entries"][-1].update(choice="unused"))
    try:
        add_exterior_review(
            {"cars": [], "sources": {}}, dict(t, geometrySha256="0" * 64), blob, profiles={}, catalog=catalog
        )
    except ValueError:
        pass
    else:
        raise AssertionError("Accepted incorrect file hash")
    print("Rejected ambiguous, conflicting, incomplete and stale selections.")


def run(directory):
    table, blob = inputs(directory)
    with gzip.open(directory / "Malibu-2014.gz") as stream:
        assert sha256(stream.read(182454072)).hexdigest() == table["preservedExterior"]["decodedSha256"]
    decoded, rows = read(directory)
    assert table == decoded
    assert [a.code for a in APPLICATIONS] == list(EXPECTED)
    assert {k: table[k] for k in review(table["entries"])} == review(table["entries"])
    source = build()
    check_source(source, table, rows)

    def saved(key):
        return json.loads((directory / "Evidence" / (key + ".json")).read_text(encoding="utf-8"))

    for app, selection in zip(APPLICATIONS, table["applications"], strict=True):
        check_selection(app, selection, source, rows)
        assert saved(app.code) == evidence(app)
    assert saved("Photo-comparisons") == analyze(source)
    assert saved("Side-opening") == compare(source)
    binding_tests(table, blob)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
