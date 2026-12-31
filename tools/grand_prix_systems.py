"""Local, opt-in extension for the same single US GTP sedan.

Keep this dependency free. The build validates the application, original
exterior index, layer membership, positions, and buffer lengths even on a
machine that does not have NumPy or the original CAD sources.
"""

import math
import re

if __package__:
    from .native_geometry import native_summary, row_bytes
else:
    from native_geometry import native_summary, row_bytes

PACK_ID = "gp97-gtp-sedan-assembly-v1"
STATUS = "Visual assembly study"
PARENT = "2e22300aba8de63116d239ebbaa94da9c0258df85e7359b07462c8951c676aad"
SERIES = "d9a9d48ec83fa945aa90fa92e96f6f08171865cf6e193f8c83444867f84bc16b"
SERIES_TABLE = "7f519e79ac73f2aaeffe2d3a9428e370bd7799f7fc1939350a73b305118bd353"
# SC VIN 1, 16-inch wheels. Toe is the axle total, positive inward.
# The 1997 service tables give a preferred static setting, not as-built data.
ALIGNMENT = dict(
    reference="1997-SC-16",
    camberDeg=[-0.94, -1.0],
    totalToeDeg=[0.1, 0.1],
    frontCasterDeg=3.02,
    thrustDeg=0,
    steeringDeg=0,
)
# Installed bounding boxes measured independently from the pinned v1
# originals with pose.apply. Numerical regression values, not measurements
# of a car. Toe and camber change all three spans. Cap depth remains 29
# along the local mounting axis. Reflect X only for the opposite side.
_INSTALLED = {
    "front": (
        (667.1583873889, -338.258331877, -330.8, 900.8416126111, 338.258331877, 339.2536451261),
        (841.8277704397, -68.6503430663, -59.4323004027, 872.9278796805, 68.534105028, 72.6073824006),
    ),
    "rear": (
        (658.8831746864, 2468.7416691595, -330.8, 893.1168253136, 3145.2583308405, 339.3178017332),
        (833.7524615547, 2738.3496743194, -59.3689823894, 864.98413597, 2875.5341221832, 72.6839646551),
    ),
}


def corner_bounds(axle, side):
    """Apply the Hub-03 QD1 face correction to the original aligned cover only."""
    i = {"front": 0, "rear": 1}[axle]
    toe = math.radians(ALIGNMENT["totalToeDeg"][i] / 2)
    camber = math.radians(ALIGNMENT["camberDeg"][i])
    lift = 9.0  # mm along the outboard wheel axis, independent check on front_specs
    lateral = lift * math.cos(camber)
    delta = (lateral * math.cos(toe), -lateral * math.sin(toe), -lift * math.sin(camber))
    tire, cover = _INSTALLED[axle]
    for box in (tire, tuple(v + dv for v, dv in zip(cover, delta * 2, strict=True))):
        if side == "L":
            yield box
        else:
            yield -box[3], box[1], box[2], -box[0], box[4], box[5]


EXTERIOR_ROWS = 250
LAYERS = {
    "hubs": "Front hubs · catalog study",
    "cockpit": "Cockpit and controls",
    "seats": "Seats and belts",
    "doorCards": "Door trim",
    "lining": "Headliner, carpet and shelf",
    "boot": "Luggage compartment",
    "cover": "Engine cover",
    "longBlock": "L67 block and heads",
    "internals": "Engine internals · schematic",
    "induction": "Blower, intake and fuel",
    "accessories": "Belt drives and cooling pump",
    "ignition": "Ignition and leads",
    "electrical": "Engine sensors",
    "wireGuide": "Other harness · proxy",
    "manifolds": "Manifolds and EGR",
    "mn7": "4T65-E HD · partial",
    "air": "Air cleaner and duct",
    "bayPower": "Battery and electrical center",
    "service": "Reservoirs, brakes and cruise",
    "cooling": "Radiator, fans and condenser",
    "plumbing": "Hoses and lines · schematic",
    "structure": "Floor and inner structure",
    "frames": "Frames and mounts · estimated",
    "shafts": "Half-shafts · study",
    "frontSusp": "Front suspension · schematic",
    "rearSusp": "Rear suspension · schematic",
    "fuel": "Fuel tank and lines",
    "pipes": "Exhaust and shields",
}

# Match the specific transmission, the 3.8 in drive and the shared L67
# controls. No substitute blower drive, JSFM converter, or Riviera plumbing.
POWER = {
    "longBlock": (
        "block gaskets heads filter timingCover oil filler rockerFrontL67 rockerRearL67 seatsL67 indicator"
    ),
    "accessories": (
        "pump alternator ac ps baseArms blowerArms accessoryBelt accessoryPulleys scIdlers pulley38 "
        "belt38 starter waterOutlet heaterBoss heaterBypass"
    ),
    "internals": ("timing valves crank journalL67 pistonsL67 m90Rotors"),
    "mn7": (
        "mainCase bell bellFasteners shield24233038 shield24227516 extensionBolts caseRing "
        "extensionL67 shaftSealL67 speedFixL67 leftStub sideCover transPan flexplate "
        "extensionSeatL67 thrustL67 reluctorL67 carrierL67 chainL67 speedSensor rangeSwitch lever"
    ),
    "manifolds": ("exhaustFront exhaustRear crossover shield aftOutlet egrL67 egrFeedL67"),
    "electrical": ("oxygen meterL67 mapL67 ectL67 cmp ckp lowSwitches knock1 knock2"),
    "induction": (
        "lowerL67 m90 snout bypass pcvL67 throttleL67 injectorL671 injectorL672 injectorL673 "
        "injectorL674 injectorL675 injectorL676 fuelRailL67 fprL67 solenoid boostSource "
        "referenceL67 boostSignal boostFeed inletSignal mapReference purgeL67 vapThrottleL67 "
        "vapSwitchL67"
    ),
    "cover": ("coverL67"),
    "ignition": (
        "icm coil1 coil2 coil3 boots sparkPlugs guideFront wire1 wireL672 wire3 wireL674 wire5 "
        "wireL676 guideL67"
    ),
    "wireGuide": (
        "frontLoomL67 plugL671 plugL673 plugL675 rearLoomL67 plugL672 plugL674 plugL676 tbLoomL67 "
        "mafWireL67 iacWireL67 tpsWireL67 leadEctL67 bcsWire sideBundleL67 senseMapL67 pvLeadL67 "
        "vsLeadL67 egrHarnessL67 icmCable cmpSignal ckpSignal coilBranchL67 oilLevelLead "
        "startSignal clutchFeed regulatorL67 oxygenBranch"
    ),
}
STUDY = {
    "cockpit": "dash knee hud gauges steering centerStack delco hvac console shifter pedals",
    "lining": "headliner garnish.* shelf carpet",
    "boot": "compact trunkTrim",
    "seats": "bucketL bucketR rearSeat beltsFront beltsRear",
    "doorCards": "cardFront.* cardRear.*",
    "hubs": "hub.carrier.* hub.flange.* hub.stud.* hub.nut.* hub.bolt.*",
    "cooling": "radiator condenser fan.*",
    "air": "cleaner filterInsert inlet",
    "service": "washer recovery brakeUnit cruise",
    "bayPower": "battery relayCenter",
    "plumbing": "coolant hydraulic feed aircon brakeHoses",
    "structure": "pan rail.* liners.* tower.front.* tower.rear.* support",
    "frames": "subframe rearFrame brackets",
    "frontSusp": "rack bar.front strut.front.* knuckle.front.* control.*",
    "rearSusp": "bar.rear strut.rear.* knuckle.rear.* bearing.* links.* hub.rearStud.*",
    "shafts": "axle.*",
    "fuel": "tank bands fillerNeck lines",
    "pipes": "downpipe rearPipe pipeShield silencer.*",
}
POWER_LAYERS = {key: layer for layer, names in POWER.items() for key in names.split()}
PARTS = {
    name.replace("*", side): layer
    for layer, names in STUDY.items()
    for name in names.split()
    for side in ("LR" if "*" in name else [""])
}
PARTS.update({"power." + name: layer for name, layer in POWER_LAYERS.items()})
HUB_FINISH = dict(
    carrier="gpBearing", flange="gpMachined", stud="gpZinc", nut="gpZinc", bolt="gpZinc", rearStud="gpZinc"
)
AUTHORED_ROWS = EXTERIOR_ROWS + len(HUB_FINISH) * 2


def vector(value, size, limit):
    return (
        isinstance(value, list)
        and len(value) == size
        and all(type(n) in (int, float) and math.isfinite(n) and abs(n) <= limit for n in value)
    )


def valid_label(value, length):
    return isinstance(value, str) and 0 < len(value) <= length and value.isprintable() and "<" not in value


def layer_catalog(index):
    if set(index) != {"schema", "parent", "authoredRows", "series", "layers", "parts", "alignment"} or (
        index["schema"] != 1
        or index["parent"] != PARENT
        or index["layers"] != LAYERS
        or index["alignment"] != ALIGNMENT
        or index["authoredRows"] != AUTHORED_ROWS
        or set(index["parts"]) != set(PARTS)
    ):
        raise ValueError("Incomplete Grand Prix system catalog")
    series = index["series"]
    if (
        set(series) != {"sha256", "tableSha256", "translationMM"}
        or series["sha256"] != SERIES
        or series["tableSha256"] != SERIES_TABLE
        or not vector(series["translationMM"], 3, 2000)
    ):
        raise ValueError("Review the Series II master and rigid placement")
    x, y, z = series["translationMM"]
    if not (-180 <= x <= 180 and 1200 <= y <= 1700 and -495 <= z <= -205):
        raise ValueError("Unexpected powertrain registration")
    for key, target in PARTS.items():
        part = index["parts"][key]
        if (
            set(part) != {"name", "layer", "offset", "note", "sources"}
            or part["layer"] != target
            or not vector(part["offset"], 3, 2500)
            or not valid_label(part["name"], 125)
            or not valid_label(part["note"], 1200)
            or not isinstance(part["sources"], list)
            or not 1 <= len(part["sources"]) <= 10
            or any(not re.fullmatch("[a-zA-Z][a-zA-Z0-9]{0,31}", s) for s in part["sources"])
        ):
            raise ValueError(f"Invalid Grand Prix part metadata for {key}")


def exterior(table, required, original_id, original_status):
    """Validate the complete assembly, then project only its exterior for the original checks."""
    layer_catalog(table["assembly"])
    rows = table["entries"]
    boxes = table["partBounds"]
    if (
        table["schema"] != 2
        or table["packId"] != PACK_ID
        or table["status"] != STATUS
        or not AUTHORED_ROWS < len(rows) <= 5000
        or table["nativeSurfaces"] != native_summary(rows)
        or table["bytes"] != sum(row_bytes(row) for row in rows)
        or table["normalBytes"] != sum(row["n"] * 24 for row in rows[:AUTHORED_ROWS])
        or set(boxes) != required | set(PARTS)
        or set(table["palette"]) != {r["mat"] for r in rows}
    ):
        raise ValueError("Wrong Grand Prix assembly layout")
    for key in PARTS:
        box = boxes[key]
        if not vector(box, 6, 5000) or any(a > b for a, b in zip(box[:3], box[3:])):
            raise ValueError(f"Invalid bounds for {key}")
        if key.startswith("hub.") and (
            (box[0] <= 0 if key.endswith(".L") else box[3] >= 0)
            or max(abs(box[i] - (2807 if key.startswith("hub.rearStud.") else 0)) for i in (1, 4)) > 90
            or max(abs(box[i]) for i in (2, 5)) > 90
        ):
            raise ValueError(f"Check hub frame for {key}")
    covered = set()
    keys = set()
    at_series = False
    for i, row in enumerate(rows[EXTERIOR_ROWS:], EXTERIOR_ROWS):
        part = row["group"].removeprefix("gp97|body|")
        material = row["mat"]
        corners = row["corners"]
        key = (part, material, corners)
        if (
            set(row) != {"n", "t", "corners", "encoding", "group", "mat", "section"}
            or row["encoding"] != "native-f64-v1"
            or row["group"] != "gp97|body|" + part
            or part not in PARTS
            or corners not in (3, 4)
            or key in keys
        ):
            raise ValueError("Unexpected assembly surface")
        series = part.startswith("power.")
        hub = part.startswith("hub.")
        if (
            row["section"] != ("hub" if hub else "series" if series else "studio")
            or hub != (i < AUTHORED_ROWS)
            or (at_series and not series)
            or (hub and (corners != 3 or material != HUB_FINISH[part.split(".")[1]]))
        ):
            raise ValueError("Mixed placement frames or authored normals")
        at_series = series
        covered.add(part)
        keys.add(key)
    if covered != set(PARTS):
        raise ValueError("Incomplete Grand Prix assembly surfaces")

    first = rows[:EXTERIOR_ROWS]
    subset = {k: v for k, v in table.items() if k != "assembly"}
    subset.update(
        schema=1,
        packId=original_id,
        status=original_status,
        entries=first,
        bytes=sum(row_bytes(row) for row in first),
        normalBytes=sum(24 * row["n"] for row in first),
        partBounds={k: boxes[k] for k in required},
        nativeSurfaces=native_summary(first),
        palette={r["mat"]: table["palette"][r["mat"]] for r in first},
    )
    return subset


README = """Local visual assembly study. Open surfaces. No fit or manufacturing certification.
Preserves both blade choices and all older backing rows as independent alternatives.
The front bearing is a replacement study. Flange depth, wheel offset and poses are estimates.
Service alignment targets for the 16-inch application. Loaded tire shape is estimated.
No threaded fits, lug nuts, plunge, suspension travel or measured alignment.
Cabin, bay, floor, hoses, wiring, exhaust and links include inferred and schematic geometry.
The comparison harness comes from another application. Keep it out of the GTP assembly.
The partial L67 and MN7 exclude the JSFM converter. No physical installation is established.
Separate original-position front-frame studies are outside this assembly.
The first assembly.authoredRows rows have explicit float64 normals in gp97Normals.gz.
The remaining triangles and quads retain their original index order for normal generation.
The installed engine preserves the original repeated corners. Its first-diagonal
display split omits 73 zero-area halves. All native corners are kept in this ZIP.
Only section series uses shared-source coordinates. Add assembly.series.translationMM
in the author frame (left, aft, up) before measuring. The equivalent file translation
is (left, up, minus aft). All other surfaces use the front-axle frame directly.
Native positions are float64 mm. Earlier master conversions and limits are documented
in docs/grand-prix-assembly.md. The GLB is a separate float32 interchange copy.
"""
