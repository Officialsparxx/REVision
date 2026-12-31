"""Build and independently reopen one unthreaded visual reference in the CAD environment."""

import argparse
import json
from hashlib import sha256
from math import atan2, cos, pi, sin, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory

from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_FACE
from OCP.TopoDS import TopoDS

from .cover_specs import design_id, recipe
from .rotors import (
    EPS_MM,
    combine,
    elements,
    load_step,
    one_solid,
    require,
    tessellate,
    turned,
    volume,
    write_step,
)


def make_cover(record):
    """Base plane Z=0, axis outward. No helical or functional surfaces."""
    est = record["estimates"]
    length = record["catalog"]["length"]
    flat = record["replacement"]["acrossFlats"]
    r, z = est["barrelRadius"], est["shoulder"]
    lip = est["bevel"]
    barrel = turned(
        [
            (0, 0),
            (r - 0.45, 0),
            (r, 0.45),
            (r, z - 1.65),
            (r - 0.45, z - 0.8),
            (r - 1.25, z - 0.25),
            (r - 2.3, z),
            (0, z),
        ]
    )
    # Straight flats terminating in a small planar edge break.
    head = BRepOffsetAPI_ThruSections(True, True)
    for level, span in ((z - 1, flat), (length - lip, flat), (length, flat - 2 * lip)):
        poly = BRepBuilderAPI_MakePolygon()
        for i in range(6):
            a = i * pi / 3
            poly.Add(gp_Pnt(span / sqrt(3) * cos(a), span / sqrt(3) * sin(a), level))
        poly.Close()
        head.AddWire(poly.Wire())
    head.Build()
    require(head.IsDone(), "Invalid hex profile")
    body = combine(BRepAlgoAPI_Fuse, [barrel], [head.Shape()])
    # The nominal thread major locates an illustrative smooth opening only.
    b, c = record["catalog"]["major"] / 2, est["recessRadius"]
    inside = turned(
        [
            (0, -1),
            (b + 0.45, -1),
            (b + 0.45, 0),
            (b, 0.45),
            (b, z - 2.4),
            (b - 0.6, z - 1.8),
            (c + 0.5, z - 1.8),
            (c, z - 1.3),
            (c, length - est["crown"]),
            (0, length - est["crown"]),
        ]
    )
    return combine(BRepAlgoAPI_Cut, [body], [inside])


def verify(shape, record):
    solid = one_solid(shape)
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(solid, box, False, False)
    x0, y0, z0, x1, y1, z1 = box.Get()
    r = record["estimates"]["barrelRadius"]
    errors = [
        abs(z0),
        abs(z1 - record["catalog"]["length"]),
        abs(z1 - record["replacement"]["depth"]),
        abs(x0 + r),
        abs(y0 + r),
        abs(x1 - r),
        abs(y1 - r),
    ]
    flats = []
    cylinders = []
    for item in elements(solid, TopAbs_FACE):
        surf = BRepAdaptor_Surface(TopoDS.Face_s(item))
        if surf.GetType() == GeomAbs_Plane:
            plane = surf.Plane()
            normal = plane.Axis().Direction()
            if abs(normal.Z()) < 1e-8:
                # Use the point nearest the axis, independent of face orientation.
                d = plane.Location().X() * normal.X() + plane.Location().Y() * normal.Y()
                flats.append((atan2(d * normal.Y(), d * normal.X()), 2 * abs(d)))
        if surf.GetType() == GeomAbs_Cylinder:
            cylinder = surf.Cylinder()
            errors.extend([abs(cylinder.Location().X()), abs(cylinder.Location().Y())])
            require(abs(cylinder.Axis().Direction().Z()) > 0.999999, "Off-axis cylinder")
            cylinders.append(2 * cylinder.Radius())
    require(len(flats) == 6, "Expected six wrench flats")
    flats.sort()
    for i, (angle, diameter) in enumerate(flats):
        errors.append(abs(diameter - record["replacement"]["acrossFlats"]))
        require(abs((flats[(i + 1) % 6][0] - angle) % (2 * pi) - pi / 3) < 1e-7, "Hex angle")
    for size in (record["catalog"]["major"], 2 * r, 2 * record["estimates"]["recessRadius"]):
        errors.append(min(abs(actual - size) for actual in cylinders))
    require(max(errors) <= EPS_MM, "Recheck cover dimensions and scale")
    mass = volume(solid)
    require(mass > 0, "Inverted or empty cover")
    return dict(volume_mm3=mass, maxNumericError_mm=max(errors), length=z1 - z0, flats=flats)


def build(out):
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise FileExistsError("Keep the original cover. Choose a new folder.")
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "cover"
        stage.mkdir()
        record = recipe()
        part = make_cover(record)
        native = verify(part, record)
        step = stage / "GP97-wheel-nut-cover-visual-reference.step"
        write_step(part, step, personal=True)
        imported = load_step(step)
        restored = verify(imported, record)
        require(abs(native["volume_mm3"] / restored["volume_mm3"] - 1) < 1e-8, "STEP volume changed")
        details = tessellate(imported, stage / "cover.bin")
        info = dict(
            recipe=record,
            source=design_id(),
            step=step.name,
            stepSha256=sha256(step.read_bytes()).hexdigest(),
            native=native,
            imported=restored,
            **details,
        )
        (stage / "cover.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf8")
        print("cover", details, restored)
        stage.rename(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
