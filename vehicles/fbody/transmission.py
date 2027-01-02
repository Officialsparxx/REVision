"""Original long-input F-car gearbox datums. The DXA shifter is a separate layer.

The LS1 study owns its clutch housing. Read that source in its own script
environment to avoid maintaining a second pattern in the vehicle directory.
"""

import math
import sys
from pathlib import Path

from .design import HERE, INCH, LS1, RECORD, read

EVIDENCE = read(HERE / "transmission.json")
ASSEMBLY = "12561561"
REFERENCE = LS1 / "casting/housing.json"


def bell():
    """Return provisional local attachment points. No assembly or engine pose."""
    original = sys.path[:]
    try:
        sys.path.insert(0, str(LS1))
        import study
        from casting import datums
    finally:
        sys.path[:] = original
    for module, name in ((study, "study.py"), (datums, "casting/datums.py")):
        if Path(module.__file__).resolve() != LS1 / name:
            raise RuntimeError(f"Unexpected LS1 reference module {name}")
    record = read(REFERENCE)
    if record["vehicle"] != EVIDENCE["vehicle"] or record["part"]["number"] != "12453263":
        raise ValueError("Recheck the manual LS1 clutch housing revision")
    (row,) = (d for d in record["dimensions"] if d["id"] == "depth")
    if row["unit"] != "in" or not math.isclose(row["value"] * INCH, datums.BELL_DEPTH):
        raise ValueError("Housing reference no longer agrees with the casting recipe")
    return dict(
        depth_mm=datums.BELL_DEPTH, blockRearInMaster_mm=datums.REAR,
        lugs_xz_mm=[list(p) for p in datums.GEAR_BOLTS],
        pins_xz_mm=[list(p) for p in datums.GEAR_PINS],
        housing=record["part"]["number"], status=row["status"], clock_deg=None,
    )


def dimensions():
    """Convert native inches once, preserving unknowns. Counts remain dimensionless."""
    if EVIDENCE["vehicle"] != RECORD["vehicle"] or ASSEMBLY not in EVIDENCE["part"]["number"]:
        raise ValueError("Review the LS1 MM6 BBS DXA option")
    d = {}
    for row in EVIDENCE["dimensions"]:
        key, value = row["id"], row["value"]
        if key in d or (row["status"] == "unknown") != (value is None):
            raise ValueError(f"Review dimension {key}")
        scale = {"mm": 1, "in": INCH, "count": 1, "deg": 1}[row["unit"]]
        d[key] = None if value is None else scale * value
    if [d[k] for k in ("gear", "input", "output", "baseCount")] != [31, 26, 27, 4]:
        raise ValueError("Recheck the F-body shaft or Hurst tower")
    if any(d[k] is not None for k in ("installed", "clock", "engagement", "register", "lug", "splineProfile", "overlap")):
        raise ValueError("Review new installation or interface evidence")
    return d


def earlier_facing():
    """Compare to the existing loose 1999 annulus without changing its scope."""
    row = read(LS1 / "clutch-facing.json")
    if row["vehicle"]["year"] != 1999 or row["vehicle"]["engine"] != "LS1":
        raise ValueError("Review the historical LS1 application")
    size = {r["id"]: r["value"] for r in row["dimensions"] if r["unit"] == "mm"}
    area = math.pi * (size["outside"]**2 - size["inside"]**2) / 400
    return dict(source="engines/ls1/clutch-facing.json", scope=row["scope"], nominal_mm=size,
                area_cm2=area, published_cm2=361.3, actual2002Facing_mm=None, hostTransform=None)


def comparisons():
    d, ref = dimensions(), bell()
    if len(ref["lugs_xz_mm"]) != d["bellCount"] or len(ref["pins_xz_mm"]) != d["pins"]:
        raise ValueError("Check the shared housing attachment pattern")
    depth = ref["depth_mm"]
    stations = [depth] + [d[k] for k in (
        "shoulder", "rib1", "rib2", "rib3", "split", "mount", "shifter", "casting",
    )]
    if any(q <= p for p, q in zip(stations, stations[1:])):
        raise ValueError("Non-increasing transmission stations")
    beyond = d["projection"] - depth
    # This bound is solely the half-increment of the inch table, never a tolerance.
    differences = {k: d[k + "In"] - d[k] for k in ("shifter", "mount", "casting")}
    pilot = {k: d["pilot" + k + "In"] - d["pilot" + k] for k in ("ID", "OD", "Width")}
    return dict(
        bell=ref, newB_mm=d["projection"], oldB_mm=d["bOld"],
        oldBLessBell_mm=d["bOld"] - depth,
        stationDifferencesInchLessMetric_mm=differences, facing1999=earlier_facing(),
        withinPrintedRounding=all(abs(x) <= 0.05 * INCH for x in differences.values()),
        tip_mm=[0, -beyond, 0], mainDriveRearEstimate_mm=d["length"] - beyond,
        positionAGuide=d["low"] <= beyond <= d["high"],
        alternativeTipUsingOldB_mm=d["bOld"] - d["projection"],
        pilotCatalogLessGM_mm=pilot, pilotRejectedWidthDifference_mm=d["badWidth"] - d["pilotWidth"],
        shifterY_mm=d["shifter"], mountYZ_mm=[d["mount"], -d["drop"]], endY_mm=d["casting"],
        sealReferenceLessYoke_mm=d["sealID"] - d["barrel"],
        shaftSumLessTipToCasting_mm=d["length"] + d["mainLength"] - beyond - d["casting"],
        shaftOverlap_mm=None, crankEngagement_mm=None, driveShaftPose=None, hostTransform=None,
        caution="Table agreement and selection range only. No confirmed engagement, clocking or mount fit.",
    )
