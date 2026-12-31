"""Stage the GS in the normal REVision Garage. No change to any stock package."""

import argparse
import json
import sys
from pathlib import Path

from tools.native_geometry import row_bytes

from .datums import DIMENSIONS, RECORD, ROOT
from .export import STEM, STUDY

# The app builder also runs as a standalone script, with its sibling tools on sys.path.
sys.path.insert(0, str(ROOT / "tools"))
from build_app import deliver, generate  # noqa: E402

# Layer names and illustrative exploded offsets (left, up, forward in mm).
# Each prefix names a set of existing parts. No surface is rebuilt here.
LAYERS = {
    "hood": ("Hood", (0, 540, 245), "hood"),
    "frontWing": ("Front fenders", (420, 0, 90), "frontWing frontShoulder"),
    "frontDoor": ("Front doors", (630, 0, 12), "frontDoor frontPull frontCup key frontDoorStrip"),
    "rearDoor": ("Rear doors", (630, 0, -90), "rearDoor rearPull rearCup rearDoorStrip"),
    "quarter": ("Rear quarters", (410, 0, -200), "quarter rearShoulder"),
    "deck": ("Trunk lid", (0, 475, -290), "deck trunkLock trunkJoint"),
    "roof": ("Roof and pillars", (0, 1020, 0), "roof pillars dripRail frameGap"),
    "glass": ("Windshield and rear glass", (0, 580, 0), "windscreen backlight"),
    "sideGlass": (
        "Side glass and seals",
        (380, 432, 0),
        "frontGlass rearGlass fixedGlass bPillar divider windowSill upperReveal",
    ),
    "mirrors": ("Mirrors", (880, 180, 60), "mirrorFoot mirrorCap mirrorBezel mirrorGlass"),
    "wipers": ("Windshield wipers", (0, 480, 120), "wipers"),
    "nose": ("Front bumper", (0, 0, 850), "nose intake fasciaJoint frontStrip"),
    "grille": ("Grille and emblem", (0, 95, 1230), "grille crest"),
    "headlamp": ("Headlights", (210, 210, 680), "headlamp"),
    "fog": ("Fog lamps", (180, -140, 1180), "fog"),
    "tail": ("Rear bumper", (0, 0, -750), "tail tailJoint rearStrip recess trunkLetters"),
    "rearLamp": ("Rear lighting", (105, 230, -920), "tailLamp reverse GS"),
    "fuel": ("Fuel door", (760, 85, -180), "fuel"),
    "trim": ("Trim and seams", (220, 160, 0), "shutLines fenderScript wings"),
    "outlets": ("Exhaust tips", (0, -320, -690), "tips"),
    "liner": ("Liners and visual backing", (0, -475, 0), "floor"),
}
for axle, label in (("front", "front"), ("rear", "rear")):
    for side, name in (("L", "Left"), ("R", "Right")):
        LAYERS[axle + side] = (name + " " + label + " wheel", (985, 0, 0), "")

GROUPS = {part: k for k, (_, _, parts) in LAYERS.items() for part in parts.split()}

# Include the limitation most likely to matter when one layer is isolated.
NOTES = {
    "hood": "Photos guide the crown and seams. The underside, latch and hinge locations are unknown.",
    "frontWing": "Arch lips and fender contours follow side views. The inner structure is absent.",
    "frontDoor": "Profiles and photos guide the skin and pull. The window mechanism, hinges and side structure are absent.",
    "rearDoor": "The trailing edge follows a visible seam. The window mechanism, hinges and side structure are absent.",
    "quarter": "Two side views guide the arch and shoulder. There is no inner quarter or wheel clearance survey.",
    "deck": "The lid seam follows the rear light panel. Hinges, latch and weather seals are missing.",
    "roof": "The roof follows the solid-roof GS silhouette. The pillars have no structural sections.",
    "glass": "The glass follows the photographed roof and belt line. The panes are opaque display surfaces.",
    "sideGlass": "The dark ceramic border and outer pane edge are distinct estimates. Glazing thickness and travel are unknown.",
    "mirrors": "The shell and sail follow front and rear views. Glass curvature, adjustment and mounting holes are unknown.",
    "wipers": "The blades represent the parked appearance. Pivot locations and sweep have not been measured.",
    "nose": "The bumper and lower intake follow a frontal photograph. No energy absorber or attachment geometry is shown.",
    "grille": "Slats, central bar and emblem are visual approximations. The grille has no fitted tabs.",
    "headlamp": "Lens outlines follow front and side photographs. Reflector bowls and fluting are visual details only.",
    "fog": "The openings follow a frontal photograph. Beam aim, lenses and brackets have no measured references.",
    "tail": "The bumper, blank recess and skirt follow a rear view. The reinforcement and fasteners are absent.",
    "rearLamp": "Photos guide the continuous red band and reverse strips. Optical properties and attachment details are unknown.",
    "fuel": "The visible door is on the left rear quarter. There is no hinge, filler neck or fuel system model.",
    "trim": "Trim lines and lettering are hand-shaped estimates. Clips and attachment holes are absent.",
    "outlets": "Two passenger-side tips reproduce the visible appearance. Pipe diameter and the exhaust route are unknown.",
    "liner": "These dark surfaces mask empty areas for display. They provide no evidence of the real floor, chassis or liners.",
}
for wheel in ("frontL", "frontR", "rearL", "rearR"):
    NOTES[wheel] = (
        "This study uses the P225/60R16 designation and a nine-opening wheel seen on a 1997 GS. "
        "The dark backing represents no specific brake. The mounting face, offset and tire deflection are unresolved."
    )


def layer(part):
    if ".liner." in part:
        return "liner"
    for axle in ("front", "rear"):
        if part.startswith(tuple(axle + p + "." for p in ("Tire", "Alloy", "Backing"))):
            return axle + part[-1]
    if part.startswith(("windscreen.frame.", "backlight.frame.")):
        return "roof"
    return GROUPS[part.split(".")[0]]


def material(key, recipe):
    hex_color, metal, rough = recipe

    def linear(c):
        v = c / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    color = list(map(linear, bytes.fromhex(hex_color)))
    return [color, metal, rough, STUDY["opacity"].get(key, 1)]


def review(directory):
    stem = directory / STEM
    src = json.loads(stem.with_suffix(".json").read_text(encoding="utf-8"))
    if any(src[k] != value for k, value in STUDY.items()) or src["units"] != "mm":
        raise ValueError("Recheck this application and revision before staging")
    table = {k: v for k, v in src.items() if k not in ("rows", "palette")}
    table["target"] = dict(
        make="Buick",
        model="Regal",
        year=1997,
        origin="US",
        trim="GS",
        body="Sedan",
        engine="L67",
        transmission="4T65-E HD",
        profile="reg97",
        tire="225/60R16",
    )
    table["reference"] = {
        "trims": ["GS"],
        "body": "Sedan",
        "label": "US GS brochure · inches",
        "unit": "in",
        "source": "reg97book",
        "values": {k: DIMENSIONS[k]["value"] for k in src["nominalMM"]},
        "note": "Page 5, GS column. The exterior uses this table. The shorter owner's manual dimensions remain available for comparison.",
    }
    table["paint"] = ["Bordeaux", "#" + src["palette"]["pearl"][0]]
    secondary = next(source for source in RECORD["evidence"] if source["id"] == "black97")
    table["extraSources"] = {
        "reg97BlackGS": ["1997 GS · four elevations and detail views", secondary["url"], secondary["locator"]]
    }
    table["sources"] = [
        ["1997 GS exterior photographs", "r97photos"],
        ["1997 GS · additional views and trim", "reg97BlackGS"],
        ["1998 Canadian elevations · page 14", "reg98ca"],
        ["1997 owner's manual · dimensions", "regManual1997"],
        ["Canadian Vehicle Specifications · row 45", "cvdata"],
    ]
    table["palette"] = {"review." + k: material(k, v) for k, v in src["palette"].items()}
    table["layers"] = {k: label for k, (label, _, _) in LAYERS.items()}
    if NOTES.keys() != LAYERS.keys():
        raise ValueError("Every isolated layer needs an evidence note")
    table["layerNotes"] = NOTES
    table["separation"] = {k: list(offset) for k, (_, offset, _) in LAYERS.items()}
    entries = table["entries"] = []
    for entry in src["rows"]:
        row = dict(entry)
        part = row.pop("part")
        row.update(
            group=f"review|{part}|{layer(part)}", mat="review." + row.pop("material"), shading="corner"
        )
        entries.append(row)
    if set(table["layers"]) != {e["group"].split("|")[2] for e in entries}:
        raise ValueError("The layer list and review surfaces disagree")
    table["bytes"] = sum(row_bytes(e) for e in entries)
    table["faces"] = sum(e["t"] for e in entries)
    return table, stem.with_suffix(".gz").read_bytes()


def build(assets, directory, dest, stock=None):
    if dest.exists():
        raise FileExistsError("Keep earlier Garage reviews intact")
    result = generate(
        assets, None, ROOT / "node_modules", exterior_review=review(directory), offline_stock=stock
    )
    deliver(dest, *result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path, help="Directory containing the generated hardware folder")
    parser.add_argument("directory", type=Path, help="Regal export directory")
    parser.add_argument("dest", type=Path, help="New local REVision HTML file")
    parser.add_argument(
        "--stock",
        type=Path,
        nargs=2,
        metavar=("RIVIERA_ZIP", "CRADLE_FOLDER"),
        help="Also include the pinned public Riviera and Grand Prix for local review",
    )
    args = parser.parse_args()
    build(args.assets, args.directory, args.dest, args.stock)
