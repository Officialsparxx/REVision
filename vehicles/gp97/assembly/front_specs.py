"""Service references for the 1997 US front-wheel-drive Grand Prix.

All dimensions in mm. The local flange datum is the rotor-contact plane,
positive axial direction outboard. The hub is a catalog study, not a
measured section. See docs/grand-prix-assembly.md for alternatives.
"""

import json
from hashlib import sha256
from math import cos, pi, sin
from pathlib import Path

from ..review.rotor_specs import OFFSET
from ..review.rotor_specs import recipe as disc_spec

ROOT = Path(__file__).resolve().parents[3]


def recipe(variant="timken"):
    """Keep the Timken and older GM service references separately identified."""
    # One cross-application source for the Timken data. Borrow no Buick placements.
    ref = json.loads((ROOT / "packs/riviera-front-hub.json").read_bytes())
    match = next(r for r in ref["alternatives"] if r["source"] == "Timken")
    hub = {k: ref[k] for k in ("studCount", "pitchCircle", "wheelPilot", "brakePilot", "flange")}
    hub.update(match, number="513121", fasteners=3, knuckleCircle=116.0, splines=33)
    if "513121" not in ref["description"] or list(hub.values())[:5] != [5, 115, 70.1, 70.6, 145.5]:
        raise ValueError("Review the 513121 reference")
    if (match["hubPilot"], match["offset"]) != (91.25, 42.06):
        raise ValueError("Changed bearing application")

    if variant == "gm":
        # Conditional 12429204 comparison only. GM calls this a rear
        # part on its product page but the 1997 diagrams list it on the
        # front. Its tapped-hole field cannot define a clearance diameter.
        hub.update(
            wheelPilot=70.15,
            brakePilot=70.65,
            offset=42.20,
            number="12429204",
            source="GM service comparison",
        )
    elif variant != "timken":
        raise ValueError("Unknown front hub option")

    # GM 9595178 is 40 mm. The 610-254 aftermarket part has a different length.
    # Use the existing smooth-stud generator with a distinct GM-based record.
    items = json.loads((ROOT / "hardware/catalog.json").read_bytes())["special"]
    analogue = next(r for r in items if r["id"] == "wheel-stud-610-254")
    return dict(
        units="mm",
        status="Constrained visual study. Hub fit, seat and knuckle unverified.",
        catalog=hub,
        service=dict(
            originalKit="12429204",
            laterKit="19433930",
            stud=dict(gm="9595178", diameter=12.0, pitch=1.5, length=40.0),
            shaftNut=dict(gm="10257766", diameter=27.0, pitch=2.0, height=18.0, flange=48.0),
            bolts=dict(gm="11570580", diameter=12.0, pitch=1.75, length=51.0, thread=20.0),
        ),
        replacement=dict(
            stud="610-254",
            headDiameter=analogue["headDiameter"],
            knurl=analogue["knurl"],
            nut="615-144",
            acrossFlats=34.0,
        ),
        # No axial catalog projection, press fit, ABS lead, raceway, or spline
        # profile known. The wheel pilot has a shorter, smaller outside step.
        estimates=dict(
            web=11.0,
            centerBore=32.0,
            shaftSeat=-3.0,
            recess=52.0,
            neckRadius=32.0,
            neckEnd=-24.0,
            brakeLand=6.0,
            # Timken profile scaled against the flange and its offset.
            pilotEnd=20.0,
            pilotTail=27.5,
            carrierGauge=13.5,
            outerRace=47.5,
            sealPlane=-17.0,
            earRadius=10.75,
            cheekRadius=48.50,
            crownLift=9.0,
            clockDegrees=[0, 120, 240],
            knurlRelief=0.05,
            studHead=analogue["estimates"]["headThickness"],
            shoulder=round(analogue["underHead"] - analogue["listedThreadLengthIn"] * 25.4, 4),
            endBevel=analogue["estimates"]["endBevel"],
            nutFlangeHeight=4.0,
        ),
    )


def axes(count, circle, degrees=None):
    angles = (
        [2 * pi * i / count for i in range(count)] if degrees is None else [a * pi / 180 for a in degrees]
    )
    if len(angles) != count:
        raise ValueError("Unexpected bolt count")
    return [(circle / 2 * sin(a), circle / 2 * cos(a)) for a in angles]


def studs(ref):
    return axes(ref["catalog"]["studCount"], ref["catalog"]["pitchCircle"])


def mounts(ref):
    return axes(
        ref["catalog"]["fasteners"], ref["catalog"]["knuckleCircle"], ref["estimates"]["clockDegrees"]
    )


def stud_recipe(ref):
    """Override length for the GM reference without modifying the parts library."""
    a, b = ref["replacement"], ref["estimates"]
    return dict(
        **ref["service"]["stud"],
        head=b["studHead"],
        headDiameter=a["headDiameter"],
        shoulder=b["shoulder"],
        knurl=a["knurl"],
        estimates=dict(endBevel=b["endBevel"]),
    )


def hub_bolt_spec(ref):
    """11570580 reference. Bearing face at zero and shank along local -Z.

    Use the smooth major-diameter convention of the hardware library. The
    13 mm drive is suggested by a 1998 service view. Head, flange, bevels,
    shoulder transition and seat projection require a 1997 sample.
    """
    data = ref["service"]["bolts"]
    r, end = data["diameter"] / 2, -data["length"]
    # Infer a seat long enough for the 31 mm plain length and a transition.
    seat = data["length"] - data["thread"] + 1
    return dict(
        catalog=data,
        seat=seat,
        flat=13.0,
        headBase=2.6,
        headHeight=10.0,
        # (axial, radial) in mm. Separate stations at the casting and
        # housing faces provide a one-to-one comparison with their edges.
        profile=[
            (end, r - 1.2),
            (end + 1.2, r),
            (ref["estimates"]["carrierGauge"] - seat, r),
            (-seat, r),
            (-0.6, r),
            (0, r + 0.4),
            (0, 11.65),
            (0.35, 12),
            (1.85, 12),
            (2.6, 11.35),
        ],
    )


def placement(ref):
    disc = disc_spec("front")
    hat = disc["estimates"]["web"]
    face = OFFSET - hat
    a, b = ref["catalog"], ref["estimates"]
    return dict(
        wheelMount=OFFSET,
        discWeb=hat,
        rotorSeat=face,
        knucklePlane=face - a["offset"],
        studBack=face - b["web"],
        studTip=face - b["web"] + ref["service"]["stud"]["length"],
        brakeLandEnd=face + b["brakeLand"],
        pilotEnd=face + b["pilotEnd"],
        shaftSeat=face + b["shaftSeat"],
        boltSeat=face - a["offset"] - hub_bolt_spec(ref)["seat"],
        coverBase=59 + b["crownLift"],
    )


def design_id(variant="timken"):
    h = sha256(json.dumps(recipe(variant), sort_keys=True).encode())
    for name in ("front_specs.py", "front_cad.py", "../review/rotors.py", "../../../hardware/solid.py"):
        path = Path(__file__).parent / name
        h.update(name.encode() + path.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()
