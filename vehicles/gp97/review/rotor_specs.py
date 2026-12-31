"""Visual brake study. Separate 1997 service nominals from replacement analogues.

Use the same rotor master on both sides. Its Z=0 is the outboard wheel
mounting face. Vehicle placements and caliper shapes are separate estimates.
"""

import json
from hashlib import sha256
from pathlib import Path

from ..datums import DOCUMENTED

# R1 Concepts Geospec, 1997 GTP. These dimensions describe replacement parts.
# A different rear service disc (AYD 10-50653) lists 115 instead of 118 mm.
REPLACEMENTS = {
    "front": dict(
        kit="WDWH1-52004",
        height=52.0,
        bore=70.7,
        circle=118.0,
        hole=16.2,
        count=5,
        thickness=32.3,
        insideReference="BR55036",
    ),
    "rear": dict(
        kit="WDWH1-52003",
        height=50.5,
        bore=70.6,
        circle=118.0,
        hole=16.3,
        count=5,
        thickness=11.04,
        insideReference="BR55039",
    ),
}
# Two independent used-wheel listings for Hollander 6529. No measured original.
OFFSET = 52.0


def recipe(axle):
    ref = REPLACEMENTS[axle]
    catalog = json.loads(
        (Path(__file__).resolve().parents[3] / "packs/brakes.json").read_text(encoding="utf8")
    )
    ring = catalog[ref["insideReference"]]
    nominal = dict(diameter=DOCUMENTED["rotor"][0], thickness=DOCUMENTED[axle + "_rotor_thickness"][0])
    if ring["outside"] != nominal["diameter"] or ring["axle"] != axle:
        raise ValueError("Recheck the rotor section reference")
    # The app's reference section uses 36 illustrative radial vanes, 32% plates
    # and an estimated web. These remain unresolved on the original casting.
    estimates = dict(
        neck=ring["inside"] / 2,
        wall=6.0,
        web=7.0,
        vanes=36 if axle == "front" else 0,
        plateRatio=0.32,
        vaneWidth=4.5,
        edgeBreak=0.65,
    )
    return dict(
        axle=axle,
        units="mm",
        status="Visual study only. Casting and fit unverified.",
        service=nominal,
        replacement=ref,
        estimates=estimates,
    )


def design_id(axle):
    digest = sha256(json.dumps(recipe(axle), sort_keys=True).encode())
    for name in ("rotor_specs.py", "rotors.py"):
        digest.update(Path(__file__).with_name(name).read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()
