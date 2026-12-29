"""Measure re-imported boundary representations. No mesh bounds as CAD tests."""

from math import degrees, isclose, sqrt

from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepGProp import BRepGProp
from OCP.GeomAbs import GeomAbs_Cone, GeomAbs_Cylinder, GeomAbs_Plane, GeomAbs_Torus
from OCP.gp import gp_Pnt
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_IN, TopAbs_OUT, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

# File round-trip comparison only. This is not a manufacturing allowance.
EPS_MM = 0.0001


def elements(shape, kind):
    it = TopExp_Explorer(shape, kind)
    while it.More():
        yield it.Current()
        it.Next()


def require(test, message):
    if not test:
        raise ValueError(message)


def load_step(path):
    reader = STEPControl_Reader()
    require(reader.ReadFile(str(path)) == IFSelect_RetDone, "STEP read failed")
    require(reader.TransferRoots() == 1, "Unexpected number of STEP roots")
    return reader.OneShape()


def one_solid(shape):
    items = list(elements(shape, TopAbs_SOLID))
    require(len(items) == 1, f"Expected exactly one solid, found {len(items)}")
    solid = TopoDS.Solid_s(items[0])
    require(BRepCheck_Analyzer(shape).IsValid(), "Invalid B-rep")
    return solid


def volume(shape):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props, True, True, False)
    return props.Mass()


def inspect(shape, r):
    s = one_solid(shape)
    mass = volume(s)
    require(mass > 0, "Inverted or empty solid")
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(s, box, False, False)
    x0, y0, z0, x1, y1, z1 = box.Get()
    dimensions = {}
    delta = {}

    def length(key, actual, expected):
        require(abs(actual - expected) <= EPS_MM, f"{key} {actual} vs {expected}")
        delta[key] = abs(actual - expected)
        dimensions[key] = round(actual, 7)

    length("length", -z0, r.get("length", 0.0))
    length("aboveDatum", z1, r["height"] if "height" in r else r["head"])
    length("axisX", (x1 + x0) / 2, 0.0)
    length("axisY", (y1 + y0) / 2, 0.0)
    flats = set()
    cylinders = []
    angles = []
    radii = []
    for f in elements(s, TopAbs_FACE):
        surf = BRepAdaptor_Surface(TopoDS.Face_s(f))
        typ = surf.GetType()
        if typ == GeomAbs_Plane:
            plane = surf.Plane()
            if abs(plane.Axis().Direction().Z()) < 1e-6:
                n = plane.Axis().Direction()
                if n.X() * plane.Location().X() + n.Y() * plane.Location().Y() < 0:
                    n.Reverse()
                flats.add((round(n.X(), 6), round(n.Y(), 6), round(2 * plane.Distance(gp_Pnt(0, 0, 0)), 7)))
        elif typ == GeomAbs_Cylinder:
            cyl = surf.Cylinder()
            if abs(cyl.Axis().Direction().Z()) > 0.999999:
                require(abs(cyl.Location().X()) + abs(cyl.Location().Y()) < EPS_MM, "Off-axis cylinder")
                cylinders.append(2 * cyl.Radius())
        elif typ == GeomAbs_Cone:
            angles.append(abs(2 * degrees(surf.Cone().SemiAngle())))
        elif typ == GeomAbs_Torus:
            radii.append(surf.Torus().MinorRadius())
    if "flats" in r:
        require(len(flats) == 6, f"Expected 6 hexagonal faces, received {len(flats)}")
        expected = {
            (1.0, 0.0),
            (-1.0, 0.0),
            (0.5, 0.866025),
            (0.5, -0.866025),
            (-0.5, 0.866025),
            (-0.5, -0.866025),
        }
        require({(x, y) for x, y, _ in flats} == expected, "Wrong hex face directions")
        for j, (_, _, v) in enumerate(sorted(flats)):
            length("acrossFlats" + str(j), v, r["flats"])
        if r["kind"] != "wheelNut":
            length("acrossCorners", y1 - y0, 2 * r["flats"] / sqrt(3))
    for key in ["outside", "bore", "knurl"]:
        if key in r:
            value = r[key]
            length(key, min(cylinders, key=lambda x: abs(value - x)), value)
    if r["kind"] in ("wheelStud", "screw"):
        d = r["diameter"]
        length("shank", min(cylinders, key=lambda x: abs(d - x)), d)
        if r["kind"] == "screw":
            length("rootBlend", min(radii), r["root"])
        else:
            length("headDiameter", x1 - x0, r["headDiameter"])
    if "seatIncluded" in r:
        require(any(abs(deg - r["seatIncluded"]) < 0.0001 for deg in angles), "Seat angle mismatch")
        dimensions["seatDeg"] = round(min(angles, key=lambda a: abs(a - r["seatIncluded"])), 6)
    if "bore" in r:
        for t in [0.1, 0.5, 0.9]:
            z = t * r["height"]
            hole = BRepClass3d_SolidClassifier(s, gp_Pnt(0, 0, z), 1e-6)
            material = BRepClass3d_SolidClassifier(s, gp_Pnt(r["bore"] / 2 + 0.1, 0, z), 1e-6)
            require(hole.State() == TopAbs_OUT and material.State() == TopAbs_IN, "Bore check failed")
    return dict(
        solids=1,
        valid=True,
        volumeMm3=round(mass, 7),
        measured=dimensions,
        maxErrorMm=max(delta.values()),
        verticalFlats=len(flats),
    )


def verify_export(shape, file, record):
    original = inspect(shape, record)
    exported = load_step(file)
    report = inspect(exported, record)
    require(
        isclose(original["volumeMm3"], report["volumeMm3"], rel_tol=3e-6, abs_tol=0.001),
        "STEP volume changed",
    )
    return exported, report
