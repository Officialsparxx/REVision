"""Stage just one original-resolution group for the opt-in GTP pack.

Run separately for each section. Only a section whose bytes, proof and
authoring dependencies agree can enter a combined package. No new body
sampling, AO rebake, rendering, or in-place modification of inputs.
"""

import argparse
import json
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

import numpy as np

from tools.grand_prix_systems import HUB_FINISH, PARTS
from tools.native_geometry import native_summary

from ..review import measure
from ..review.source_check import require
from . import align, codec, front, pose, power
from .craft import Studio
from .materials import FINISH
from .source import PARENT, digest, original, read, report

# Keep each authoring job independent. No implicit job scheduling.
GROUPS = {
    "body": "front front_specs front_cad align archive glazing pose stations",
    "trim": "liner doors align instruments occupant seats",
    "seats": "seats restraints instruments occupant align",
    "cockpit": "dash instruments stack console occupant seats align",
    "structure": "pan occupant align",
    "suspension": "frame suspension fuel pan occupant align front_specs pose",
    "tank": "fuel pan occupant align",
    "pipes": "exhaust",
    "shafts": "shafts front_specs pose",
    "bay": "bay cooling fuel pan occupant align",
    "cooling": "cooling",
    "power": "power",
}
MASTER = {"power", "pipes", "bay", "cooling", "shafts"}
ALIGNED = {"body", "trim"}
ROOT = Path(__file__).resolve().parents[3]


def signature(group):
    """Include consumed geometry controls without relying on timestamps."""
    folder = Path(__file__).parent
    modules = set(GROUPS[group].split()) | {"stage", "codec", "source", "materials", "craft"}
    if group in MASTER:
        modules.add("power")
    paths = {folder / (key + ".py") for key in modules}
    paths.update(
        ROOT / name
        for name in (
            "tools/grand_prix_systems.py",
            "tools/native_geometry.py",
            "tools/grand_prix.py",
            "vehicles/gp97/datums.py",
            "vehicles/gp97/mesh.py",
            "vehicles/gp97/outline.py",
            "vehicles/gp97/shape.py",
            "vehicles/gp97/parts.py",
            "vehicles/gp97/trim.py",
            "cabin/riviera97/surfaces.py",
            "cabin/riviera97/dial_numbers.py",
            "cabin/riviera97/typeface.py",
        )
    )
    paths.update((folder.parent / "review").glob("*.py"))
    if {"align", "stations"} & modules:
        paths.update(folder.parent.glob("*.json"))
        paths.add(folder.parent / "cameras.py")
    result = sha256(PARENT.encode())
    if group in {"body", "shafts", "suspension"}:
        from .front_specs import design_id

        result.update(design_id().encode())
    for path in sorted(paths):
        result.update(
            path.relative_to(ROOT).as_posix().encode() + b"\0" + path.read_bytes().replace(b"\r\n", b"\n")
        )
    return result.hexdigest()


def measure_rows(rows):
    """Re-run the first review's section measurements on the revised batches."""
    surfaces = [{(r.part.removesuffix(".L"), r.material): (r.mesh, r.light)} for r in rows]
    joints = {(r.part, r.material): (r.mesh, r.light) for r in rows if r.part.startswith("roofJoint.")}
    survey = measure.survey(surfaces, joints)
    return dict(
        inspection=measure.inspection(surfaces, joints, survey),
        diagram=measure.side_diagram(surfaces),
        survey=survey,
    )


def hubs(studio):
    for side, hand, name in (("L", 1, "Driver"), ("R", -1, "Passenger")):
        for key, label, note, dx in (
            ("flange", "hub flange", "513121 envelope. Web thickness and pilot lengths inferred.", 234),
            (
                "carrier",
                "hub housing",
                "116 mm modified triangle. Bolt clocking, ears and sensor unresolved.",
                102,
            ),
            (
                "stud",
                "five studs",
                "GM 9595178. M12 × 1.5 × 40 with replacement head and knurl references.",
                415,
            ),
            ("rearStud", "rear wheel studs", "GM 9595178. Shared stud master on an estimated rear web.", 416),
            ("nut", "axle nut", "GM 10257766. M27 × 2 × 18. Smooth bore. Seating depth is provisional.", 623),
            (
                "bolt",
                "three mounting bolts",
                "11570580. M12 × 1.75 × 51. Smooth shank. Hex and flange inferred. No thread-fit model.",
                -283,
            ),
        ):
            studio.part(
                f"hub.{key}.{side}",
                name + " " + label,
                "rearSusp" if key == "rearStud" else "hubs",
                note,
                (hand * dx, 174 if key == "rearStud" else -174, 21),
                "hubs",
                "rear" if key == "rearStud" else "susp",
                "stud" if key in {"stud", "rearStud"} else "drive",
            )


def exterior(studio, out, review, folder, params):
    base = review / "GTP-1997-native"
    table = original(base)
    starting = list(read(base))
    old = json.loads((review / "Inspection.json").read_bytes())
    require(old["extents"]["tableSha256"] == PARENT, "Prior roof comparison")
    rows, alignment = align.compare(starting, params, old["photo"]["profile"])
    replacements, checks = front.install(starting, folder)
    edited = {r.parent: r for r in replacements if r.parent is not None}
    additions = [r for r in replacements if r.parent is None]
    require(
        len(edited) == 4 * len(front.CROWN) and len(additions) == 2 * len(HUB_FINISH),
        "wheel and hub batch count",
    )
    hubs(studio)
    for k, r in edited.items():
        rows[k] = r
    before = measure_rows(starting)
    for k, v in table["inspection"].items():
        require(abs(before["inspection"][k] - v) < 1e-7, f"Check exterior measurement {k}")
    require(before["diagram"] == table["diagram"], "Original diagram must be reproducible")
    corners = []
    for surfaces in (rows, additions):
        for i, row in enumerate(surfaces):
            surfaces[i], proof = pose.apply(row)
            if proof is not None:
                corners.append(proof)
    out["wheelPoses"] = corners
    out.update(measure_rows(rows))
    out.update(align=alignment, hubs=checks)
    out["palette"].update(table["palette"])
    same = changed = 0
    for i, (a, b) in enumerate(zip(starting, rows, strict=True)):
        require(a.parent == b.parent == i and (a.part, a.material) == (b.part, b.material), "Batch identity")
        require(
            np.array_equal(a.mesh.t, b.mesh.t) and np.array_equal(a.light, b.light),
            "Index or lighting change",
        )
        require(a.mesh.p.shape == b.mesh.p.shape and a.mesh.n.shape == b.mesh.n.shape, "Reduced mesh")
        if b is a:
            same += 1
        else:
            changed += 1
        yield b, table["entries"][i]["section"], [[a.part, len(b.mesh.p), len(b.mesh.t)]]
    out["bodyRows"] = dict(unchanged=same, revised=changed, new=len(additions))
    for row in additions:
        yield row, "hub", [[row.part, len(row.mesh.p), len(row.mesh.t)]]


def draw(group, studio, details, master, shape):
    """Build only the requested system."""
    if group == "trim":
        from . import doors, liner

        doors.build(studio, shape)
        liner.build(studio, shape)
    elif group == "seats":
        from . import restraints, seats

        seats.build(studio)
        restraints.build(studio)
    elif group == "cockpit":
        from . import console, dash, instruments, stack

        dash.build(studio)
        instruments.build(studio)
        stack.build(studio)
        console.build(studio)
    elif group == "structure":
        from . import pan

        pan.build(studio)
    elif group == "suspension":
        from . import frame, suspension

        frame.build(studio)
        suspension.build(studio)
    elif group == "tank":
        from . import fuel

        fuel.build(studio)
    elif group == "pipes":
        from . import exhaust

        exhaust.build(studio, master)
    elif group == "shafts":
        from . import shafts

        details["shafts"] = shafts.build(studio, master)
    elif group == "bay":
        from . import bay

        bay.build(studio, master)
    elif group == "cooling":
        from . import cooling

        cooling.build(studio, master)
    elif group == "power":
        master.parts(studio)
        for surface, labels in master.surfaces():
            yield surface, "series", labels
        return
    else:
        raise ValueError(group)
    for name, piece in studio.pieces.items():
        require(piece.items, f"No geometry for {name}")
        for batch, labels in piece.batches(name):
            yield batch, "studio", labels
        piece.items.clear()


def write(group, target, shape, *, review=None, hubs=None, native=None, geometry=None):
    studio = Studio()
    stamp = signature(group)
    details = dict(parent=PARENT, signature=stamp, group=group, palette={}, rows=[], entries=[], parts={})
    warnings = Counter()
    master = None
    if group in ALIGNED:
        details["shape"] = asdict(shape)
    if group in MASTER:
        master = power.Master.open(native, geometry)
        details["translationMM"] = list(power.TRANSLATION)
        details["palette"].update(master.palette())
    if group == "body":
        rows = exterior(studio, details, review, hubs, shape)
    else:
        rows = draw(group, studio, details, master, shape)
    target.mkdir(parents=True, exist_ok=False)
    g, n = target / "geometry.bin", target / "normals.bin"
    with g.open("xb") as cloud, n.open("xb") as normals:
        for row, section, labels in rows:
            entry, data, axes, proof = codec.encode(row, section, power.TRANSLATION, labels)
            if any(proof["check"].values()):
                print(row.part, row.material, proof["check"], flush=True)
            warnings.update(proof["check"])
            if (section == "series") != row.part.startswith("power."):
                raise ValueError("Missing shared-source placement")
            details["entries"].append(entry)
            details["rows"].append(proof)
            cloud.write(data)
            normals.write(axes)
    for name, part in studio.pieces.items():
        require(PARTS.get(name) == part.layer, f"Incorrect layer for {name}, {part.layer}")
        details["parts"][name] = dict(
            name=part.name,
            layer=part.layer,
            note=part.note,
            offset=list(part.offset),
            sources=list(part.sources),
        )
    used = {entry["mat"] for entry in details["entries"]}
    palette = {**details["palette"], **FINISH}
    # Use the parent car's paints and tire finishes when the rows join.
    if group != "body":
        used.difference_update({"paint", "tire", "tireMark"})
    details["palette"] = {key: palette[key] for key in sorted(used)}
    details["checks"] = dict(warnings)
    details["hashes"] = {f.name: digest(f) for f in (g, n)}
    require(stamp == signature(group), "Source changed during authoring")
    totals = native_summary(details["entries"])
    require(totals is not None and totals["rows"] == len(details["rows"]), "No surfaces")
    report(target / "index.json", details)
    print(group, len(details["parts"]), "additional groups", totals, dict(warnings))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=GROUPS)
    parser.add_argument("output", type=Path)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--hubs", type=Path)
    parser.add_argument("--native", type=Path)
    parser.add_argument("--geometry", type=Path)
    parser.add_argument("--trial", type=json.loads, default={})
    args = parser.parse_args()
    if args.group in MASTER and (args.native is None or args.geometry is None):
        parser.error("Supply the master --native and --geometry directories")
    if args.group == "body" and (args.review is None or args.hubs is None):
        parser.error("Supply the original --review and --hubs directories")
    write(
        args.group,
        args.output,
        align.Shape(**args.trial),
        review=args.review,
        hubs=args.hubs,
        native=args.native,
        geometry=args.geometry,
    )
