"""Analytic reference solids and a separate, zero-thickness mechanism at #1 firing TDC."""

import math
import re
import sys
from pathlib import Path

from OCP.BRep import BRep_Builder
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.GeomAbs import GeomAbs_Circle, GeomAbs_Cylinder, GeomAbs_Line, GeomAbs_Plane
from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Lin, gp_Pnt
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_SOLID
from OCP.TopoDS import TopoDS, TopoDS_Compound

# The standalone CAD checker uses the same functions as hardware/verify.py.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "hardware"))
from verify import EPS_MM, elements, load_step, require, volume

Y = (0, 1, 0)
ORIGIN = (0, 0, 0)


def compound(items):
    builder = BRep_Builder()
    result = TopoDS_Compound()
    builder.MakeCompound(result)
    for item in items:
        builder.Add(result, item)
    return result


def axis(point, direction):
    return gp_Ax2(gp_Pnt(*point), gp_Dir(*direction))


def mechanism(data):
    """Edges only. Rod big-end planes use the corresponding cylinder stations."""
    d = data["dimensions"]
    cylinders = data["cylinders"]
    lines = [(ORIGIN, (0, cylinders[-1]["station"], 0))]
    circles = []
    r = d["stroke"] / 2
    for row in cylinders:
        x, _, z = row["normal"]
        y = row["station"]
        phi = math.radians(-row["fireDeg"])
        a, b = r * math.cos(phi), r * math.sin(phi)
        pin_distance = a + math.sqrt(d["rod"] ** 2 - b**2)
        big = (a * x + b * z, y, a * z - b * x)
        pin = (pin_distance * x, y, pin_distance * z)
        lines.extend([((0, y, 0), big), (big, pin), ((0, y, 0), row["deckCenter"])])
        circles.extend([(big, d["journal"] / 2), (pin, d["wrist"] / 2)])
    return lines, circles


def wire_model(lines, circles):
    edges = [BRepBuilderAPI_MakeEdge(gp_Pnt(*a), gp_Pnt(*b)).Edge() for a, b in lines]
    edges.extend(BRepBuilderAPI_MakeEdge(gp_Circ(axis(p, Y), r)).Edge() for p, r in circles)
    return compound(edges)


def round_trip(path, shape, inspect, *, description="LS1 reference"):
    """Reopen a path-free metric STEP and apply the same checks as on native geometry."""
    native = inspect(shape)
    writer = STEPControl_Writer()
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    require(writer.Transfer(shape, STEPControl_AsIs) == IFSelect_RetDone, "STEP transfer failed")
    require(writer.Write(str(path)) == IFSelect_RetDone, "STEP write failed")
    raw = path.read_bytes()
    header, separator, body = raw.partition(b"DATA;")
    require(re.fullmatch(r"[a-zA-Z0-9 .-]+", description), "Invalid STEP description")
    name = (f"FILE_NAME('{path.name}','2026-12-31T00:00:00',('REVision'),"
            f"('REVision'),'OCCT','{description}','');")
    header, count = re.subn(rb"FILE_NAME\(.*?\);", name.encode("ascii"), header, flags=re.S)
    require(separator and count == 1, "Unexpected STEP header")
    require(b"SI_UNIT(.MILLI.,.METRE.)" in body.replace(b" ", b""), "Expected millimetres")
    path.write_bytes(header + separator + body)
    return {"native": native, "reopened": inspect(load_step(path))}


def verify_solids(shape, specs):
    """Match by measured cap centers, never by assumed STEP entity order."""
    require(BRepCheck_Analyzer(shape).IsValid(), "Invalid shape")
    remaining = list(specs)
    total = 0
    max_error = 0
    for solid in elements(shape, TopAbs_SOLID):
        caps, barrels = [], []
        for face in elements(solid, TopAbs_FACE):
            surface = BRepAdaptor_Surface(TopoDS.Face_s(face))
            if surface.GetType() == GeomAbs_Plane:
                props = GProp_GProps()
                BRepGProp.SurfaceProperties_s(face, props)
                caps.append(props.CentreOfMass().Coord())
            else:
                require(surface.GetType() == GeomAbs_Cylinder, "Expected an analytic cylinder")
                barrels.append(surface.Cylinder())
        require(len(caps) == 2 and remaining, "Unexpected solid count or cap count")
        # Match nearest cap and then verify the other end and all diameters independently.
        index = min(range(len(remaining)), key=lambda i: min(math.dist(c, remaining[i][0]) for c in caps))
        start, end, diameters = remaining.pop(index)
        caps.sort(key=lambda c: math.dist(c, start))
        errors = [math.dist(caps[0], start), math.dist(caps[1], end)]
        require(len(barrels) == len(diameters), "Unexpected number of cylindrical faces")
        for cylinder, diameter in zip(sorted(barrels, key=lambda c: c.Radius()), diameters, strict=True):
            errors.append(abs(2 * cylinder.Radius() - diameter))
            line = gp_Lin(cylinder.Axis())
            errors.extend(line.Distance(gp_Pnt(*point)) for point in (start, end))
        max_error = max(max_error, *errors)
        require(max_error < EPS_MM, f"Axis, diameter or position changed by {max_error} mm")
        area = math.pi / 4 * (diameters[-1] ** 2 - sum(d**2 for d in diameters[:-1]))
        actual = volume(solid)
        require(math.isclose(actual, area * math.dist(start, end), rel_tol=1e-8), "Unexpected volume")
        total += actual
    require(not remaining, "Missing solid")
    return {"solids": len(specs), "volumeMM3": total, "maxErrorMM": max_error}


def verify_wire(shape, expected):
    require(BRepCheck_Analyzer(shape).IsValid(), "Invalid curve set")
    lines, circles = map(list, expected)
    errors = []
    for edge in elements(shape, TopAbs_EDGE):
        curve = BRepAdaptor_Curve(TopoDS.Edge_s(edge))
        if curve.GetType() == GeomAbs_Circle:
            c = curve.Circle()
            p = c.Location().Coord()
            require(abs(c.Axis().Direction().Y()) > 1 - 1e-10 and curve.IsClosed(), "Wrong pin plane")
            center, radius = min(circles, key=lambda item: math.dist(item[0], p))
            circles.remove((center, radius))
            errors.extend((math.dist(center, p), abs(radius - c.Radius())))
        else:
            require(curve.GetType() == GeomAbs_Line, "Unexpected reference curve")
            a, b = (curve.Value(t).Coord() for t in (curve.FirstParameter(), curve.LastParameter()))

            def residual(pair):
                p, q = pair
                return min(max(math.dist(a, p), math.dist(b, q)), max(math.dist(a, q), math.dist(b, p)))

            match = min(lines, key=residual)
            errors.append(residual(match))
            lines.remove(match)
    require(not lines and not circles and max(errors) < EPS_MM, "Curve round trip failed")
    return {"edges": len(expected[0]) + len(expected[1]), "maxErrorMM": max(errors)}


def export_references(data, folder):
    d = data["dimensions"]
    report = {}
    specs = [(c["strokeBase"], c["deckCenter"], [d["bore"]]) for c in data["cylinders"]]
    sweeps = compound(
        BRepPrimAPI_MakeCylinder(axis(c["strokeBase"], c["normal"]), d["bore"] / 2, d["stroke"]).Shape()
        for c in data["cylinders"]
    )
    name = "LS1-displacement-reference.step"
    report[name] = round_trip(folder / name, sweeps, lambda shape: verify_solids(shape, specs))
    wire = mechanism(data)
    name = "LS1-axes-TDC-reference.step"
    report[name] = round_trip(folder / name, wire_model(*wire), lambda shape: verify_wire(shape, wire))
    for part, info in data["independentParts"].items():
        size = info["mm"]
        outer, inner, h = size["outside"], size["inside"], size["thickness"]
        blank = BRepPrimAPI_MakeCylinder(axis(ORIGIN, Y), outer / 2, h).Shape()
        tool = BRepPrimAPI_MakeCylinder(axis((0, -1, 0), Y), inner / 2, h + 2).Shape()
        annulus = BRepAlgoAPI_Cut(blank, tool).Shape()
        spec = [(ORIGIN, (0, h, 0), [inner, outer])]
        name = f"LS1-{part}-envelope.step"
        report[name] = round_trip(folder / name, annulus, lambda shape: verify_solids(shape, spec))
    return report
