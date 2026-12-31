"""Centerline sections through the windshield and backlight surrounds.

The named points show sensitivity to the choice of endpoint. Only the upper
edge of the rear lower band implements a CVS dimension on the present model.
Do not infer a corrected hard point from the nearest alternative.
"""

import json
from pathlib import Path

import numpy as np

from ..datums import CVS
from .source_check import require

# Y ranges for the two small charts, in mm aft of the front hub. Include
# whole intersected segments, even those that extend past a chart boundary.
FRONT = {"hood", "cowl", "windshield"}
REAR = {"backlight", "quarterRoof", "decklid"}
BUMPER = {"fasciaFront": "A", "fasciaRear": "B"}
WINDOW = {"A": (144, 339), "B": (3032, 3225)}
# Dimension, component, material, coordinate, sign (max/min), label.
FEATURES = {
    "A": [
        ("hood", "paint", 1, 1, "Hood crown"),
        ("cowl", "trim", 0, -1, "Cowl front"),
        ("cowl", "trim", 1, 1, "Cowl crest"),
        ("windshield", "seal", 0, -1, "Seal edge"),
        ("windshield", "gloss", 0, -1, "Band bottom"),
        ("windshield", "solar", 0, -1, "Band top"),
    ],
    "B": [
        ("backlight", "solar", 0, 1, "Band top"),
        ("backlight", "gloss", 0, 1, "Band bottom"),
        ("backlight", "seal", 0, 1, "Seal edge"),
        ("quarterRoof", "paint", 0, 1, "Body return"),
        ("decklid", "paint", 0, -1, "Lid return"),
        ("decklid", "paint", 1, 1, "Lid crest"),
    ],
}


def years():
    """Check that each year really uses the same 1997 compilation, once per row."""
    catalog = Path(__file__).resolve().parents[3] / "packs" / "gm-3800.json"
    fleet = json.loads(catalog.read_bytes())
    result = []
    for car in fleet["cars"]:
        if (car.get("origin"), car["make"], car["model"]) != ("US", "Pontiac", "Grand Prix"):
            continue
        if not 1997 <= car["year"] <= 2003:
            continue
        for entry in car["measurements"]:
            if entry["body"] != "Sedan" or "GTP" not in entry["trims"]:
                continue
            label = "SE/GT/GTD" if car["year"] == 1997 else "GT/GTP"
            require(
                entry["series"] == "GRAND PRIX 4DR SEDAN " + label
                and entry["compiled"] == 1997
                and all(entry["cm"][key] * 10 == mm for key, mm in CVS.items()),
                "Check the revised source years and the glass landmarks",
            )
            result.append(dict(year=car["year"], row=entry["row"], compiled=entry["compiled"], label=label))
    result.sort(key=lambda r: r["year"])
    require([r["year"] for r in result] == list(range(1997, 2004)), "sedan year coverage")
    return result


def observe(cuts, index, part, material, p, t, intersect):
    if part not in FRONT | REAR | BUMPER.keys():
        return
    if part in BUMPER and material != "paint":
        return
    code = BUMPER.get(part, "A" if part in FRONT else "B")
    # Reuse the transverse cutter with the first two axes exchanged.
    seg, faces = intersect(p[:, [1, 0, 2]], t, 0.0)
    if part not in BUMPER:
        low, high = WINDOW[code]
        keep = (seg[:, :, 0].min(1) <= high) & (seg[:, :, 0].max(1) >= low)
        seg, faces = seg[keep], faces[keep]
    if not len(faces):
        return
    cuts[code].append((part, material, seg, index, faces))


def extreme(batches, name, material, axis, sign, label):
    candidates = []
    for key, mat, segments, row, faces in batches:
        if key != name or mat != material:
            continue
        k, end = divmod(int(np.argmax(segments[:, :, axis] * sign)), 2)
        y, z = segments[k, end]
        candidates.append(
            dict(label=label, part=key, material=mat, row=row, face=int(faces[k]), xyz=[0, y, z])
        )
    return max(candidates, key=lambda q: sign * q["xyz"][axis + 1])


def finish(cuts, survey, lines):
    data = dict(compilations=years(), units="mm")
    for code, bumper in (("A", "fasciaFront"), ("B", "fasciaRear")):
        forward = code == "A"
        sign = 1 if forward else -1
        ref = survey["reference"][code]
        batches = cuts[code]
        datum = extreme(batches, bumper, "paint", 0, -sign, "Bumper center")
        y0 = datum["xyz"][1]
        require(abs(y0 - survey["nose" if forward else "tail"]) < 1e-8, "centerline bumper")
        marks = [extreme(batches, *row) for row in FEATURES[code]]
        for mark in marks:
            mark["fromBumper"] = sign * (mark["xyz"][1] - y0)
            mark["minusReference"] = mark["fromBumper"] - ref
        pane = survey["windshield" if forward else "backlight"]
        window = marks[3:] if forward else marks[2::-1]
        for point, key in zip(window, ["outerSeal", "lowerBand", "upperBand"], strict=True):
            require(abs(point["fromBumper"] - pane[key]) < 1e-8, "glass datum")
        if forward:
            require(abs(marks[0]["xyz"][1] - survey["projections"][1]["crownEnd"]) < 1e-8, "hood crown")
        else:
            require(abs(marks[0]["fromBumper"] - survey["model"]["B"]) < 1e-8, "rear band")
        data[code] = dict(
            bumper=datum,
            marks=marks,
            reference=ref,
            referenceY=y0 + sign * ref,
            model=survey["model"][code],
            trace=lines([(s, r, f) for part, _, s, r, f in batches if part != bumper]),
        )
    return data
