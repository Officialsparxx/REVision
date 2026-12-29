"""Turn a local REVision plate JSON into an analytic, checked STEP solid."""

import argparse
import json
from math import cos, hypot, isclose, isfinite, pi, radians, sin
from pathlib import Path
from tempfile import TemporaryDirectory

from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.GeomAbs import GeomAbs_Cylinder
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.TopAbs import TopAbs_FACE
from OCP.TopoDS import TopoDS
from solid import boolean, cylinder
from verify import EPS_MM, elements, load_step, one_solid, require, volume

from build import write_step

DIMENSIONS = {"width", "depth", "thickness", "bore", "pcd", "holeDiameter", "phase", "holes"}


def profile(part):
    """Independent input checks before passing any coordinates to the CAD kernel."""
    require(
        isinstance(part, dict) and set(part) == DIMENSIONS | {"format", "kind", "units", "shape"},
        "Use Save part JSON in Parts layout.",
    )
    require(
        part["format"] == "revision-plate/1" and part["units"] == "mm" and part["kind"] == "plate",
        "Expected a REVision plate in mm.",
    )
    require(
        all(
            type(part[k]) in (float, int) and abs(part[k]) <= 10000 and isfinite(part[k]) for k in DIMENSIONS
        ),
        "Invalid plate dimension",
    )
    w, d, h = part["width"], part["depth"], part["thickness"]
    n, pcd, dia, phase = part["holes"], part["pcd"], part["holeDiameter"], part["phase"]
    round_plate = part["shape"] == "round"
    require((round_plate and d == w) or part["shape"] == "rectangle", "Invalid outline")
    require(min(w, d, h) >= 0.01, "Invalid stock dimensions")
    require(type(n) is int and 0 <= n <= 32, "Invalid pattern count")
    require(
        (min(dia, pcd) >= 0.01 and abs(phase) <= 360) if n else dia == pcd == phase == 0,
        "Invalid hole pattern",
    )
    require(part["bore"] == 0 or part["bore"] >= 0.01, "Invalid bore")
    cuts = [(0, 0, part["bore"] / 2)] if part["bore"] else []
    for i in range(n):
        angle = radians(phase + i * 360 / n)
        cuts.append((pcd * cos(angle) / 2, pcd * sin(angle) / 2, dia / 2))
    for i, (x, y, r) in enumerate(cuts):
        edge = w / 2 - hypot(x, y) if round_plate else min(w / 2 - abs(x), d / 2 - abs(y))
        require(edge - r >= 0.01, "Cut approaches the outside edge")
        for u, v, radius in cuts[:i]:
            require(hypot(x - u, y - v) - (r + radius) >= 0.01, "Cuts overlap or approach one another")
    return cuts


def design(part):
    cuts = profile(part)
    w, d, h = part["width"], part["depth"], part["thickness"]
    if part["shape"] == "round":
        solid = cylinder(w, 0, h)
    else:
        solid = BRepPrimAPI_MakeBox(gp_Pnt(-w / 2, -d / 2, 0), w, d, h).Shape()
    for x, y, radius in cuts:
        axis = gp_Ax2(gp_Pnt(x, y, -1), gp_Dir(0, 0, 1))
        tool = BRepPrimAPI_MakeCylinder(axis, radius, h + 2).Shape()
        solid = boolean(BRepAlgoAPI_Cut, solid, tool)
    return one_solid(solid)


def verify_plate(shape, part):
    cuts = profile(part)
    w, d, h = part["width"], part["depth"], part["thickness"]
    solid = one_solid(shape)
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(solid, box, False, False)
    expected = (-w / 2, -d / 2, 0, w / 2, d / 2, h)
    require(all(abs(a - b) < EPS_MM for a, b in zip(box.Get(), expected)), "Plate extents or datum changed")
    area = pi * (w / 2) ** 2 if part["shape"] == "round" else w * d
    nominal = h * (area - sum(pi * r * r for _, _, r in cuts))
    require(isclose(volume(solid), nominal, rel_tol=1e-7, abs_tol=1e-8), "Unexpected plate volume")
    remaining = cuts.copy()
    if part["shape"] == "round":
        remaining.append((0, 0, w / 2))
    for face in elements(solid, TopAbs_FACE):
        surface = BRepAdaptor_Surface(TopoDS.Face_s(face))
        if surface.GetType() != GeomAbs_Cylinder:
            continue
        wall = surface.Cylinder()
        require(abs(wall.Axis().Direction().Z()) > 0.999999, "A hole is tilted")
        observed = (wall.Location().X(), wall.Location().Y(), wall.Radius())
        match = next((p for p in remaining if all(abs(a - b) < EPS_MM for a, b in zip(p, observed))), None)
        require(match is not None, "Unexpected cylindrical wall or hole position")
        remaining.remove(match)
    require(not remaining, "Missing cylindrical feature")
    return nominal


def export_plate(part, output):
    body = design(part)
    verify_plate(body, part)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "plate.step"
        write_step(body, path, personal=True)
        nominal = verify_plate(load_step(path), part)
        raw = path.read_bytes()
        require(b"SI_UNIT(.MILLI.,.METRE.)" in raw, "STEP millimetres were not retained")
        with output.open("xb") as dest:
            dest.write(raw)
    return nominal


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", type=Path)
    parser.add_argument("output", type=Path, help="New STEP file. Existing files are preserved.")
    args = parser.parse_args()
    require(args.design.stat().st_size <= 12000, "Choose a part JSON, not a full layout")
    result = export_plate(json.loads(args.design.read_bytes()), args.output)
    print(f"Verified one local solid, units mm, nominal volume {result:.8g} mm³. Physical fit unverified.")
