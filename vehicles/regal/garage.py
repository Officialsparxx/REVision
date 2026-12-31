"""Write the finished exterior for the local study loader of REVision Garage.

`python -m vehicles.regal.garage SECTIONS OUTPUT` writes study.json and study.gz, one body with an
application for each model year. `--year` limits it to one of them. With `--html ASSETS FILE` it
also builds a separate Garage page. That needs the study loader in tools/build_app.py.

Nothing is remodelled. Points keep their double-precision coordinates. Points that meet at a
section end or on the centre line become one, because the loader works out the shading from
shared points. Panel edges stay apart, so their flanges cannot bend the shading of a panel.
"""

import argparse
import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from tools.native_geometry import encode_surface, native_summary, row_bytes

from .datums import HUB_HEIGHT, TIRE_RADIUS, TRACK
from .years import YEARS

ROOT = Path(__file__).resolve().parents[2]
SECTIONS = 5
# Largest distance between section ends, and the largest turn that still counts as smooth.
MEET, SMOOTH = 0.1, np.cos(np.radians(3))

# Layer: name, exploded offset (left, up, forward in mm), parts, and the limit that matters when it is shown alone.
LAYERS = {
    "hood": ("Hood", (0, 540, 245), "hood", "Seams and crown come from the side drawing and photos of two real cars. The height of the creases is estimated. The underside, latch and hinges are absent."),
    "frontWing": ("Front fenders", (420, 0, 90), "fender", "The wheel opening and seams are solved from the drawing and photos. Edge radii are estimated. The inner structure is absent."),
    "frontDoor": ("Front doors", (630, 0, 12), "doorFront fenderScript", "Seams, accent strip, handle and script are placed from photos. Gap width and cup depth are estimated. Hinges, window mechanism and structure are absent."),
    "rearDoor": ("Rear doors", (630, 0, -90), "doorRear", "Seams, accent strip and handle are placed from photos. Gap width and cup depth are estimated. Hinges, window mechanism and structure are absent."),
    "quarter": ("Rear quarters", (410, 0, -200), "quarter", "The wheel opening, shoulder and trunk seam follow the drawing and photos. There is no inner quarter or wheel clearance survey."),
    "deck": ("Trunk lid", (0, 475, -290), "decklid", "Photos of both cars place its seams within about 6 mm. Hinges, latch and weather seals are absent."),
    "roof": ("Roof and roof strips", (0, 1020, 0), "roof roofStrip", "Strips and window corners set the shape across the car. Along the middle, two photos that were not used agree within about 5 mm. The strips lie 60 mm closer together than the Canadian survey records."),
    "glass": ("Windshield and rear glass", (0, 580, 0), "windshield backlight heater stopLamp", "The edges are averaged from four outlines in front and seven at the rear. Thickness is unknown. The width of the black border and the stop lamp housing are estimated."),
    "sideGlass": ("Side glass", (380, 432, 0), "glass.front glass.rear glass.quarter", "The outlines are drawn and agree with photos. Thickness and travel are unknown."),
    "mirrors": ("Mirrors", (880, 180, 60), "mirror", "The housing follows six photo outlines within about 4 mm. The mirrors fold, so their position on a car varies. Wall and glass depth are estimated."),
    "wipers": ("Cowl and wipers", (0, 480, 120), "cowl wipers", "The trough, blade shape and parked position are visual estimates."),
    "nose": ("Front bumper", (0, 0, 850), "fasciaFront bumperStripFront intake", "The face, strip and openings are placed from photos. Three photos of both cars place the corners within about 6 mm. No absorber or attachment geometry is shown."),
    "grille": ("Grille and emblem", (0, 95, 1230), "grille crest", "The opening and emblem are placed from photos. The section of the bars is estimated."),
    "headlamp": ("Headlights", (210, 210, 680), "headlamp", "The outlines are placed from photos of both cars. At the outer corner the glass is uncertain by about 10 mm. Reflectors and bulbs are visual estimates."),
    "fog": ("Fog lamps", (180, -140, 1180), "fogLamp", "The openings are placed from photos. The interior is a visual estimate."),
    "tail": ("Rear bumper", (0, 0, -750), "fasciaRear bumperStripRear platePocket", "Four photos place the corners within about 10 mm. The depth of the plate recess is estimated. The reinforcement is absent."),
    "rearLamp": ("Rear lighting", (105, 230, -920), "taillamp GS", "Outline, joint and clear bars are placed from photos of both cars. The interior is a visual estimate."),
    "fuel": ("Fuel door", (760, 85, -180), "fuelDoor", "The door is on the left rear quarter. There is no hinge, filler neck or fuel system model."),
    "rocker": ("Rocker panels", (360, -160, 0), "rocker", "The lower edge follows the side drawing. The structure behind it is absent."),
    "outlets": ("Exhaust tips", (0, -320, -690), "exhaust", "Two tips on the right follow photos. Their length and the exhaust route are estimated or unknown."),
    "liner": ("Liners and visual backing", (0, -475, 0), "backing wheelhouse innerTrim", "These dark surfaces only stop the view through the car. They are no evidence of the real floor, structure or liners."),
}  # fmt: skip
WHEEL = "Track, rim, tire size, bolt circle and disc size are documented. Wheel section, offset, caliper, tread and ride height are estimates."
for _axle in ("front", "rear"):
    for _side, _word in (("L", "Left"), ("R", "Right")):
        LAYERS[_axle + _side] = (f"{_word} {_axle} wheel", (985, 0, 0), "", WHEEL)
HOME = {part: key for key, (_, _, parts, _) in LAYERS.items() for part in parts.split()}
# Parts that are not a left and right pair.
WHOLE = {"hood", "decklid", "roof", "windshield", "backlight", "heater", "stopLamp", "cowl", "wipers", "fasciaFront", "intake", "grille", "crest", "fasciaRear", "platePocket",
         "taillamp", "GS", "fuelDoor", "exhaust", "backing", "innerTrim"}  # fmt: skip
# As the viewer shows these finishes elsewhere.
OPACITY = {"solar": 0.57, "outerlens": 0.2, "candy": 0.48, "citrine": 0.58}
FINISH = {"paint": "pearl"}


def joined(folder, count=SECTIONS):
    """Saved sections as {(part, material): (points, normals, triangles, light, section)}."""
    table, source = {}, set()
    for k in range(count):
        with np.load(Path(folder) / f"section{k}.npz") as f:
            source.add(str(f["source"]))
            for key in f.files:
                if key.endswith("|p"):
                    name = key[:-2]
                    p, n, t, seen = (f[f"{name}|{w}"] for w in ("p", "n", "t", "seen"))
                    table.setdefault(tuple(name.split("|")), []).append((p, n, t.astype(np.int64), seen, np.full(len(p), k)))
    if len(source) != 1:
        raise ValueError("The saved sections come from different sources. Build them all again.")
    rows = {}
    for key, parts in table.items():
        at = np.cumsum([0] + [len(r[0]) for r in parts])
        p, n, seen, section = (np.concatenate([r[i] for r in parts]) for i in (0, 1, 3, 4))
        rows[key] = p, n, np.vstack([r[2] + a for r, a in zip(parts, at)]), seen, section
    return rows, source.pop()


def pieces(p, t):
    """Number each point by the connected piece it belongs to."""
    _, same = np.unique(np.round(p, 6), axis=0, return_inverse=True)
    same = same.ravel()
    u = same[t]
    ends = np.r_[u[:, 0], u[:, 0]], np.r_[u[:, 1], u[:, 2]]
    graph = coo_matrix((np.ones(2 * len(t)), ends), shape=(same.max() + 1,) * 2)
    return connected_components(graph, directed=False)[1][same]


def welded(p, n, t, section):
    """Points to keep, and the triangles on them. Triangles without any area are left out."""
    pairs = [np.empty((0, 2), int)]
    for k in range(section.max()):
        a, b = np.flatnonzero(section == k), np.flatnonzero(section == k + 1)
        if len(a) and len(b):
            a, b = a[p[a, 1] > p[a, 1].max() - 1e-6], b[p[b, 1] < p[b, 1].min() + 1e-6]
            far, near = cKDTree(p[a]).query(p[b])
            ok = (far < MEET) & ((n[a[near]] * n[b]).sum(1) > SMOOTH)
            pairs.append(np.c_[a[near[ok]], b[ok]])
    middle = np.flatnonzero(np.abs(p[:, 0]) < 1e-6)
    if len(middle):
        q = middle[cKDTree(p[middle]).query_pairs(1e-6, output_type="ndarray")]
        pairs.append(q[(n[q[:, 0]] * n[q[:, 1]]).sum(1) > SMOOTH])
    pairs = np.vstack(pairs)
    label = connected_components(coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(p),) * 2), directed=False)[1]
    keep = np.unique(label, return_index=True)[1]
    t = label[t]
    a, b, c = (p[keep][t[:, i]] for i in range(3))
    return keep, t[(np.cross(b - a, c - a) != 0).any(1)]


def divided(part, p, t):
    """(name, chosen triangles) with the roof apart from the rear quarters and paired parts by side."""
    x = p[t].mean(1)[:, 0]
    if part == "quarterRoof":
        piece = pieces(p, t)[t[:, 0]]
        middle = np.isin(piece, np.unique(piece[np.abs(p[t][:, :, 0]).min(1) < 1e-6]))
        yield from (("roof", middle), ("quarter.L", ~middle & (x > 0)), ("quarter.R", ~middle & (x <= 0)))
    elif part in WHOLE:
        yield part, np.ones(len(t), bool)
    else:
        yield from ((part + ".L", x > 0), (part + ".R", x <= 0))


def layer(name):
    base = name[:-2] if name[-2:] in (".L", ".R") else name
    return base.split(".")[1] + name[-1] if base.startswith("wheels.") else HOME[base]


def hub_face(rows):
    """How far the middle of the wheel cap stands out from the wheel centre plane."""
    p = np.vstack([row[0] for key, row in rows.items() if key[0] == "wheels.front.wheel"])
    return round(float(p[np.hypot(p[:, 1], p[:, 2]) < 25][:, 0].max()) - TRACK[0] / 2, 1)


def swatch(rgb):
    s = [12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055 for c in rgb]
    return "#" + "".join(f"{round(255 * c):02x}" for c in s)


def application(year):
    """What the study needs to know about one model year. Its geometry is the same for all of them."""
    record = YEARS[year]
    return dict(
        vehicle=record["vehicle"],
        target=dict(make="Buick", model="Regal", year=year, origin="US", trim="GS", body="Sedan", engine="L67", transmission="4T65-E HD", profile="reg97", tire="225/60R16"),
        reference=dict(trims=["GS"], body="Sedan", **{k: record[k] for k in ("label", "unit", "source", "values", "note")}),
    )


def study(folder, years=tuple(YEARS)):
    """Table and compressed geometry. Several years share one body."""
    from .datums import FRONT, HEIGHT, LENGTH, REAR, WB, WIDTH
    from .parts import PALETTE

    rows, source = joined(folder)
    entries, blocks = [], []
    for (part, mat), (p, n, t, seen, section) in sorted(rows.items(), key=lambda row: row[0]):
        keep, t = welded(p, n, t, section)
        p, seen = p[keep], seen[keep]
        for name, chosen in divided(part, p, t):
            if not chosen.any():
                continue
            used, corners = np.unique(t[chosen], return_inverse=True)
            points = np.ascontiguousarray(p[used][:, [0, 2, 1]] * [1, 1, -1], dtype="<f8")
            light = np.round(np.clip(seen[used], 0, 1) * 255).astype(np.uint8)
            row, data = encode_surface(points, corners.reshape(-1, 3).astype("<u4"), light)
            entries.append(dict(**row, group=f"review|{name}|{layer(name)}", mat="review." + FINISH.get(mat, mat), shading="corner"))
            blocks.append(data)
    if {e["group"].split("|")[2] for e in entries} != set(LAYERS):
        raise ValueError("The layer list and the parts disagree")
    payload = gzip.compress(b"".join(blocks), 5, mtime=0)
    used = {e["mat"] for e in entries}
    palette = {"review." + FINISH.get(k, k): [*v, OPACITY.get(k, 1)] for k, v in PALETTE.items()}
    apps = [application(year) for year in years]
    own = apps[0] if len(apps) == 1 else dict(vehicle="US 1997½ and 1998 Buick Regal GS sedan", applications=apps, sharedNote="The 1997½ and 1998 GS sedans share this exterior.")
    table = dict(
        **own,
        application="W · FWD · 3800 Series II L67 · 4T65-E HD",
        scope="Exterior visual study · estimated surfaces · no fit or clearance claim",
        limitations="No cabin, powertrain, underbody or structure. No panel moves.",
        revision="regal-gs-shared-" + source[:12],
        assessment=dict(
            accuracy="Visual study",
            confidence="Low",
            scope=" and ".join(YEARS[year]["name"] for year in years) + " Regal GS exterior",
            basis="Length, width, height, wheelbase, tracks, rim, tire and disc sizes are documented. Outlines and seams are solved from a side drawing, "
            "brochure photos and 15 photos of two real cars, a 1997½ GS and a 1998 GS. Both cars fit one body. Two more photos check it.",
            limits="No car was measured. Three sizes in the Canadian survey differ by 60 to 116 mm. "
            "Gap widths, lamp interiors, recess depths, relief of the lettering and colors are estimates.",
        ),
        quality="visual study",
        configuration="Solid roof, nine-opening 16 inch wheels, two-tone paint",
        evidence="docs/regal.md",
        origin="Midpoint of the front hubs",
        axes="X left, Y up, Z forward",
        units="mm",
        nominalMM=dict(length=LENGTH, width=WIDTH, height=HEIGHT, wheelbase=WB, frontTrack=TRACK[0], rearTrack=TRACK[1]),
        derivedMM=dict(frontOverhang=FRONT, rearOverhang=REAR, unloadedRadius=TIRE_RADIUS),
        estimatedMM=dict(hubHeight=HUB_HEIGHT, capFace=hub_face(rows)),
        paint=["Dark red", swatch(PALETTE["paint"][0])],
        sources=[
            ["1998 Canadian brochure · page 14", "reg98ca"],
            ["1997 US brochure", "reg97book"],
            ["1998 Regal GS · photographs", "r98Check"],
            ["1997 GS · walk-around photographs", "reg97BlackGS"],
            ["Canadian Vehicle Specifications", "cvdata"],
        ],
        extraSources={"reg97BlackGS": ["1997 GS · four elevations and detail views", "https://www.hagerty.com/marketplace/auction/1997-buick-regal/3Qsy5GK383vxlDLiIQzP0U", "Black and gray US 1997 GS. Gallery pictures 3, 4, 5, 7, 9, 10, 11 and 12."]},
        palette={k: v for k, v in palette.items() if k in used},
        layers={k: v[0] for k, v in LAYERS.items()},
        layerNotes={k: v[3] for k, v in LAYERS.items()},
        separation={k: list(v[1]) for k, v in LAYERS.items()},
        nativeSurfaces=native_summary(entries),
        geometrySha256=sha256(payload).hexdigest(),
        entries=entries,
        bytes=sum(row_bytes(e) for e in entries),
        faces=sum(e["t"] for e in entries),
    )
    return table, payload


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sections", type=Path, help="Folder with the five saved sections")
    parser.add_argument("output", type=Path, help="Folder for study.json and study.gz")
    parser.add_argument("--year", type=int, choices=sorted(YEARS), help="Only this model year")
    parser.add_argument("--html", type=Path, nargs=2, metavar=("ASSETS", "FILE"), help="Also build a separate Garage page")
    args = parser.parse_args()
    table, payload = study(args.sections, (args.year,) if args.year else tuple(YEARS))
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "study.json").write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")
    (args.output / "study.gz").write_bytes(payload)
    print(table["vehicle"], len(table["entries"]), "surfaces,", table["faces"], "triangles,", len(payload), "bytes")
    if args.html:
        sys.path.insert(0, str(ROOT / "tools"))
        from build_app import deliver, generate

        if args.html[1].exists():
            raise FileExistsError("Keep earlier Garage pages. Choose a new file.")
        deliver(args.html[1], *generate(args.html[0], None, ROOT / "node_modules", exterior_review=(table, payload)))


if __name__ == "__main__":
    main()
