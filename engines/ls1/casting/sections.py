"""Dimensioned inspection sections cut directly from the checked engine solids.

The display paths are chordal traces of planar face boundaries. Section area
is cross-checked against the analytic B-rep. The CAD assembly is unchanged.
"""

from dataclasses import dataclass
from math import dist

from cad import elements, require
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.BRepGProp import BRepGProp
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
from OCP.GProp import GProp_GProps
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_WIRE
from OCP.TopoDS import TopoDS

from . import datums as d
from . import mount, pan
from .exchange import NAME, check_recipes, digest, read_json, reopen_step, write_json
from .kernel import X, Y, Z, common
from .measure import dot
from .points import landmarks

CHORD = 0.025


@dataclass(frozen=True)
class Plane:
    key: str
    title: str
    at: tuple
    normal: tuple
    right: tuple
    up: tuple
    note: str
    include: tuple = ()

    def project(self, p):
        return dot(p, self.right), -dot(p, self.up)


OUT = d.pad_normal(1)
TANGENT = (-OUT[2], 0, OUT[0])

SECTIONS = (
    Plane(
        "longitudinal",
        "Crank and cam centerlines",
        (0, 0, 0),
        X,
        Y,
        Z,
        "Longitudinal cut on X = 0 mm. Front to the left.",
    ),
    Plane(
        "cylinder",
        "Cylinder 3 and isolators",
        (0, d.PITCH, 0),
        Y,
        X,
        Z,
        "Transverse cut at cylinder 3. Viewed from the accessory end.",
    ),
    Plane(
        "bearing",
        "Thrust main and mount feet",
        (0, d.MAINS[2], 0),
        Y,
        X,
        Z,
        "Transverse cut at the middle main. Viewed from the accessory end.",
    ),
    Plane(
        "deck",
        "Right-hand deck",
        d.deck_point(-1, 0, 0, d.DECK - 3),
        d.bank(-1),
        Y,
        (-1 / d.R2, 0, -1 / d.R2),
        "Parallel to the right deck, 3 mm below the nominal deck plane. Exhaust edge up.",
    ),
    Plane(
        "bell",
        "Housing at engine",
        (0, d.REAR + 5, 0),
        Y,
        X,
        Z,
        "5 mm inside the front lip. Viewed from the engine.",
        ("housing",),
    ),
    Plane(
        "gearbox",
        "Housing at T56",
        (0, d.REAR + d.BELL_DEPTH - 6, 0),
        Y,
        (-1, 0, 0),
        Z,
        "6 mm behind the gearbox face. Viewed from aft.",
        ("housing",),
    ),
    Plane(
        "filter",
        "Sump and filter pad",
        (0, pan.FILTER[1], 0),
        Y,
        X,
        Z,
        "Transverse cut on the filter axis. Viewed from the accessory end.",
        ("pan", "union", "baffle"),
    ),
    Plane(
        "rail",
        "Oil pan rail",
        (0, 0, d.RAIL - 3),
        Z,
        Y,
        X,
        "3 mm below the rail from underneath. Front at left. Four cover holes included.",
        ("pan",),
    ),
    Plane(
        "pad",
        "Mount bolt pattern",
        d.pad_point(1, outward=1),
        OUT,
        Y,
        TANGENT,
        "1 mm inside the left pressing, looking toward the block. Pattern estimated.",
        ("lh-pressing",),
    ),
    Plane(
        "eye",
        "Mount through-eye",
        d.pad_point(1),
        Y,
        OUT,
        TANGENT,
        "Left isolator, unloaded. View along the sleeve from the accessory end.",
        ("lh-pressing", "lh-shell", "lh-rubber", "lh-sleeve"),
    ),
)


def wire_points(wire, plane):
    trace = BRepTools_WireExplorer(wire)
    points = []
    max_gap = 0
    while trace.More():
        edge = trace.Current()
        curve = BRepAdaptor_Curve(edge)
        sampler = GCPnts_QuasiUniformDeflection(curve, CHORD)
        require(sampler.IsDone(), "Section sampling failed")
        pts = [plane.project(sampler.Value(i).Coord()) for i in range(1, sampler.NbPoints() + 1)]
        if edge.Orientation() == TopAbs_REVERSED:
            pts.reverse()
        if points:
            max_gap = max(max_gap, dist(points[-1], pts[0]))
            points.extend(pts[1:])
        else:
            points.extend(pts)
        trace.Next()
    require(len(points) >= 3, "Insufficient section points")
    max_gap = max(max_gap, dist(points[0], points[-1]))
    require(max_gap <= 0.001, f"Open loop, {max_gap:g} mm gap")
    area = sum(a * d - b * c for (a, b), (c, d) in zip(points, points[1:])) / 2
    return points[:-1], area, max_gap


def cut_faces(solid, tool, plane):
    cut = common(solid, tool)
    paths = []
    exact, poly, maxgap = 0.0, 0.0, 0.0
    for face in elements(cut, TopAbs_FACE):
        props = GProp_GProps()
        BRepGProp.SurfaceProperties_s(face, props, 1e-8)
        exact += abs(props.Mass())
        polygon_area = 0
        for item in elements(face, TopAbs_WIRE):
            pts, signed, gap = wire_points(TopoDS.Wire_s(item), plane)
            polygon_area += signed
            paths.append("M" + "L".join(f"{a:.4f} {b:.4f}" for a, b in pts) + "Z")
            maxgap = max(maxgap, gap)
        poly += abs(polygon_area)
    if not paths:
        return None
    return {
        "path": "".join(paths),
        "closedContours": len(paths),
        "areaMM2": exact,
        "traceMM2": poly,
        "maxJoinErrorMM": maxgap,
    }


def trace(placed, plane):
    level = gp_Pln(gp_Pnt(*plane.at), gp_Dir(*plane.normal))
    tool = BRepBuilderAPI_MakeFace(level, -1100, 1100, -1100, 1100).Face()
    parts = {}
    for name, body in placed.items():
        if plane.include and name not in plane.include:
            continue
        result = cut_faces(body, tool, plane)
        if result:
            parts[name] = result
    require(parts, f"No bodies at {plane.key}")
    exact = sum(a["areaMM2"] for a in parts.values())
    abs_error = sum(abs(a["areaMM2"] - a["traceMM2"]) for a in parts.values())
    print(
        f"{plane.title}   {len(parts)} pieces, {exact:.2f} mm², absolute area difference {abs_error:.2f} mm²",
        flush=True,
    )
    require(abs_error / exact < 0.005, "Section boundaries and area disagree")

    def projected(p):
        return plane.project(p)

    refs = {
        "faces": [d.FRONT, d.REAR, d.REAR + d.BELL_DEPTH],
        "sump": d.SUMP,
        "rail": d.RAIL,
        "floor": d.FLOOR,
        "cam": d.CAM,
        "bore": d.BORE,
        "pitch": d.PITCH,
        "deck": d.DECK,
        "main": d.MAIN_BORE,
        "stagger": d.STAGGER,
        "front": [projected((x, 0, z)) for x, z in d.REAR_BOLTS + d.PAN_EARS],
        "gear": [projected((x, 0, z)) for x, z in d.GEAR_BOLTS],
        "dowels": [projected((x, 0, z)) for x, z in d.DOWELS],
        "pins": [projected((x, 0, z)) for x, z in d.GEAR_PINS],
        "filter": [*pan.FILTER, pan.FILTER_FACE],
        "threads": [pan.PAN_THREAD, pan.FILTER_THREAD],
    }
    if plane.key == "rail":
        refs["bolts"] = [projected((*xy, 0)) for xy in d.RAIL_HOLES + d.COVER_FRONT + d.COVER_REAR]
        refs["ports"] = [projected((*xy, 0)) for xy in d.TRANSFER]
        refs["blank"] = projected((*d.RAIL_BLANK, 0))
    elif plane.key == "pad":
        refs["pad"] = [projected(d.pad_point(1, dy, dz)) for dy, dz in d.MOUNT_HOLES]
    elif plane.key == "eye":
        refs["eye"] = projected(d.pad_point(1, 0, mount.AXIS[1], mount.AXIS[0]))
        refs["base"] = projected(d.pad_point(1))
        refs["id"] = 2 * mount.EYE_R
    return {
        "id": plane.key,
        "title": plane.title,
        "atMM": plane.at,
        "references": refs,
        "normal": plane.normal,
        "right": plane.right,
        "up": plane.up,
        "note": plane.note,
        "chordMM": CHORD,
        "totalMM2": exact,
        "absoluteAreaErrorMM2": abs_error,
        "pieces": parts,
    }


def export(base):
    check_recipes(base)
    step = base / (NAME + ".step")
    info = read_json(base / "step-checks.json")
    require(info["sha256"] == digest(step), "STEP file changed")
    placed, _ = reopen_step(step)
    data = {"sha256": info["sha256"], "sections": [trace(placed, p) for p in SECTIONS], "points": landmarks()}
    write_json(base / "sections.json", data)
