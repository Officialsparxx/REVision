"""Drawing helpers. Y aft from the front axle, Z above road until assembly.

Inches in the 1997 US sales brochure, page 5, GS column. Keep this source
separate from the shorter owner's manual table. No implied tolerances.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INCH = 25.4
RECORD = json.loads(Path(__file__).with_name("evidence.json").read_text(encoding="utf-8"))
DIMENSIONS = {d["id"]: d for d in RECORD["dimensions"]}


def value(key, unit, status="documented"):
    row = DIMENSIONS[key]
    if row["unit"] != unit or row["status"] != status or row["value"] is None:
        raise ValueError("Review evidence for " + key)
    return row["value"]


LENGTH, WIDTH, HEIGHT, WB, TF, TR = (
    value(k, "in") * INCH for k in ("length", "width", "height", "wheelbase", "frontTrack", "rearTrack")
)
RIM = value("rimDiameter", "in") * INCH
SECTION = value("tireWidth", "mm")
RADIUS = RIM / 2 + SECTION * 0.60
HUB = value("hubHeight", "mm", "estimated")
CAP = value("capFace", "mm", "estimated")
OPENINGS = value("openings", "count")


def application():
    fleet = json.loads((ROOT / "packs/gm-3800.json").read_text(encoding="utf-8"))
    (car,) = [
        c
        for c in fleet["cars"]
        if (c["make"], c["model"], c["year"], c["origin"]) == ("Buick", "Regal", 1997, "US")
    ]
    (gs,) = [v for v in car["variants"] if v["trim"] == "GS"]
    if (gs["engine"], gs["transmission"], gs["exterior"]["bodies"], gs["exterior"]["wheel"]["code"]) != (
        "L67",
        "4T65-E HD",
        {"Sedan": "reg97"},
        "225/60R16",
    ):
        raise ValueError("Recheck GS application, body and tire option")
    (measurement,) = [m for m in car["measurements"] if m["body"] == "Sedan" and "GS" in m["trims"]]
    return measurement["cm"]


CVS = application()
# Same equal-weight reconciliation as app/measurements.mjs.
RESIDUAL = LENGTH - WB - 10 * (CVS["F"] + CVS["G"])
if abs(RESIDUAL) > 30 or abs(CVS["OL"] - CVS["WB"] - CVS["F"] - CVS["G"]) > 3:
    raise ValueError("Inconsistent axle reference")
NOSE = -(10 * CVS["F"] + RESIDUAL / 2)
TAIL = NOSE + LENGTH
