"""Explicit local catalog overlay. Never added to the release vehicle pack."""

from copy import deepcopy

from . import cabin_views
from .applications import (
    APPLICATIONS,
    CAP,
    CVS,
    DRIVE,
    HEIGHT,
    HUB,
    INCHES,
    NOMINAL,
    NOSE,
    PCD,
    RECORD,
    REVISION,
    SOURCES,
    TAIL,
    WB,
    WHEELS,
)
from .materials import OPACITY, PALETTE, linear, swatches

PROFILE = "mal14"
LABELS = {
    "book": "Chevrolet US brochure · dimensions and equipment",
    "press": "Chevrolet US specifications",
    "series": "GM 2014 identification guide · Malibu",
    "fleet": "GM fleet guide · pages 34–35",
    "incentives": "2014 fleet groups",
    "fleetBuild": "Fleet LS equipment example",
    "ls": "LS photo references",
    "studio": "LS studio views",
    "profile": "LT side reference",
    "faces": "Wheel faces and dimensions",
    "rims": "Service wheel candidates",
    "cv": "Canadian group · record 178",
    "eco": "ECO 2SA specifications",
    "withdrawn": "eAssist cancellation report",
    "road": "Equipment and limited production",
    "trims": "US retail styles",
    "gear": "Gearbox catalog",
    "service": "GM service identification",
    "check": "LTZ profile comparison",
    "ecoPlate": "GM PI1134 · badge position by engine",
    "plateParts": "Trunk and model nameplates",
    "plateService": "ECO service supersession",
    "manual": "GM owner’s manual · controls and gauges",
    "guide": "Getting to Know · instrument panel and MyLink",
    "lsCabin": "LS cabin · detailed photographs",
    "lsSpecs": "LS passenger room · nominal",
    "wheelGrip": "Steering wheel · secondary reference",
    "ecoCabin": "ECO 2.4 L · cabin listing",
}

LAYERS = {
    "nose": (
        "Front bumper",
        (0, 0, 765),
        "The bumper and lower opening follow frontal photographs. Absorber, brackets and active shutters are omitted.",
    ),
    "grille": (
        "Split grille and emblem",
        (0, 70, 1195),
        "The bars, dividers and bright rims follow the 2014 nose. Spacing and depth are estimated.",
    ),
    "headlamp": (
        "Headlamps",
        (194, 270, 687),
        "Reflector or projector styling only. The optical stack, beam and sockets are unmeasured.",
    ),
    "corners": (
        "Corners and fog lamps",
        (230, -140, 1015),
        "Closed inserts or fog lamp surrounds use the same bumper openings. No bracket locations.",
    ),
    "hood": (
        "Hood",
        (0, 510, 280),
        "Surface ridges and the panel edge are photo estimates. Underside, latch and hinges are absent.",
    ),
    "fender": (
        "Front fenders",
        (462, 16, 108),
        "Photographs guide the arch cuts and rolled edges. The inner structures and steering envelope are unknown.",
    ),
    "frontDoor": (
        "Front doors",
        (625, 10, 40),
        "Outer skin and pull recesses only. Door beams, hinges, latches and glass travel are unknown.",
    ),
    "rearDoor": (
        "Rear doors",
        (625, 10, -52),
        "The opening tracks the rear wheel arch. No inner panel, hardware, structural or motion data.",
    ),
    "handles": (
        "Door handles",
        (932, 105, 0),
        "Pulls use an estimated section above the cups. Only the left front key detail is shown.",
    ),
    "rocker": (
        "Rocker covers",
        (540, -186, 0),
        "The visible sill shape is an estimate. No lift points or structural rocker.",
    ),
    "quarter": (
        "Rear quarters",
        (448, 0, -145),
        "Arch flares are estimated. The filler opening is on the right only. No inner wheelhouse or filler neck.",
    ),
    "fuelDoor": (
        "Fuel door",
        (805, 90, -190),
        "Flush right-side lid. Position, diameter and perimeter are photographic estimates. No hinge or cap.",
    ),
    "reveals": (
        "Panel seams",
        (274, 180, 0),
        "Visual gap lines in assembled coordinates. These are not fabrication cuts or measured gaps.",
    ),
    "roof": (
        "Roof and pillars",
        (0, 1035, 0),
        "The header and roof crown use the nominal height with estimated sections. No reinforcement or drain channels.",
    ),
    "windshield": (
        "Windshield",
        (0, 544, 140),
        "The center base uses the Canadian A station. Curvature and frit are visual estimates. No thickness.",
    ),
    "backlight": (
        "Rear glass",
        (0, 540, -195),
        "The center base uses the Canadian B station. The heater grid is schematic.",
    ),
    "sideGlass": (
        "Side glass and seals",
        (365, 452, 0),
        "Side views guide the daylight opening. Tint is an illustration. No measured thickness, regulator or travel.",
    ),
    "mirrors": (
        "Mirrors",
        (926, 236, 82),
        "The sail and housing follow front and rear photographs. Width, curvature and mounting are estimates.",
    ),
    "wipers": (
        "Parked wipers",
        (0, 388, 225),
        "Visible arms and blades only. No pivots or evidence for the swept area.",
    ),
    "deck": (
        "Trunk lid",
        (0, 484, -266),
        "The deck lip and lamp divisions follow rear photographs. No inner metal, latch or hinge coordinates.",
    ),
    "tail": (
        "Rear bumper",
        (0, 0, -760),
        "The painted cover has a blank plate recess. Reinforcement and fastening points are absent.",
    ),
    "rearLamp": (
        "Rear lighting",
        (82, 218, -912),
        "Outer lenses and lid sections are distinct estimates. Internal patterns are illustrative.",
    ),
    "badges": (
        "Rear emblems",
        (0, 197, -1304),
        "Hand-drawn marks and relative placements only. Verify any individual car's badging.",
    ),
    "powerBadge": (
        "ECO or Turbo badge",
        (0, 35, -1185),
        "Red Turbo lettering on the left is an estimate. Check individual equipment.",
    ),
    "valance": (
        "Lower rear trim",
        (0, -250, -789),
        "Valance and visible outlet finishers only. Exhaust routing, hanger locations and diameters are unknown.",
    ),
    "liner": (
        "Visual backing",
        (0, -479, 0),
        "Dark display surfaces behind wheel wells and beneath carpet. No structural floor or mechanical assembly.",
    ),
}
for axle in ("front", "rear"):
    for side, label in (("L", "Left"), ("R", "Right")):
        LAYERS[axle + "Wheel" + side] = (f"{label} {axle} wheel", (1020, 0, 0), "")
LAYERS.update(cabin_views.LAYERS)


def equipment(app):
    return {"shell": "common", **{k: v for k, v in app.equipment.items() if v != "bare"}}


def identity(app):
    w = WHEELS[app.wheel]
    return dict(
        make="Chevrolet",
        model="Malibu",
        year=2014,
        origin="US",
        trim=app.trim,
        body="Sedan",
        engine=app.engine,
        transmission=DRIVE[app.engine][1],
        profile=PROFILE,
        tire=w.tire,
        face=app.wheel,
        pcd=PCD,
    )


def variant(app):
    w = WHEELS[app.wheel]
    body = "1GB69" if app.code in ("1LS", "1FL") else "1GD69" if app.luxury else "1GC69"
    cylinder, gear = DRIVE[app.engine]
    refs = ["mal14book", "mal14rims", "mal14faces"]
    if app.code == "2SA":
        refs.append("mal14eco")
    if app.code == "1FL":
        refs.append("mal14fleet")
    return dict(
        trim=app.trim,
        engine=app.engine,
        power=cylinder,
        transmission=gear,
        body="Sedan",
        ident=f"{body} · {app.code.split('-')[0]} · US series {app.series}",
        note="Front-wheel drive. The engine and gearbox identify the vehicle. Their geometry is absent.",
        exterior=dict(
            bodies=dict(Sedan=PROFILE),
            equipment=equipment(app),
            wheel=dict(
                code=w.tire,
                face=app.wheel,
                pcd=PCD,
                spokes=10 if w.inches in (17, 18) else 5,
                split=w.inches == 17,
                cover=False,
                refs=refs,
            ),
        ),
    )


def catalog():
    # Per-mille section stations for the comparison diagram only. There is
    # no rough 3D shell. The native surfaces do not inherit these values.
    profile = dict(
        name="Malibu · eighth-generation sedan",
        diagramOnly=True,
        basis="Schematic section curves for the facelift. See the selected exterior for the full geometry.",
        refs=["mal14book", "mal14ls", "mal14profile"],
        height=HEIGHT,
        overhang=-NOSE,
        wrap=[100, 908],
        glass=[305, 441, 715, 851],
        stations=[
            [100, 838, 0.971, 159],
            [165, 876, 0.996, 167],
            [225, 913, 1, 186],
            [305, 918, 0.985, 194],
            [421, 959, 0.979, 201],
            [529, 997, 0.981, 208],
            [693, 1055, 0.99, 218],
            [766, 1080, 0.999, 232],
            [851, 1094, 0.982, 260],
            [908, 1087, 0.959, 293],
        ],
        crown=[
            [0, 751],
            [40, 831],
            [120, 915],
            [232, 991],
            [305, 1001],
            [358, 1193],
            [441, 1417],
            [485, 1450],
            [561, HEIGHT],
            [643, 1452],
            [715, 1401],
            [786, 1289],
            [851, 1146],
            [929, 1146],
            [985, 1151],
            [1000, 1123],
        ],
        belt=[[305, 918], [412, 958], [537, 999], [695, 1055], [804, 1089], [851, 1094]],
        arch=[[53, 59], [53, 59]],
        rakeIn=0.366,
        roofDrop=57,
        tuck=84,
        header=25,
        windows=[[310, 518, 76, 22], [545, 659, 13, 4], [666, 751, 6, -57]],
        cPostCurve=22,
        glassRise=16,
        lower=[7, 33],
        chin=[
            [[0, 64], [0.2, 27], [0.43, 0], [0.66, 7], [0.84, 29], [1, 89]],
            [[0, 66], [0.15, 24], [0.41, 0], [0.52, 32], [0.6, 94], [0.91, 144], [1, 117]],
        ],
    )
    fleet = next(a for a in APPLICATIONS if a.code == "1FL")
    secondary = dict(
        trims=[fleet.trim],
        body="Sedan",
        label="Earlier fleet guide · inches",
        unit="in",
        source="mal14fleet",
        values=dict(length=191.3, width=73.0, height=57.6, wheelbase=107.8),
        note="The early guide differs by 0.2 in. It gives no alternate bumper definition.",
    )
    measured = [a.trim for a in APPLICATIONS if a.engine != "LUK"]
    section = dict(
        series="Malibu four-door sedan LS/LT/LTZ",
        body="Sedan",
        trims=measured,
        cm=CVS,
        row=178,
        compiled=2014,
        curbKg=1620,
        weight="60/40",
        note="Canadian group, applied to US cars as an estimate. Fleet and package differences remain open.",
        glassBasis="A and B guide the lower glass boundaries in the exterior and E guides the gutters. No independent survey.",
    )
    car = dict(
        year=2014,
        make="Chevrolet",
        model="Malibu",
        origin="US",
        code="1G*69",
        refs=["mal14book", "mal14series", "mal14gear", "mal14service", "mal14press", "mal14road"],
        variants=[variant(a) for a in APPLICATIONS],
        dimensionSets=[secondary],
        measurements=[section],
    )
    return dict(car=car, profile=profile, id=PROFILE)


def options(app, entries):
    w = WHEELS[app.wheel]
    refs = ["series", "ls", "profile", "faces", "rims", "cv", "service" if app.engine == "LKW" else "gear"]
    limits = (
        "The LS photos guide the shared body. Surface deviations, hidden structures and fit are unverified."
    )
    wheel_note = (
        f"P{w.tire} · {w.label}. The dark backing is illustrative. No brake or mounting face is assigned."
    )
    if app.code == "1FL":
        refs += ["fleet", "fleetBuild", "incentives"]
        limits = "Fleet guide length differs by 0.2 in. Projectors follow that early guide. Exact wheel and mirror details remain unresolved."
        wheel_note += " The guide identifies 16-inch aluminum. The LS face stands in for unconfirmed QW0."
    if app.engine == "LUK":
        refs += ["eco", "withdrawn", "road", "ecoCabin"]
        limits = "Limited run. Verify the car's identity, lamps, badge and wheel. The eAssist hardware and underbody are absent."
        wheel_note += " R1U is a visual reference. The 8 vs 8.5 in width conflict remains unresolved."
    if app.luxury:
        refs += ["check", "road"]
    notes = {k: item[2] or wheel_note for k, item in LAYERS.items()}
    refs.extend(("manual", "guide", "lsCabin", "lsSpecs", "wheelGrip"))
    notes["radio"] += (
        " The LS CD face follows the owner's manual, page 7-3."
        if app.cabin["media"] == "cd"
        else " The 7 inch diagonal follows Chevrolet. Display aspect and surround size are estimates."
    )
    notes["climate"] += (
        " Manual single zone." if app.cabin["climate"] == "single" else " Automatic dual zone."
    )
    notes["frontSeats"] += (
        " Leather-appointed finish."
        if app.luxury
        else " Premium cloth insert with darker bolsters."
        if app.cabin["upholstery"] == "premium"
        else " LS cloth."
    )
    refs.append("plateParts")
    if app.engine != "LTG":
        refs.extend(("ecoPlate", "plateService"))
        notes["powerBadge"] = (
            "PI1134 places this emblem on the left. 38 and 10 mm service offsets use estimated body edges. Hide for cars built without it."
            if app.engine == "LKW"
            else "PI1134 places the eAssist emblem on the right. Appearance and location estimated. The LKW installation dimensions do not apply."
        )
    notes["roof"] += " Closed sunroof outline and glass size estimated." if app.sunroof else " Fixed roof."
    if app.code == "1FL":
        notes["headlamp"] += " Projectors follow the fleet guide. T4A confirms only halogen."
    selected = equipment(app)
    rows = [r for r in entries if selected.get(r["slot"]) in r.get("finishes", {r["choice"]: r["mat"]})]
    if set(LAYERS) != {r["group"].split("|")[2] for r in rows}:
        raise ValueError(app.code)
    spec = dict(
        trims=[app.trim],
        body="Sedan",
        label="Chevrolet US brochure · inches",
        unit="in",
        source="mal14book",
        values=INCHES,
        note="The 191.5 in US retail envelope guides the shared body. Axle overhangs use the Canadian group. "
        + limits,
    )
    return dict(
        code=app.code,
        target=identity(app),
        vehicle="2014 Chevrolet Malibu " + app.trim,
        equipment=selected,
        selectedRows=len(rows),
        selectedFaces=sum(r["t"] for r in rows),
        configuration=app.summary,
        swatches=swatches(app),
        wheelNote=wheel_note,
        layerNotes=notes,
        reference=spec,
        sources=[[LABELS[k], "mal14" + k] for k in refs],
        assessment=dict(
            accuracy="Visual study",
            confidence="Low",
            scope="2014 US Malibu " + app.trim + " body and cabin",
            basis="Chevrolet’s 107.8 in wheelbase, 62.2 in front track and 62.0 in rear track constrain the body. Photos and GM illustrations guide the cabin.",
            limits=limits + " No physical fit or clearance check.",
        ),
    )


def review(entries):
    if any(k not in SOURCES for k in LABELS):
        raise ValueError("Missing source")
    return dict(
        vehicle="2014 Chevrolet Malibu · US",
        quality="visual study",
        revision=REVISION,
        units="mm",
        evidence="docs/malibu.md",
        scope="Stock-appearance body and cabin study · US sedan · estimated surfaces",
        studyLabel="Body and cabin study",
        cabinViews=cabin_views.views(),
        cabinLayers=list(cabin_views.LAYERS),
        limitations=RECORD["limitations"],
        axes="X left, Y up, Z forward",
        origin="Midpoint of the front hubs",
        nominalMM=NOMINAL,
        derivedMM=dict(frontOverhang=round(-NOSE, 6), rearOverhang=round(TAIL - WB, 6)),
        estimatedMM=dict(hubHeight=HUB, capFace=CAP),
        paint=["Atlantis Blue · estimate", "#" + PALETTE["pearl"][0]],
        palette={"review." + k: linear(recipe) + [OPACITY.get(k, 1)] for k, recipe in PALETTE.items()},
        localCatalog=catalog(),
        layers={k: r[0] for k, r in LAYERS.items()},
        separation={k: list(r[1]) for k, r in LAYERS.items()},
        extraSources={
            "mal14" + k: [label, SOURCES[k]["url"], SOURCES[k]["locator"]] for k, label in LABELS.items()
        },
        entries=entries,
        applications=[options(a, entries) for a in APPLICATIONS],
    )


def evidence(app):
    """Expand the LS record with only the appropriate application changes."""
    item = deepcopy(RECORD)
    w = WHEELS[app.wheel]
    power, gear = DRIVE[app.engine]
    item["vehicle"].update(
        trim=app.trim + " · four-door sedan · FWD", engine=power + " " + app.engine, transmission=gear
    )
    item["part"]["revision"] = "US series " + app.series + " · " + app.code + " · installed revision unknown"
    item["scope"] = (
        app.summary
        + ". Body and cabin appearance only. Exact wheel part number and service supersession unresolved."
    )
    if app.cabin["media"] == "cd":
        item["dimensions"] = [d for d in item["dimensions"] if d["id"] != "myLink"]
    if app.engine != "LKW":
        item["dimensions"] = [
            d for d in item["dimensions"] if d["id"] not in ("ecoInboard", "ecoAbove", "ecoBreak")
        ]
    source = ["book", "press", "rims", "faces"]
    if app.code == "1FL":
        source = ["fleet", "fleetBuild", "faces"]
    if app.code == "2SA":
        source = ["eco", "faces", "rims"]
    for row in item["dimensions"]:
        k = row["id"]
        if k in ("rim", "rimWidth", "tire", "radius"):
            row["value"] = {
                "rim": w.inches,
                "rimWidth": w.width,
                "tire": w.section,
                "radius": round(w.radius, 4),
            }[k]
            row["sources"] = source
            row["note"] = f"{app.trim} · P{w.tire} · {w.label}. {w.candidate} is a face reference only."
            if k == "radius":
                row["sources"] = source + ["calc"]
                row["note"] = f"{w.inches} × 25.4 / 2 + {w.section} × {w.aspect}/100, unloaded."
            if k == "rimWidth" and app.code in ("2SA", "1FL"):
                row["status"] = "estimated"
                row["note"] += " Appearance reference only. " + (
                    "Catalog also lists 8.5 inches." if app.code == "2SA" else "QW0 conflict."
                )
        if k == "length" and app.code == "1FL":
            row["sources"] += ["fleet"]
            row["note"] += " Shared reference only. The GM fleet guide says 191.3 inches."
        if app.engine == "LUK" and k in ("length", "width", "height", "frontTrack", "rearTrack", "wheelbase"):
            row["sources"] += ["eco"]
            row["note"] += " Shared retail envelope. The eAssist application rests on secondary evidence."
    return item
