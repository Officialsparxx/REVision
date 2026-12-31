"""Build an offline LS1 reference from the evidence and nominal geometry, without a host car."""

import argparse
import base64
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
RINGS = ("front-seal", "rear-seal", "clutch-facing")
ORDER = (1, 8, 7, 2, 6, 5, 4, 3)


def read(name):
    return json.loads((HERE / f"{name}.json").read_text(encoding="utf-8"))


def parameters(record):
    """Convert the selected documented or provisional inputs once, keeping unknowns null."""
    dims = {}
    for row in record["dimensions"]:
        key, value = row["id"], row["value"]
        if key in dims or (row["status"] == "unknown") != (value is None):
            raise ValueError(f"Inconsistent dimension {key}")
        if value is not None:
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"Expected a positive dimension for {key}")
            value *= {"mm": 1, "in": 25.4, "deg": 1}[row["unit"]]
        dims[key] = value
    return dims


def cylinder(number, dims):
    left = number % 2 == 1
    station = (number - 1) // 2 * dims["pitch"] + (0 if left else dims["stagger"])
    bank = (1 if left else -1) * dims["included"] / 2
    angle = math.radians(bank)
    x, z = math.sin(angle), math.cos(angle)
    deck = dims["deck"]
    bottom = deck - dims["stroke"]
    return {
        "number": number,
        "bank": "Left" if left else "Right",
        "station": station,
        "normal": [x, 0, z],
        "deckCenter": [deck * x, station, deck * z],
        "strokeBase": [bottom * x, station, bottom * z],
        "fireDeg": ORDER.index(number) * 90,
    }


def master():
    core = read("core")
    dims = parameters(core)
    if not (dims["pitch"] > dims["bore"] and dims["deck"] > dims["stroke"] > 0):
        raise ValueError("Impossible LS1 bore spacing or stroke")
    if dims["rod"] <= dims["stroke"] / 2 or dims["included"] != 90:
        raise ValueError("Unsupported crank mechanism")
    rings = {}
    for name in RINGS:
        record = read(name)
        size = parameters(record)
        if size["outside"] <= size["inside"] or size["axialPosition"] is not None:
            raise ValueError(f"{name} requires an independent open annulus")
        rings[name] = {"record": record, "mm": size}
    return {
        "id": "ls1-datums-01",
        "units": "mm, deg",
        "record": core,
        "dimensions": dims,
        "firingOrder": ORDER,
        "cylinders": [cylinder(n, dims) for n in range(1, 9)],
        "displacementCC": 8 * math.pi * (dims["bore"] / 2) ** 2 * dims["stroke"] / 1000,
        "hostTransform": None,
        "independentParts": rings,
        "interfaces": read("interfaces"),
        "stock": read("applications"),
    }


def build(destination):
    # New review directory only. Never overwrite an earlier checked export.
    data = master()
    destination.mkdir(exist_ok=False, parents=True)
    from cad import export_references

    report = export_references(data, destination)
    for name, value in (("LS1-reference", data), ("CAD-checks", report)):
        (destination / f"{name}.json").write_text(
            json.dumps(value, indent=2, allow_nan=False, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    template = (HERE / "study.html").read_text(encoding="utf-8")
    script = (HERE / "diagram.js").read_text(encoding="utf-8")
    if template.count("/* diagram */") != 1 or template.count("<!-- data -->") != 1:
        raise ValueError("Bad template placeholders in study.html")
    # Local file links may cross opaque origins. Keep one self-contained, byte-exact copy.
    files = {
        name: base64.b64encode((destination / name).read_bytes()).decode("ascii")
        for name in (*report, "LS1-reference.json")
    }
    html = template.replace("/* diagram */", script).replace("<!-- data -->", json.dumps(files))
    (destination / "LS1.html").write_text(html, encoding="utf-8")
    print(f"{len(report)} STEP files checked. Nominal sweep {data['displacementCC']:.6f} cc.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    build(parser.parse_args().destination)
