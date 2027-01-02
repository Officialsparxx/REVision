"""1344/3R service comparison and an uninstalled, dimensioned joint.

One pair of cup axes lies on X, one on Y. The neutral attitude uses the
joint's own coordinate system. None of the poses is a driveshaft fitment.
"""

import math

from . import component
from .design import HERE, INCH, RECORD, read

EVIDENCE = read(HERE / "driveline.json")
GROUPS = ("joint", "clip")
I = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]


def dimensions():
    if EVIDENCE["vehicle"] != RECORD["vehicle"]:
        raise ValueError("Check the LS1 manual application")
    values = {}
    for item in EVIDENCE["dimensions"]:
        factor = {"mm": 1, "in": INCH, "count": 1}[item["unit"]]
        values[item["id"]] = None if item["value"] is None else factor * item["value"]
    if (values["joints"], values["caps"]) != (2, 4) or any(
        values[k] is not None for k in ("bearing", "pitch", "installed")
    ):
        raise ValueError("Recheck shaft and service-joint evidence")
    return values


def compare():
    d = dimensions()
    lengths = []
    for name, yoke in (("A", "26042556"), ("B", "26051650")):
        span = d["shaft" + name]
        length = d["slip" + name]
        lengths.append(dict(
            span_mm=span, exampleYoke=yoke, exampleFromJoint_mm=length,
            exampleToRearJoint_mm=span + length, exampleWeldSeparation_mm=span - 2 * d["weldOffset"],
            otherReadingLessSpan_mm=d["shaftC"] - span,
        ))
    return dict(
        shaft="12564004", installedPitch_mm=None, slipYoke=None, pinionYoke=None,
        comparisons=lengths, lengthDifference_mm=lengths[0]["exampleToRearJoint_mm"] -
        lengths[1]["exampleToRearJoint_mm"],
        caution="Hypothetical yoke and weld pairings. Neither estimate establishes the installed length.",
        diameterFromOtherCircumference_mm=d["other"] / math.pi,
        earlierReportedDiameter_mm=d["tube"],
        cupODLessFraction_mm=d["cap"] - d["capIn"],
        innerLessSeries_mm=d["inner"] - d["spanIn"],
        innerLessCatalogInches_mm=d["inner"] - d["inchSpanAlt"],
        innerLessEarlier_mm=d["inner"] - d["spanOld"],
        grooveToCapEnd_mm=(d["outer"] - d["inner"]) / 2,
        retention="unresolved",
    )


def layout(group):
    def use(part, name, finish, basis):
        return dict(part=part, name=name, finish=finish, xyz_mm=[0, 0, 0], basis=basis)

    if group == "clip":
        return [use("ring", "looseClip", "instrument", I)]
    if group != "joint":
        raise ValueError("Choose a joint or loose snap ring")
    rows = [use("spider", "cross", "cast", I)]
    for pair, sign in (("X", 1), ("X", -1), ("Y", 1), ("Y", -1)):
        suffix = pair + ("Plus" if sign > 0 else "Minus")
        along = [sign, 0, 0] if pair == "X" else [0, sign, 0]
        basis = [[-along[1], along[0], 0], [0, 0, 1], along]
        rows += [use("cup", "cap" + suffix, "steel", basis), use("collar", "seal" + suffix, "brass", basis)]
    return rows


def metadata(group):
    return dict(
        vehicle=EVIDENCE["vehicle"], group=group, frame=EVIDENCE["datum"],
        layout=layout(group), hostTransform=None, shaft=compare(), assessment=EVIDENCE["limitations"],
        application=dict(service="23104840", reference="12479126", retainingRing="1456507",
                         quantity=2 if group == "joint" else 8, positions={"front": None, "rear": None}),
        conversion="Native B-rep and STEP mm. Full float64 tessellation. GLB float32 m [X,Z,-Y].",
        sourceSha256=component.sources("driveline.py", "driveline.json", "driveline_cad.py"),
    )
