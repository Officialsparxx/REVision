"""Audit the earlier working bands and candidate disc dimensions in separate frames.

No stock calibration or mounting path exists. A positive residual here is
an arithmetic difference between nominal circles, never a usable tolerance.
"""

import argparse
import json
from hashlib import sha256
from math import pi

from . import rear_disc, rotor
from .design import D, HERE, INCH, RECORD, ROOT, read

AXLES = {"front": rotor, "rear": rear_disc}
# Axle areas on the 2002 Chevrolet sheet. The evidence schema has no area unit.
PUBLISHED_CM2 = {"front": 1539.0, "rear": 1094.0}
PUBLISHED_IN2 = {"front": 238.6, "rear": 169.0}


def dimensions(axle):
    if axle not in AXLES:
        raise ValueError("Unknown axle")
    record = read(HERE / "braking.json")
    if record["vehicle"] != RECORD["vehicle"] or record["part"]["number"] != "J65":
        raise ValueError("Check J65 application")
    data = {}
    for item in record["dimensions"]:
        if not item["id"].startswith(axle):
            continue
        key = item["id"][len(axle):]
        factor = {"cm": 10, "in": INCH, "mm": 1, "count": 1, "deg": 1}[item["unit"]]
        value = item["value"]
        data[key] = None if value is None else value * factor
    if any(data[k] is not None for k in ("FreeGap", "Clock", "MountPitch")):
        raise ValueError("Review any new mounting data separately")
    if not 0 < data["Inner"] < data["Working"] or data["Count"] != (2 if axle == "front" else 1):
        raise ValueError("Unexpected service-brake specification")
    return data


def difference(axle):
    ref = AXLES[axle].recipe()
    if ref["hostTransform"] is not None or D["contact"] is not None:
        raise ValueError("Review the newly placed wheel or disc")
    r, ring = ref["replacement"], ref["service"]
    if r["count"] != D["lugs"]:
        raise ValueError("No one-to-one hole comparison")
    d = dimensions(axle)
    scale = pi / 100  # two discs × two surfaces × π/4, then square mm to square cm
    band = scale * (d["Working"] ** 2 - d["Inner"] ** 2)
    separation = abs(D["circle"] * INCH - r["circle"]) / 2
    p = D["offsetGuide"]
    return {
        "axle": axle,
        "status": "Unresolved. Independent nominal dimensions with an illustrative common axis.",
        "hostTransform": None,
        "workingBand": {
            "reference": "1999 LS1",
            "outerDiameter_mm": d["Working"],
            "innerDiameter_mm": d["Inner"],
            "radialWidth_mm": (d["Working"] - d["Inner"]) / 2,
            "sweptPerAxle_cm2": band,
            "areaTable2002_cm2": PUBLISHED_CM2[axle],
            "areaTable2002_in2": PUBLISHED_IN2[axle],
            "imperialLessMetric_cm2": PUBLISHED_IN2[axle] * (INCH / 10) ** 2 - PUBLISHED_CM2[axle],
            "printedDiameterLessWorking_mm": d["Listing"] - d["Working"],
            "liningThicknessWithBacking_mm": d["Depth"] + d["Backing"],
            "hawkLess1999Thickness_mm": d["Pack"] - d["Depth"] - d["Backing"],
        },
        "candidate": {
            "reference": r["kit"],
            "outerRadiusLessWorking_mm": (ring["diameter"] - d["Working"]) / 2,
            "workingLessNeckRadius_mm": d["Inner"] / 2 - ref["estimates"]["neck"],
            "thicknessLess1999_mm": ring["thickness"] - d["Disc"],
            "holeCircleStatus": r["circleStatus"],
            "circleCenterOffset_mm": separation,
            "nominalRemainingRadius_mm": (r["hole"] - D["nutThread"]) / 2 - separation,
            "assumption": (
                "Concentric, aligned holes. Nominal 12 mm envelope from the thread size. "
                "No shank size, runout, tolerances, pilot engagement or clocking measured."
            ),
        },
        "axialGuide": {
            "assumption": "Outboard positive. Plane from wheel offset only. No contact measurement.",
            "wheelFace_mm": p,
            "inboardRingFace_mm": p - r["height"],
            "outboardRingFace_mm": p - r["height"] + ring["thickness"],
        },
    }


def metadata(axle):
    record = read(HERE / "braking.json")
    files = [HERE / s for s in (
        "braking.py", "braking.json", "brake_shape.py", "caliper.py", "profiles.py",
        "design.py", "camaro.json", "rotor.py", "rotor.json", "rear_disc.py", "rear-disc.json", "export.py",
    )]
    files += [ROOT / s for s in (
        "packs/brakes.json", "packs/gm-3800.json", "vehicles/common/kit.py", "vehicles/common/mesh.py",
    )]
    return dict(
        vehicle=record["vehicle"], part=record["part"], frame=record["datum"],
        assessment=record["limitations"], scope=record["scope"],
        comparison=difference(axle), hostTransform=None,
        sources={f.relative_to(ROOT).as_posix(): sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                 for f in files},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("axle", choices=AXLES)
    args = parser.parse_args()
    print(json.dumps(difference(args.axle), indent=2, allow_nan=False))
