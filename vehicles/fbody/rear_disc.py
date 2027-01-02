"""Pronto BR55050 comparison in the disc's own frame. No wheel placement.

Start from the same GP vented rim B-rep as the front. Extend a separate
drum from the underside of the mounting bell, keeping the inboard vent
mouth open. The bore of this drum is provisional. See rear-disc.json.
"""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from .rotor import HERE, write_reference

STEP = "BR55050-rear-visual-reference.step"


def recipe():
    evidence = json.loads((HERE / "rear-disc.json").read_text(encoding="utf8"))
    dims = {d["id"]: d for d in evidence["dimensions"]}
    values = {k: d["value"] for k, d in dims.items()}
    if evidence["part"]["number"] != "BR55050":
        raise ValueError("Recheck rear replacement identity")
    for k, d in dims.items():
        expected = "in" if k == "stockNew" else "count" if k in ("holes", "vanes") else "mm"
        if d["unit"] != expected:
            raise ValueError("Recheck units on " + k)
    keys = ("circle", "centerBore", "hole", "holes", "height", "outside", "thickness")
    if not all(dims[k]["status"] == "documented" and dims[k]["sources"] == ["pronto"] for k in keys):
        raise ValueError("Keep all catalog dimensions on the same product")
    if dims["drum"]["status"] != "estimated" or values["drumID"] is not None:
        raise ValueError("Re-evaluate parking drum construction")
    drum = values["drum"] / 2
    neck = values["neck"]
    if not (0.5 * (values["circle"] + values["hole"]) < values["deckR"] < drum
            < drum + values["drumWall"] < neck < values["outside"] / 2):
        raise ValueError("Impossible rear disc radii")
    return dict(
        axle="rear", units="mm", datum=evidence["datum"], status=evidence["limitations"],
        scope=evidence["scope"], hostTransform=None,
        stockComparison=dict(
            newThickness_in=values["stockNew"],
            difference_mm=round(values["thickness"] - values["stockNew"] * 25.4, 3),
            note="Different references, no tolerance or original casting identified.",
        ),
        service=dict(diameter=values["outside"], thickness=values["thickness"]),
        replacement=dict(
            kit="BR55050", height=values["height"], bore=values["centerBore"], circle=values["circle"],
            circleStatus=dims["circle"]["status"], hole=values["hole"], count=values["holes"],
        ),
        estimates=dict(
            neck=neck, wall=neck - drum, plateRatio=0.32,
            **{k: values[k] for k in ("deckR", "drum", "drumWall", "web", "vanes", "vaneWidth", "edgeBreak")},
        ),
    )


def design_id():
    digest = sha256(json.dumps(recipe(), sort_keys=True).encode())
    for path in (HERE / "rear_disc.py", HERE / "rear-disc.json", HERE / "rotor.py",
                 HERE.parent / "gp97/review/rotors.py"):
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def construct(cad, record):
    spec, ref, est = (record[k] for k in ("service", "replacement", "estimates"))
    back = -ref["height"]
    front = back + spec["thickness"]
    r = est["drum"] / 2
    wall = r + est["drumWall"]
    seat, web = est["deckR"], est["web"]
    brim = front - spec["thickness"] * est["plateRatio"]
    solid = cad.make_rotor(record)
    # Reinforce the inside of the taper before trimming the outer cone.
    shoulder = cad.turned([
        (seat - 7, 2 - web), (r + 2, 2 - web), (r + 2, -24), (r, -23),
        (r - 1, -21), (seat, -web - 2), (seat - 5, -web), (seat - 7, -web),
    ])
    # The brake track on the inner face extends inboard past the first plate.
    drum = cad.turned([
        (r, brim + 2), (wall, brim + 2), (wall, back + 3),
        (wall - 1, back + 2), (r + 1, back + 2), (r, back + 3),
    ])
    cap = cad.turned([
        (seat, 2), (est["neck"] + 6, 2), (est["neck"] + 6, front + 0.8),
        (wall + 9, front + 0.8), (wall + 6, front + 1.6), (wall + 2, front + 3.2),
        (wall, front + 5.2), (wall, -25), (wall - 1.5, -22.5),
        (seat + 2, -1.5), (seat, 0),
    ])
    solid = cad.combine(cad.BRepAlgoAPI_Fuse, [solid], [shoulder, drum])
    return cad.combine(cad.BRepAlgoAPI_Cut, [solid], [cap])


def measure(cad, solid, record):
    """In addition to the common checks, measure the internal cylindrical face."""
    report = cad.verify(solid, record)
    spans = []
    for item in cad.elements(solid, cad.TopAbs_FACE):
        face = cad.TopoDS.Face_s(item)
        surface = cad.BRepAdaptor_Surface(face)
        if surface.GetType() != cad.GeomAbs_Cylinder:
            continue
        cylinder = surface.Cylinder()
        if abs(2 * cylinder.Radius() - record["estimates"]["drum"]) > cad.EPS_MM:
            continue
        axis = cylinder.Axis()
        if abs(axis.Direction().Z()) < 0.999999:
            continue
        cad.require(abs(axis.Location().X()) + abs(axis.Location().Y()) <= cad.EPS_MM, "Eccentric drum")
        box = cad.Bnd_Box()
        cad.BRepBndLib.AddOptimal_s(face, box, False, False)
        _, _, a, _, _, b = box.Get()
        spans.append((a, b))
    cad.require(len(spans) == 1, "Expected one continuous drum")
    a, b = spans[0]
    cad.require(abs(a + record["replacement"]["height"] - 3) <= cad.EPS_MM and abs(b + 23) <= cad.EPS_MM,
                "Recheck the inner drum return")
    return dict(**report, drumSpan_mm=[a, b], provisionalDrum=True)


def build(out):
    write_reference(out, recipe(), design_id, STEP, construct, measure)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
