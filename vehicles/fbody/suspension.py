"""Service gauges and isolated visual references for the F87 FE2 suspension.

No local pose below is a vehicle hard point. In particular, the inspection
range is a procedure limit for a settled car, not a tolerance on a drawing.
"""

from . import component
from .design import HERE, INCH, RECORD, read

EVIDENCE = read(HERE / "suspension.json")
GROUPS = ("jounce", "link")


def dimensions():
    if EVIDENCE["vehicle"] != RECORD["vehicle"]:
        raise ValueError("Check the FE2 coupe application")
    mm = {}
    for item in EVIDENCE["dimensions"]:
        f = {"mm": 1, "in": INCH}[item["unit"]]
        value = item["value"]
        mm[item["id"]] = None if value is None else value * f
    if any(mm[k] is not None for k in ("linkPose", "stopMount", "bushLoad", "headFlats", "tubeReference")):
        raise ValueError("Recheck the new installation evidence")
    return mm


def gauges():
    """Explicitly distinguish a local difference from a height above the road."""
    d = dimensions()
    return {
        "frontZ": dict(vertical_mm=d["frontZ"], upper="Inner pivot center", lower="Lower ball joint corner"),
        "rearD": dict(vertical_mm=d["rearD"], upper="Bumper bracket underside", lower="Axle tube crown"),
        "serviceDeviation_mm": d["allowed"],
        "conditions": "Full fuel equivalent, empty except spare, correct inflation, level and settled both ways.",
        "inspection": "unresolved",
        "illustration": {
            "ifTubeConcentricBracketAboveAxis_mm": d["rearD"] + d["tubeOD"] / 2,
            "assumption": "Hypothetical concentric 2-9/16 in tube. No absolute rail height or tip clearance.",
        },
    }


def layout(group):
    """Local component uses, with rotations of 180° around X where a cup faces down."""
    d = dimensions()
    rows = []

    def use(part, name, finish, *, y=0, z=0, down=False):
        rows.append(dict(part=part, name=name, finish=finish, xyz_mm=[0, y, z], down=down))

    if group == "jounce":
        use("molding", "bumper", "foam")
        for sign, label in ((-1, "front"), (1, "rear")):
            use("insert", label + "Eye", "steel", y=sign * d["stopPitch"] / 2)
        return rows
    if group != "link":
        raise ValueError("Unknown suspension group")
    # Stack in the loose comparison only. No mounting thicknesses, preload,
    # head, threads or installed dimensions can be read from these gaps.
    t, h, gap = d["cupGauge"], d["bushDepth"], d["studyGap"]
    distance = 2 * h + gap
    upper = -t - distance
    lower = upper - d["spacerGuide"]
    if -lower + distance + t >= d["linkLength"]:
        raise ValueError("Provisional loose stack exceeds reference length")
    use("shank", "boltEnvelope", "steel")
    use("sleeve", "spacer", "silver", z=upper - t)
    for label, z, down in (
        ("top", -t, True), ("upper", upper, False),
        ("lower", lower, True), ("bottom", lower - distance, False),
    ):
        use("cup", label + "Cup", "steel", z=z, down=down)
        use("insulator", label + "Cushion", "seal", z=z, down=down)
    return rows


def references(group):
    d = dimensions()
    if group == "jounce":
        return dict(
            part="10164173", count=2, positions={"rearL": None, "rearR": None},
            independentHeightLessProduct_mm=d["stopIndependent"] - d["stopHeight"],
            replacementPitchLessSketch_mm=d["umiPitch"] - d["stopPitch"],
            note="Foam outline and eye estimates. No load-deflection model or underlying bracket.",
        )
    if group == "link":
        return dict(
            part="10221779", count=4,
            positions={axle + side: None for axle in ("front", "rear") for side in ("L", "R")},
            replacementBoltLessGM_mm=d["alternateLink"] - d["linkLength"],
            nominalThread=[d["linkSize"], d["linkPitch"]],
            note="Loose visual stack. No bolt head, nut, threads, verified sleeve, host pose or clamping.",
        )
    raise ValueError("Unknown suspension group")


def metadata(group):
    return dict(
        vehicle=EVIDENCE["vehicle"], application=references(group), group=group,
        gauges=gauges(), layout=layout(group), frame=EVIDENCE["datum"],
        hostTransform=None, assessment=EVIDENCE["limitations"],
        conversion="Native B-rep and STEP in mm. Full float64 tessellation. GLB float32 m [X,Z,-Y].",
        sourceSha256=component.sources("suspension.py", "suspension.json", "suspension_cad.py"),
    )
