"""Analytic visual reference sections, using hardware/requirements.txt in the CAD environment."""

import argparse
import json
import struct
import sys
from hashlib import sha256
from math import cos, hypot, pi, sin
from pathlib import Path
from tempfile import TemporaryDirectory

from OCP.Bnd import Bnd_Box
from OCP.BRep import BRep_Tool
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
from OCP.BRepLib import BRepLib_ToolTriangulatedShape
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism, BRepPrimAPI_MakeRevol
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt, gp_Vec
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.TopTools import TopTools_ListOfShape

from .rotor_specs import design_id, recipe

# Use the project's existing STEP writer and independent solid checks.
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "hardware"))
from verify import EPS_MM, elements, load_step, one_solid, require, volume  # noqa: E402

from build import write_step  # noqa: E402


def face(points):
    poly = BRepBuilderAPI_MakePolygon()
    for p in points:
        poly.Add(gp_Pnt(*p))
    poly.Close()
    return BRepBuilderAPI_MakeFace(poly.Wire()).Face()


def turned(section):
    outline = face([(r, 0, z) for r, z in section])
    return BRepPrimAPI_MakeRevol(outline, gp_Ax1(gp_Pnt(), gp_Dir(0, 0, 1))).Shape()


def combine(operation, objects, tools):
    job = operation()
    for setter, shapes in ((job.SetArguments, objects), (job.SetTools, tools)):
        batch = TopTools_ListOfShape()
        for item in shapes:
            batch.Append(item)
        setter(batch)
    job.SetRunParallel(False)
    job.Build()
    require(job.IsDone() and not job.Shape().IsNull(), "Rotor solid operation failed")
    job.SimplifyResult()
    return one_solid(job.Shape())


def hole_centers(ref):
    for i in range(ref["count"]):
        a = 2 * pi * i / ref["count"]
        yield ref["circle"] / 2 * sin(a), ref["circle"] / 2 * cos(a)


def make_rotor(record):
    service, ref, est = (record[k] for k in ("service", "replacement", "estimates"))
    r, t = service["diameter"] / 2, service["thickness"]
    back = -ref["height"]
    front = back + t
    bore, web, neck = ref["bore"] / 2, est["web"], est["neck"]
    lip, count = est["edgeBreak"], est["vanes"]
    # All undimensioned contour transitions, wall gauge and chamfers are estimates.
    inner = neck - est["wall"]
    brim = front - est["plateRatio"] * t if count else back
    section = [
        (bore, 0),
        (neck - 3, 0),
        (neck - 1, -2),
        (neck - 1, front + 2),
        (neck + 1, front),
        (r - lip, front),
        (r, front - lip),
        (r, brim + lip),
        (r - lip, brim),
        (inner + 1, brim),
        (inner, brim + 1),
        (inner, -web - 2),
        (inner - 2, -web),
        (bore, -web),
    ]
    solid = turned(section)
    if count:
        edge = back + est["plateRatio"] * t
        ring = turned(
            [
                (neck, back + lip),
                (neck + lip, back),
                (r - lip, back),
                (r, back + lip),
                (r, edge - lip),
                (r - lip, edge),
                (neck + lip, edge),
                (neck, edge - lip),
            ]
        )
        vanes = []
        for i in range(count):
            a = (i + 0.5) * 2 * pi / count
            w = est["vaneWidth"] / 2
            base = face(
                [
                    (x * cos(a) - y * sin(a), x * sin(a) + y * cos(a), edge)
                    for x, y in [(neck + 2, -w), (r - 2, -w), (r - 2, w), (neck + 2, w)]
                ]
            )
            vanes.append(BRepPrimAPI_MakePrism(base, gp_Vec(0, 0, brim - edge)).Shape())
        solid = combine(BRepAlgoAPI_Fuse, [solid, ring], vanes)
    cutters = [
        BRepPrimAPI_MakeCylinder(
            gp_Ax2(gp_Pnt(x, y, -web - 1), gp_Dir(0, 0, 1)), ref["hole"] / 2, web + 2
        ).Shape()
        for x, y in hole_centers(ref)
    ]
    return combine(BRepAlgoAPI_Cut, [solid], cutters)


def verify(shape, record):
    """Measure analytic faces, hole axes, disc thickness, unit scale and axial datum."""
    solid = one_solid(shape)
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(solid, box, False, False)
    x0, y0, z0, x1, y1, z1 = box.Get()
    service, ref = record["service"], record["replacement"]
    diam = service["diameter"]
    hole_axes, planes, cylinders = [], [], []
    for item in elements(solid, TopAbs_FACE):
        surf = BRepAdaptor_Surface(TopoDS.Face_s(item))
        if surf.GetType() == GeomAbs_Plane:
            plane = surf.Plane()
            if abs(plane.Axis().Direction().Z()) > 0.999999:
                planes.append(plane.Location().Z())
        if surf.GetType() == GeomAbs_Cylinder:
            cyl = surf.Cylinder()
            if abs(cyl.Axis().Direction().Z()) < 0.999999:
                continue
            x, y = cyl.Location().X(), cyl.Location().Y()
            if hypot(x, y) <= EPS_MM:
                cylinders.append(2 * cyl.Radius())
            else:
                hole_axes.append((x, y, 2 * cyl.Radius()))
    require(len(hole_axes) == ref["count"], "Incorrect through-hole count")
    errors = [
        abs(x1 - x0 - diam),
        abs(y1 - y0 - diam),
        abs(x1 + x0),
        abs(y1 + y0),
        abs(z0 + ref["height"]),
        abs(z1),
    ]
    for xy in hole_centers(ref):
        errors.append(min(hypot(u - xy[0], v - xy[1], size - ref["hole"]) for u, v, size in hole_axes))
    for z in (-ref["height"], -ref["height"] + service["thickness"], 0):
        errors.append(min(abs(actual - z) for actual in planes))
    for diameter in (diam, ref["bore"]):
        errors.append(min(abs(actual - diameter) for actual in cylinders))
    require(max(errors) <= EPS_MM, "Recheck rotor dimensions, face locations or scale")
    mass = volume(solid)
    require(mass > 0, "Inverted or empty rotor")
    return dict(volume_mm3=mass, maxNumericError_mm=max(errors), holes=sorted(hole_axes))


def tessellate(shape, path):
    """Tessellate the actual re-imported B-rep. Keep the kernel's double precision."""
    mesh = BRepMesh_IncrementalMesh(shape, 0.018, False, 0.08, False)
    require(mesh.IsDone(), "Rotor tessellation failed")
    points, normals, faces = bytearray(), bytearray(), bytearray()
    for item in elements(shape, TopAbs_FACE):
        surface = TopoDS.Face_s(item)
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(surface, loc)
        require(tri is not None, "Tessellation omitted a face")
        trans = loc.Transformation()
        BRepLib_ToolTriangulatedShape.ComputeNormals_s(surface, tri)
        reversed_face = surface.Orientation() == TopAbs_REVERSED
        base = len(points) // 24 - 1
        for i in range(1, tri.NbNodes() + 1):
            p = tri.Node(i).Transformed(trans)
            n = tri.Normal(i).Transformed(trans)
            if reversed_face:
                n.Reverse()
            points.extend(struct.pack("<3d", *p.Coord()))
            normals.extend(struct.pack("<3d", *n.Coord()))
        for i in range(1, tri.NbTriangles() + 1):
            a, b, c = tri.Triangle(i).Get()
            if reversed_face:
                b, c = c, b
            faces.extend(struct.pack("<3I", base + a, base + b, base + c))
    data = points + normals + faces
    path.write_bytes(data)
    return dict(vertices=len(points) // 24, triangles=len(faces) // 12, meshSha256=sha256(data).hexdigest())


def build(out):
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise FileExistsError("Preserve existing CAD. Choose a new folder.")
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "rotors"
        stage.mkdir()
        for key in ("front", "rear"):
            record = recipe(key)
            part = make_rotor(record)
            native = verify(part, record)
            path = stage / f"GP97-{key}-rotor-visual-reference.step"
            write_step(part, path, personal=True)
            imported = load_step(path)
            restored = verify(imported, record)
            require(abs(native["volume_mm3"] / restored["volume_mm3"] - 1) < 1e-8, "STEP volume changed")
            details = tessellate(imported, stage / f"{key}.bin")
            data = dict(
                recipe=record,
                source=design_id(key),
                step=path.name,
                stepSha256=sha256(path.read_bytes()).hexdigest(),
                native=native,
                imported=restored,
                **details,
            )
            (stage / f"{key}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
            print(key, details, restored["maxNumericError_mm"])
        stage.rename(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
