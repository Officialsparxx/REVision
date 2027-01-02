"""Write a single, independently reviewable section. Never combine incomplete outputs."""

import argparse
from hashlib import sha256
from importlib import import_module
from pathlib import Path

from .design import D, HERE, RECORD, ROOT, assembly, read

# The keys also form the allowlist for the CLI. Specify transitive design dependencies
# so an edit to a tail lamp cannot invalidate a saved wheel, or vice versa.
PANEL = ("canopy", "shape", "panels")
CABIN = (*PANEL, "cabin")
DEPENDENCIES = {
    "wheel": ("emblem", "wheel_trim", "profiles", "tire"),
    "canopy": (),
    "lids": PANEL,
    "sides": (*PANEL, "badges", "arches"),
    "wheelhouses": (*PANEL, "arches"),
    "underbody": (*CABIN, "floor", "planar"),
    "front": (*PANEL, "badges", "optics"),
    "airflow": PANEL,
    "rear": (*PANEL, "badges", "optics"),
    "equipment": PANEL,
    "seating": CABIN,
    "controls": (*CABIN, "emblem"),
    "stack": (*CABIN, "receiver", "planar"),
    "dashboard": (*CABIN, "stack", "receiver", "planar"),
    "console": CABIN,
    "doors": (*CABIN, "badges", "sides", "arches", "trim"),
    "overhead": (*CABIN, "reading_mirror"),
    "interior": (*CABIN, "trim", "floor"),
    "luggage": (*CABIN, "trim", "floor"),
}
SCOPE = {
    "wheel": "N96, scalloped cap, service covers and P245/50ZR16 RS-A family tread study. No nut seat or load.",
    "canopy": "Closed CC1 glazing, surround and C49 grid. No thickness, lift motion or inner frame.",
    "lids": "Smooth hood and low rear deck. No hinges, latches or reinforcement.",
    "sides": "Closed doors, outer fender and quarters. No wheelhouse, inner stamping or latch assembly.",
    "wheelhouses": "Handed front liners and partial inner panels. No mounting holes, thickness or travel.",
    "underbody": "Pressed floor, sill seams, brace appearance and cargo well. No shell strength or fixture claim.",
    "front": "Domestic facelift fascia, black grille and three lamp pairs. No hidden supports or photometry.",
    "airflow": "Lower blade and vented outer pans. No screw locations, baffle, radiator fit or flow result.",
    "rear": "Cover, trim, lamps, low spoiler, mast and visible outlet ends. No pipe run or mounting lands.",
    "equipment": "Parked 24-inch blades, DG7 cases and handed replacement-glass guides. No motion or optics.",
    "seating": "Neutral leather visual study. No frame, mounting hardware, sweeps or restraint function.",
    "controls": "Four-spoke leather wheel, stalk and V8 cluster. No steering shaft, airbag or real readings.",
    "stack": "Center outlets, plaque, Monsoon CD and HVAC faces. No radio chassis or functional controls.",
    "dashboard": "Upper trim, arched brow, glovebox, side vents and light control. No supports or airbags.",
    "console": "MM6 gaiter, knob, cubby, armrest, parking lever, pedal covers. No pivot or travel.",
    "doors": "Neutral door cards and left/right switch groups. No wiring, door structure or latch linkage.",
    "overhead": "Neutral liner, visors, lamp, inside mirror and visible latches. No mounting or optics.",
    "interior": "Carpets, sill pads, lower quarter trim and belt appearance. No sheet metal or restraint fit.",
    "luggage": "Hatch carpet, rear grilles and covered storage well. No cargo volume or closure check.",
}


def sources(name, meta):
    """Keep a small audit trail without recording machine paths or copying other masters."""
    paths = [HERE / key for key in ("design.py", "study.py", "export.py", "camaro.json", "camaro.svg")]
    paths += [HERE / (module + ".py") for module in (*DEPENDENCIES[name], name)]
    if "badges" in DEPENDENCIES[name]:
        paths.append(HERE / "emblem.py")
    if {"floor", "arches"}.intersection(DEPENDENCIES[name]):
        paths.append(HERE / "chassis.json")
    if name != "wheel":
        paths += [HERE / key for key in ("body.json", "exterior.json", "photos.json")]
    if name in ("equipment", "wheel") or "cabin" in DEPENDENCIES[name]:
        paths += [ROOT / "cabin/riviera97/surfaces.py", ROOT / "cabin/riviera97/typeface.py"]
    if name == "wheel":
        paths += [ROOT / "vehicles/gp97" / path for path in ("mesh.py", "wheels.py", "review/running_gear.py")]
    if "cabin" in DEPENDENCIES[name]:
        paths.append(HERE / "cabin.json")
        paths += [ROOT / "vehicles/gp97" / path for path in ("mesh.py", "assembly/source.py", "assembly/craft.py")]
        if name == "seating":
            paths.append(ROOT / "vehicles/gp97/assembly/seats.py")
    paths += [HERE.parent / "common" / key for key in ("mesh.py", "surface.py", "kit.py")]
    paths += [ROOT / key for key in meta["engine"]["references"]]
    paths += [ROOT / meta["engine"]["master"], ROOT / "engines/ls1/applications.json"]
    paths += [HERE / "rotor.json", HERE / "rotor.py", ROOT / "packs/brakes.json", ROOT / "packs/gm-3800.json"]
    paths += [HERE / "rear-disc.json", HERE / "rear_disc.py", ROOT / "vehicles/gp97/review/rotors.py"]
    return {
        path.relative_to(ROOT).as_posix(): sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for path in paths
    }


def metadata(name):
    """Build the review record without generating a mesh or importing scientific modules."""
    if name not in DEPENDENCIES:
        raise ValueError("Unknown section")
    meta = assembly()
    meta["section"] = name
    meta["conversion"] = "Native float64 mm [X,Y,Z]. GLB float32 m [X,Z,-Y]. Original triangles."
    if name == "wheel":
        meta["frame"] = "Wheel center, +X outboard, +Y aft on the left wheel, +Z up, mm."
        meta["placements"] = meta["wheel"]["centers_mm"]
        meta["pose"] = "Nominal unloaded envelope at drawing centers. Right wheels turn 180 degrees about Z."
    else:
        if read(HERE / "body.json")["vehicle"] != meta["vehicle"]:
            raise ValueError("Exterior evidence mismatch")
        meta["bodyEvidence"] = ["vehicles/fbody/" + file for file in ("body.json", "exterior.json", "photos.json")]
        meta["frame"] = RECORD["datum"]
        meta["roadZ_mm"] = -D["hubHeight"]
        if {"floor", "arches"}.intersection(DEPENDENCIES[name]):
            if read(HERE / "chassis.json")["vehicle"] != meta["vehicle"]:
                raise ValueError("Chassis evidence mismatch")
            meta["bodyEvidence"].append("vehicles/fbody/chassis.json")
        if "cabin" in DEPENDENCIES[name]:
            if read(HERE / "cabin.json")["vehicle"] != meta["vehicle"]:
                raise ValueError("Cabin evidence mismatch")
            meta["bodyEvidence"].append("vehicles/fbody/cabin.json")
            meta["conversion"] += " Authored quads retained in NPZ. GLB uses diagonal 0–2."
    meta["sourceSha256"] = sources(name, meta)
    meta["assessment"] = dict(
        accuracy="Estimated geometry",
        confidence="Low",
        scope="US 2002 Camaro Z28 coupe, LS1 MM6. " + SCOPE[name],
        limits=RECORD["limitations"],
    )
    return meta


def section(name):
    meta = metadata(name)
    parts = import_module("." + name, package=__package__).build()
    if meta != metadata(name):
        raise RuntimeError("Source changed during section generation")
    return parts, meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("section", choices=tuple(DEPENDENCIES))
    parser.add_argument("out", type=Path, help="New output directory")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new output directory")
    from .export import write

    print(args.section, write(args.out, *section(args.section)))


if __name__ == "__main__":
    main()
