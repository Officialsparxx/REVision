"""Small, millimetre-only constructive geometry vocabulary. No mesh booleans."""

from math import acos, cos, dist, sin, tan

from cad import axis, elements, require
from OCP.Bnd import Bnd_Box
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_Transform,
)
from OCP.BRepFilletAPI import BRepFilletAPI_MakeFillet
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepPrimAPI import (
    BRepPrimAPI_MakeBox,
    BRepPrimAPI_MakeCone,
    BRepPrimAPI_MakeCylinder,
    BRepPrimAPI_MakePrism,
)
from OCP.GC import GC_MakeArcOfCircle
from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopoDS import TopoDS
from OCP.TopTools import TopTools_ListOfShape

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
ZERO = (0, 0, 0)


def step(p, d, length):
    return tuple(a + b * length for a, b in zip(p, d, strict=True))


def bounds(shape):
    bbox = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, bbox, False, False)
    return bbox.Get()


def box(x0, x1, y0, y1, z0, z1):
    require(x1 > x0 and y1 > y0 and z1 > z0, "Reversed box limits")
    return BRepPrimAPI_MakeBox(gp_Pnt(x0, y0, z0), gp_Pnt(x1, y1, z1)).Shape()


def cylinder(p, d, radius, length):
    return BRepPrimAPI_MakeCylinder(axis(p, d), radius, length).Shape()


def cone(p, d, r0, r1, length):
    return BRepPrimAPI_MakeCone(axis(p, d), r0, r1, length).Shape()


def rotate(shape, d, angle, p=ZERO):
    tr = gp_Trsf()
    tr.SetRotation(gp_Ax1(gp_Pnt(*p), gp_Dir(*d)), angle)
    return BRepBuilderAPI_Transform(shape, tr, True).Shape()


def translate(shape, xyz):
    tr = gp_Trsf()
    tr.SetTranslation(gp_Vec(*xyz))
    return BRepBuilderAPI_Transform(shape, tr, True).Shape()


def _list(items):
    shapes = TopTools_ListOfShape()
    for part in items:
        shapes.Append(part)
    return shapes


def _boolean(operation, base, tools, clean=True):
    if not tools:
        return base
    task = operation()
    task.SetArguments(_list([base]))
    task.SetTools(_list(tools))
    task.SetNonDestructive(True)
    task.SetRunParallel(False)
    task.Build()
    require(task.IsDone(), operation.__name__ + " failed")
    if clean:
        task.SimplifyResult(True, True)
    result = task.Shape()
    require(not result.IsNull(), "Null boolean result")
    return result


def fuse(base, *parts):
    return _boolean(BRepAlgoAPI_Fuse, base, parts)


def cut(base, *tools):
    return _boolean(BRepAlgoAPI_Cut, base, tools)


def common(a, b):
    return _boolean(BRepAlgoAPI_Common, a, [b], clean=False)


def section_point(d, t, a, b):
    """Coordinates for XY, XZ or YZ sketches. t is always an absolute station."""
    if d == Z:
        return (a, b, t)
    if d == Y:
        return (a, t, b)
    if d == X:
        return (t, a, b)
    raise ValueError("Section must be normal to a principal axis")


def _corner(before, node, after, blend):
    """Tangent arc for a cast outline. Local radius capped on very short segments.

    The limit leaves straight land between adjacent blends. Never use outline
    smoothing to define a hole, bearing, bolt circle or other measured radius.
    """
    a, b, c = before[:2], node[:2], after[:2]
    radius = node[2] if len(node) == 3 else blend
    if not radius:
        return (b,)
    ab, cb = dist(a, b), dist(c, b)
    require(min(ab, cb) > 1e-6, f"Repeated corner {b}")
    u = ((a[0] - b[0]) / ab, (a[1] - b[1]) / ab)
    v = ((c[0] - b[0]) / cb, (c[1] - b[1]) / cb)
    angle = acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))) / 2
    if cos(angle) < 1e-5:
        return (b,)
    length = min(radius / tan(angle), 0.46 * ab, 0.46 * cb)
    bisector = (u[0] + v[0], u[1] + v[1])
    middle = step(b, bisector, length / (2 * (1 + sin(angle))))
    return step(b, u, length), middle, step(b, v, length)


def profile(d, station, points, blend=0):
    wire = BRepBuilderAPI_MakeWire()
    corners = []
    for i, p in enumerate(points):
        triplet = _corner(points[i - 1], p, points[(i + 1) % len(points)], blend)
        corners.append([gp_Pnt(*section_point(d, station, *xy)) for xy in triplet])
    for i, corner in enumerate(corners):
        wire.Add(BRepBuilderAPI_MakeEdge(corners[i - 1][-1], corner[0]).Edge())
        if len(corner) == 3:
            arc = GC_MakeArcOfCircle(*corner).Value()
            wire.Add(BRepBuilderAPI_MakeEdge(arc).Edge())
    require(wire.IsDone(), "Open section")
    return wire.Wire()


def prism(d, start, end, points, blend=0):
    face = BRepBuilderAPI_MakeFace(profile(d, start, points, blend), True).Face()
    v = gp_Vec(*step(ZERO, d, end - start))
    return BRepPrimAPI_MakePrism(face, v).Shape()


def rect(a0, a1, b0, b1):
    require(a1 > a0 and b1 > b0, "Reversed rectangle limits")
    return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]


def loft(d, sections, blend=0, ruled=True):
    """Preserve authored vertex correspondence through each station."""
    task = BRepOffsetAPI_ThruSections(True, ruled)
    task.CheckCompatibility(False)
    if not ruled:
        # Limit the degree across the stations. A single high-order interpolant
        # can bow well beyond the crown of a multi-lobed sheet pressing.
        task.SetMaxDegree(3)
    for station, points in sections:
        task.AddWire(profile(d, station, points, blend))
    task.Build()
    require(task.IsDone(), "Section loft failed")
    return task.Shape()


def fillet_at(shape, d, t, radius):
    """Round the exposed perimeter of an end face before adding details."""
    task = BRepFilletAPI_MakeFillet(shape)
    index = d.index(1)
    for e in elements(shape, TopAbs_EDGE):
        bb = bounds(e)
        if max(abs(bb[j] - t) for j in (index, index + 3)) < 1e-5:
            task.Add(radius, TopoDS.Edge_s(e))
            # A tangent-continuous loop is propagated by the kernel.
            break
    task.Build()
    require(task.IsDone(), f"Fillet at {t} failed")
    return task.Shape()
