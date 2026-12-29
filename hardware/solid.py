"""Analytic B-reps in mm. The STEP solids are not converted triangle meshes."""

from math import radians, sqrt, tan

from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
from OCP.GeomAbs import GeomAbs_Circle
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Vec
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS


def axis(z):
    return gp_Ax2(gp_Pnt(0, 0, z), gp_Dir(0, 0, 1))


def cylinder(diameter, bottom, top):
    return BRepPrimAPI_MakeCylinder(axis(bottom), diameter / 2, top - bottom).Shape()


def cone(a, b, bottom, top):
    return BRepPrimAPI_MakeCone(axis(bottom), a / 2, b / 2, top - bottom).Shape()


def boolean(op, a, b):
    tool = op(a, b)
    if not tool.IsDone() or tool.Shape().IsNull():
        raise ValueError("Solid operation failed")
    tool.SimplifyResult()
    return tool.Shape()


def union(a, b):
    return boolean(BRepAlgoAPI_Fuse, a, b)


def through(shape, bore, length):
    return boolean(BRepAlgoAPI_Cut, shape, cylinder(bore, -1, length + 1))


def hexagon(flats, z0, z1):
    """Opposing flats normal to X. Analytically exact regular hexagon."""
    a = flats / 2
    b = a / sqrt(3)
    wire = BRepBuilderAPI_MakePolygon()
    for x, y in [(a, b), (0, 2 * b), (-a, b), (-a, -b), (0, -2 * b), (a, -b)]:
        wire.Add(gp_Pnt(x, y, z0))
    wire.Close()
    face = BRepBuilderAPI_MakeFace(wire.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(0, 0, z1 - z0)).Shape()


def head(flats, bottom, top, end_diam, angle, both=False):
    prism = hexagon(flats, bottom, top)
    big = end_diam + 2 * (top - bottom) / tan(radians(angle))
    prism = boolean(BRepAlgoAPI_Common, prism, cone(big, end_diam, bottom, top))
    if both:
        prism = boolean(BRepAlgoAPI_Common, prism, cone(end_diam, big, bottom, top))
    return prism


def neck_radius(solid, diameter, radius):
    edges = TopExp_Explorer(solid, TopAbs_EDGE)
    while edges.More():
        edge = TopoDS.Edge_s(edges.Current())
        curve = BRepAdaptor_Curve(edge)
        if curve.GetType() == GeomAbs_Circle:
            circle = curve.Circle()
            if abs(circle.Location().Z()) < 1e-6 and abs(2 * circle.Radius() - diameter) < 1e-6:
                fillet = BRepFilletAPI_MakeFillet(solid)
                fillet.Add(radius, edge)
                fillet.Build()
                if not fillet.IsDone():
                    raise ValueError("Failed under-head radius")
                return fillet.Shape()
        edges.Next()
    raise ValueError("Under-head edge missing")


def screw(r):
    a = r["estimates"]
    d, k, s, b = r["diameter"], r["head"], r["flats"], r["length"]
    h, e = a["landHeight"], a["endRelief"]
    body = union(cylinder(d, -b + e, 0), cone(d - 2 * e, d, -b, -b + e))
    body = union(body, cylinder(a["bearingDiameter"], 0, h))
    body = neck_radius(body, d, r["root"])
    return union(body, head(s, h, k, a["bearingDiameter"], a["bevelDeg"]))


def nut(r):
    a = r["estimates"]
    h = r["height"]
    section = head(r["flats"], 0, h, a["endDiameter"], a["chamferDeg"], both=True)
    return through(section, r["bore"], h)


def washer(r):
    return through(cylinder(r["outside"], 0, r["height"]), r["bore"], r["height"])


def wheel_nut(r):
    a = r["estimates"]
    h, od, s = r["height"], r["outside"], r["flats"]
    small = a["seatEndDiameter"]
    hz = (od - small) / (2 * tan(radians(r["seatIncluded"] / 2)))
    z1 = hz + a["landHeight"]
    z2 = z1 + a["shoulderHeight"]
    body = union(cone(small, od, 0, hz), cylinder(od, hz, z1))
    body = union(body, cone(od, 2 * s / sqrt(3) + 0.12, z1, z2))
    body = union(body, head(s, z2, h, s - 0.6, a["topChamferDeg"]))
    return through(body, r["bore"], h)


def wheel_stud(r):
    b, d, e = r["length"], r["diameter"], r["estimates"]["endBevel"]
    shoulder = r["shoulder"]
    body = union(cone(d - 2 * e, d, -b, -b + e), cylinder(d, -b + e, -shoulder))
    body = union(body, cylinder(r["knurl"], -shoulder, 0))
    return union(body, cylinder(r["headDiameter"], 0, r["head"]))


BUILD = {"screw": screw, "nut": nut, "washer": washer, "wheelNut": wheel_nut, "wheelStud": wheel_stud}
