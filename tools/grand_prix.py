"""The local Grand Prix study is opt-in, independent of all released models."""

import gzip
import io
import json
import math
import re
import zipfile
from hashlib import sha256

if __package__:
    from . import grand_prix_systems as systems
    from .native_geometry import native_summary, row_bytes
else:
    import grand_prix_systems as systems
    from native_geometry import native_summary, row_bytes

PACK_ID = "gp97-gtp-sedan-exterior-v1"
CAR = dict(year=1997, origin="US", make="Pontiac", model="Grand Prix", code="W")
VARIANT = dict(trim="GTP", engine="L67", transmission="4T65-E HD")
APPLICATION = dict(**CAR, **VARIANT, option="B4S", body="Sedan", drive="FWD", tire="225/60R16", wheel="QD1")
FRAME = "gp97-front-hubs-left-aft-up-mm"
STATUS = "Visual exterior study"
# Display coordinates only. Origin and stock surface positions stay in the hub frame.
CAMERA = dict(
    l=4991,
    w=923,
    front=1087,
    rear=3894,
    radius=330.8,
    d=dict(frontTrack=1568, rearTrack=1552),
    cap=[63.6, 63.6],
)
PAIRED = {
    "fender",
    "doorFront",
    "doorRear",
    "rocker",
    "grille",
    "fogLamp",
    "headlamp",
    "taillamp",
    "glass.front",
    "glass.rear",
    "glass.quarter",
    "wheelhouse",
    "mirror",
    *(
        f"wheels.{axle}.{part}"
        for axle in ("front", "rear")
        for part in ("tire", "wheel", "brakes", "caliper", "covers")
    ),
}
SINGLE = {
    "fasciaFront",
    "fasciaRear",
    "hood",
    "quarterRoof",
    "decklid",
    "fuelDoor",
    "spoiler",
    "exhaust",
    "valance",
    "intake",
    "windshield",
    "backlight",
    "cowl",
    "backing",
    "innerTrim",
    "highStop",
    "heater",
    "insideMirror",
}
DETAILS = {"roofJoint", "wiper.manual", "wiper.service", "doorEmblem"}
INSIGNIA = {"noseEmblem", "frontScript", "deckScript", "valanceScript"}
REQUIRED = SINGLE | {f"{name}.{side}" for name in PAIRED | DETAILS for side in ("L", "R")} | INSIGNIA
RUNNING_GEAR = dict(
    rotorDiameter=278,
    frontThickness=32.2,
    rearThickness=11,
    wheelCircle=115,
    estimatedOffset=52,
    replacementCircle=118,
    calipers="Schematic",
    wheelNutCover=dict(part="10028614", depth=29, replacementHex=19, position="Estimated"),
)


def table_digest(table):
    """Bind labels, row boundaries, geometry and normals. This is an integrity check only."""
    body = {k: value for k, value in table.items() if k != "tableSha256"}
    return sha256(
        json.dumps(body, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def select_variant(fleet):
    """Do not confer a body on other cars sharing the gp97 drawing, engine or chassis."""

    def matches(obj, expected):
        return all(obj.get(k) == v for k, v in expected.items())

    choices = [
        (car, v)
        for car in fleet["cars"]
        if matches(car, CAR) and not car.get("record")
        for v in car["variants"]
        if matches(v, VARIANT)
    ]
    if len(choices) != 1:
        raise ValueError("The Grand Prix study requires one US 1997 GTP")
    car, variant = choices[0]
    exterior = variant.get("exterior", {})
    wheel = exterior.get("wheel", {})
    pattern = dict(length=499.1, width=184.5, height=139, wheelbase=280.7, frontTrack=156.8, rearTrack=155.2)
    records = [
        r
        for r in car.get("dimensionSets", [])
        if r.get("source") == "gp"
        and r.get("unit") == "cm"
        and (not r.get("trims") or variant["trim"] in r["trims"])
        and r.get("body", "Sedan") == "Sedan"
    ]
    if len(records) != 1 or not matches(records[0]["values"], pattern):
        raise ValueError("Review the US 1997 Grand Prix dimensions before adding the study")
    if (
        exterior.get("bodies", {}).get("Sedan") != "gp97"
        or not matches(wheel, dict(code=APPLICATION["tire"], pcd=115, spokes=5, cover=False))
        or not matches(exterior.get("features", {}), dict(type="gt", spoiler=True, earlySE=False))
    ):
        raise ValueError("Grand Prix study equipment mismatch")
    for end, kind in (("front", "vented"), ("rear", "disc")):
        brake = wheel.get("brakes", {}).get(end, {})
        if not matches(
            brake,
            dict(
                type=kind,
                diameter=RUNNING_GEAR["rotorDiameter"],
                unit="mm",
                source="G97Disc",
                thickness=RUNNING_GEAR[end + "Thickness"],
            ),
        ):
            raise ValueError("Grand Prix study brake mismatch")
    return variant


def verify_table(table):
    fields = {
        "schema",
        "packId",
        "application",
        "status",
        "camera",
        "referenceFrame",
        "source",
        "revision",
        "step_mm",
        "inspection",
        "diagram",
        "runningGear",
        "partBounds",
        "entries",
        "palette",
        "nativeSurfaces",
        "bytes",
        "normalBytes",
        "geometrySha256",
        "normalSha256",
        "tableSha256",
    }
    expanded = isinstance(table, dict) and table.get("packId") == systems.PACK_ID
    if expanded:
        fields.add("assembly")
    if not isinstance(table, dict) or set(table) != fields:
        raise ValueError("Unexpected Grand Prix table fields")
    if table.get("tableSha256") != table_digest(table):
        raise ValueError("Modified Grand Prix table. Use all files from one export.")
    palette = table["palette"]
    for key, (rgb, metal, rough) in palette.items():
        if (
            not re.fullmatch("[a-zA-Z][a-zA-Z0-9]*", key)
            or len(rgb) != 3
            or not all(math.isfinite(v) and 0 <= v <= 1 for v in (*rgb, metal, rough))
        ):
            raise ValueError("Invalid Grand Prix finish")
    if expanded:
        try:
            table = systems.exterior(table, REQUIRED, PACK_ID, STATUS)
        except (TypeError, KeyError, IndexError, AttributeError) as error:
            raise ValueError("Invalid Grand Prix assembly metadata") from error
    rows = table["entries"]
    palette = table["palette"]
    measured = table.get("inspection", {})
    if set(measured) != {
        "length",
        "width",
        "height",
        "withMirrors",
        "B",
        "C",
        "D",
        "E",
        "F",
        "G",
        "station",
        "base",
        "rearSeal",
        "frontBand",
        "frontExtension",
    } or not all(type(v) in (float, int) and math.isfinite(v) and v > 0 for v in measured.values()):
        raise ValueError("Missing or invalid finished Grand Prix measurements")
    if len(table.get("diagram", [])) != 6 or any(
        not 6 <= len(ring) <= 2000
        or any(
            type(y) is not int or type(z) is not int or not (0 <= y <= 5000 and 0 <= z <= 1400)
            for y, z in ring
        )
        for ring in table["diagram"]
    ):
        raise ValueError("Invalid Grand Prix dimension diagram")
    if (
        table.get("schema") != 1
        or table.get("packId") != PACK_ID
        or table.get("application") != APPLICATION
        or table.get("referenceFrame") != FRAME
        or table.get("camera") != CAMERA
        or table.get("status") != STATUS
        or not all(
            re.fullmatch(r"[0-9a-f]{64}", str(table.get(k)))
            for k in ("source", "revision", "geometrySha256", "normalSha256")
        )
        or table.get("runningGear") != RUNNING_GEAR
        or table.get("step_mm") != 9
        or not rows
        or native_summary(rows) != table.get("nativeSurfaces")
    ):
        raise ValueError("Wrong Grand Prix application, revision or coordinate frame")
    if (
        any(
            row.get("encoding") != "native-f64-v1"
            or row.get("corners") != 3
            or set(row) != {"n", "t", "corners", "encoding", "group", "mat", "section"}
            for row in rows
        )
        or sum(row_bytes(row) for row in rows) != table.get("bytes")
        or 24 * table["nativeSurfaces"]["vertices"] != table.get("normalBytes")
    ):
        raise ValueError("Expected original Grand Prix triangles and authored normals")
    keys = {(row["section"], row["group"], row["mat"]) for row in rows}
    if (
        len(keys) != len(rows)
        or {s for s, _, _ in keys} != {0, 1, 2, 3, 4, "detail"}
        or {g for _, g, _ in keys} != {f"gp97|body|{name}" for name in REQUIRED}
        or {m for _, _, m in keys} != set(palette)
    ):
        raise ValueError("Incomplete or duplicate Grand Prix components")

    def finishes(part, side):
        return {m for _, g, m in keys if g == f"gp97|body|{part}.{side}"}

    for side in ("L", "R"):
        lamp = finishes("taillamp", side)
        mirror = finishes("mirror", side)
        if (
            not {"carmine", "markerRed", "outerlens"}.issubset(lamp)
            or {"citrine", "signal"}.intersection(lamp)
            or not {"citrine", "signal"}.issubset(finishes("headlamp", side))
            or not {"paint", "mirrorGlass", "trim"}.issubset(mirror)
            or ("graphite" in mirror) != (side == "R")
        ):
            raise ValueError("Check the Grand Prix lighting and door mirror references")
        for axle in ("front", "rear"):
            for group, materials in {
                "wheel": {"alloy", "gloss", "graphite", "rubber"},
                "tire": {"tire", "tireMark"},
                "brakes": {"cast"},
                "caliper": {"steel"},
                "covers": {"capBlack"},
            }.items():
                if finishes(f"wheels.{axle}.{group}", side) != materials:
                    raise ValueError(f"Check the {axle} {group} layers on the Grand Prix")
    bounds = table.get("partBounds")
    if not isinstance(bounds, dict) or set(bounds) != REQUIRED:
        raise ValueError("Incomplete Grand Prix part measurements")
    for name, box in bounds.items():
        if (
            not isinstance(box, list)
            or len(box) != 6
            or not all(type(v) in (float, int) and math.isfinite(v) for v in box)
            or any(box[i] > box[i + 3] for i in range(3))
            or sum(box[i] < box[i + 3] for i in range(3)) < 2
            or (name.endswith(".L") and box[0] <= 0)
            or (name.endswith(".R") and box[3] >= 0)
        ):
            raise ValueError(f"Invalid Grand Prix part bounds for {name}")
    for side, sign in (("L", 1), ("R", -1)):
        for axle, y in (("front", 0), ("rear", CAMERA["rear"] - CAMERA["front"])):
            prefix = f"wheels.{axle}."
            x = sign * CAMERA["d"][axle + "Track"] / 2
            tire = bounds[prefix + "tire." + side]
            cap = bounds[prefix + "covers." + side]
            nominal = [x - 112.5, y - 338.2, -CAMERA["radius"], x + 112.5, y + 338.2, 338.2]
            if expanded:
                nominal, cover = systems.corner_bounds(axle, side)
                bad_cover = any(abs(a - b) > 1e-6 for a, b in zip(cap, cover, strict=True))
            else:
                bad_cover = abs(cap[3] - cap[0] - RUNNING_GEAR["wheelNutCover"]["depth"]) > 1e-6
            if bad_cover or any(abs(a - b) > 1e-6 for a, b in zip(tire, nominal, strict=True)):
                raise ValueError(f"Check the {axle} tire or cover dimensions on the Grand Prix")


def local_download(table, raw_table, assets):
    """Create a reproducible local ZIP using only the three verified inputs.

    Embed the headers and directory around the existing gzip members. The
    browser can save this file even when it cannot initialize a 3D preview.
    """
    keys = ("gp97", "gp97Normals")
    files = {"geometry/gp97.json": raw_table}
    files.update({f"geometry/{key}.gz": assets[key] for key in keys})
    expanded = table.get("packId") == systems.PACK_ID
    manifest = dict(
        packId=systems.PACK_ID if expanded else PACK_ID,
        application=APPLICATION,
        revision=table["revision"],
        status=systems.STATUS if expanded else STATUS,
        sha256={name: sha256(blob).hexdigest() for name, blob in files.items()},
    )
    files["integrity.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    files["README.txt"] = (
        (
            "REVision / US 1997 Pontiac Grand Prix GTP sedan / B4S\n"
            + systems.README
            + "Use the geometry folder as --grand-prix in a matching local build. No Windows installer.\n"
            "Packed coordinates are left, up, forward. No display or exploded offsets.\n"
            "partBounds uses assembled min X Y Z then max X Y Z, positive left, aft, up.\n"
        ).encode()
        if expanded
        else (
            "REVision / US 1997 Pontiac Grand Prix GTP sedan / B4S\n"
            "Local visual exterior study. Open surfaces. Fit and manufacturing dimensions unverified.\n"
            "No cabin, powertrain or chassis. The two wiper lengths are alternatives.\n"
            "The heater grid, calipers and concealed backings are schematic.\n"
            "The optional manual mirror uses an estimated pose and shape.\n"
            "Wheel nut covers use an estimated profile and position. Threads and nuts are omitted.\n"
            "Keep the provisional front frame separate. Its flange overlaps the estimated rotor web.\n"
            "Use the geometry folder as the --grand-prix input in a matching local source build.\n"
            "This archive is separate from Windows model installation. See docs/grand-prix.md.\n"
            "Native float64 millimetres and normals. The front axle is the origin.\n"
            "Packed coordinates are left, up, forward. No display offsets or poses.\n"
            "partBounds uses original min X Y Z then max X Y Z, positive left, aft, up.\n"
        ).encode()
    )
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, blob in files.items():
            entry = zipfile.ZipInfo(name)
            entry.create_system = 0
            archive.writestr(entry, blob, compress_type=zipfile.ZIP_STORED)
    with zipfile.ZipFile(output) as archive:
        if archive.namelist() != list(files) or any(archive.read(k) != v for k, v in files.items()):
            raise ValueError("Grand Prix archive failed readback")
        start = 0
        for key, following in zip(keys, ("geometry/gp97Normals.gz", "integrity.json")):
            end = archive.getinfo(following).header_offset
            stop = end - len(assets[key])
            if stop <= start or output.getbuffer()[stop:end] != assets[key]:
                raise ValueError("Grand Prix ZIP does not match its viewer inputs")
            assets["zip-" + key] = output.getvalue()[start:stop]
            start = end
        assets["zip-gp97End"] = output.getvalue()[start:]
    return dict(
        filename=(
            "Grand-Prix-1997-GTP-Assembly-Native.zip" if expanded else "Grand-Prix-1997-GTP-Sedan-Native.zip"
        ),
        label="1997 Grand Prix GTP sedan · "
        + ("Local assembly study" if expanded else "Local exterior study"),
        bytes=output.getbuffer().nbytes,
        sha256=sha256(output.getbuffer()).hexdigest(),
    )


def matches_stream(blob, expected):
    """Read through the gzip trailer without allocating the full decoded payload."""
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
        while chunk := stream.read(1024 * 1024):
            expected -= len(chunk)
            if expected < 0:
                return False
    return expected == 0


def read_grand_prix(folder, check_private):
    """Only three named files. Verify the exact table and the two gzip streams together."""
    raw = (folder / "gp97.json").read_bytes()
    text = raw.decode("utf8")
    check_private(text)
    table = json.loads(text)
    verify_table(table)
    assets = {}
    for key, count, digest in (
        ("gp97", "bytes", "geometrySha256"),
        ("gp97Normals", "normalBytes", "normalSha256"),
    ):
        blob = (folder / (key + ".gz")).read_bytes()
        if sha256(blob).hexdigest() != table.get(digest) or not matches_stream(blob, table[count]):
            raise ValueError(f"Mismatched Grand Prix payload at {key}")
        assets[key] = blob
    package = local_download(table, raw, assets)
    return table, assets, package
