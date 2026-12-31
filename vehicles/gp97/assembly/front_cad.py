"""Reversible B-rep studies of the two front hub interfaces in millimetres.

The repeated stud and mounting bolt use their bearing faces as local datums.
The other solids use Z=0 at the rotor seat. Keep the earlier rotor STEP intact.
"""

import argparse
import json
from hashlib import sha256
from math import acos, atan2, cos, hypot, pi, sin, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory

from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_Transform,
)
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
from OCP.GC import GC_MakeArcOfCircle
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.gp import gp_Ax1, gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.TopAbs import TopAbs_FACE
from OCP.TopoDS import TopoDS

from ..review.rotors import (
    EPS_MM,
    combine,
    elements,
    face,
    load_step,
    one_solid,
    require,
    tessellate,
    turned,
    volume,
    write_step,
)
from .front_specs import design_id, hub_bolt_spec, mounts, placement, recipe, stud_recipe, studs

# The review rotor module adds the hardware library to the search path.
# Import its smooth-stud generator only after that initialization.
from solid import wheel_stud  # isort: skip

ROTOR = "6c06d6fa0ca066d17d04594144e9ec94451b1458163a76a27109c4aac0cfc393"


def cylinder(x, y, r, start, end):
    axis = gp_Ax2(gp_Pnt(x, y, start), gp_Dir(0, 0, 1))
    return BRepPrimAPI_MakeCylinder(axis, r, end - start).Shape()


def make_flange(record):
    d, a = record["catalog"], record["estimates"]
    wheel, brake, outer = d["wheelPilot"] / 2, d["brakePilot"] / 2, d["flange"] / 2
    front, rear, step = a["pilotEnd"], -a["web"], a["brakeLand"]
    pocket, bore, seat = a["recess"] / 2, a["centerBore"] / 2, a["shaftSeat"]
    # The spline and bearing interfaces are blank envelopes. Showing a generic
    # tooth count or interference on an assumed contour would imply false fit.
    part = turned(
        [
            (bore, a["neckEnd"]),
            (a["neckRadius"] - 1, a["neckEnd"]),
            (a["neckRadius"], a["neckEnd"] + 1),
            (a["neckRadius"], rear - 2),
            (a["neckRadius"] + 2, rear),
            (outer - 1, rear),
            (outer, rear + 1),
            (outer, -0.6),
            (outer - 0.6, 0),
            (brake, 0),
            (brake, step),
            (wheel, step),
            (wheel, front - 0.75),
            (wheel - 0.75, front),
            (pocket + 0.75, front),
            (pocket, front - 0.75),
            (pocket, seat),
            (bore + 0.7, seat),
            (bore, seat - 0.7),
        ]
    )
    hole = (record["replacement"]["knurl"] + a["knurlRelief"]) / 2
    return combine(BRepAlgoAPI_Cut, [part], [cylinder(x, y, hole, rear - 1, 1) for x, y in studs(record)])


def plate_wire(record, plane):
    """External common tangents between a circular cheek and three rounded ears."""
    a = record["estimates"]
    boss, ear = a["cheekRadius"], a["earRadius"]
    circle = record["catalog"]["knuckleCircle"] / 2
    angles = sorted(atan2(y, x) for x, y in mounts(record))
    half = acos((boss - ear) / circle)

    def point(theta, direction=None):
        if direction is None:
            return gp_Pnt(boss * cos(theta), boss * sin(theta), plane)
        return gp_Pnt(
            circle * cos(theta) + ear * cos(direction), circle * sin(theta) + ear * sin(direction), plane
        )

    wire = BRepBuilderAPI_MakeWire()
    for angle, after in zip(angles, angles[1:] + [angles[0] + 2 * pi], strict=True):
        lo, hi, stop = angle - half, angle + half, after - half
        require(stop > hi, "Hub ear arcs overlap")
        start, end = point(angle, lo), point(angle, hi)
        wire.Add(BRepBuilderAPI_MakeEdge(point(lo), start).Edge())
        wire.Add(BRepBuilderAPI_MakeEdge(GC_MakeArcOfCircle(start, point(angle, angle), end).Value()).Edge())
        wire.Add(BRepBuilderAPI_MakeEdge(end, point(hi)).Edge())
        arc = GC_MakeArcOfCircle(point(hi), point((hi + stop) / 2), point(stop)).Value()
        wire.Add(BRepBuilderAPI_MakeEdge(arc).Edge())
    require(wire.IsDone() and wire.Wire().Closed(), "Carrier outline")
    return wire.Wire()


def make_carrier(record):
    d, a = record["catalog"], record["estimates"]
    plane, r = -d["offset"], d["hubPilot"] / 2
    back = plane - a["pilotTail"]
    inside, outer = a["neckRadius"] + 0.55, a["outerRace"]
    shell = turned(
        [
            (inside, back),
            (r - 1.5, back),
            (r, back + 1.5),
            (r, plane),
            (outer, plane),
            (outer, a["sealPlane"] - 1),
            (outer - 1, a["sealPlane"]),
            (inside + 1, a["sealPlane"]),
            (inside, a["sealPlane"] - 1),
        ]
    )
    section = BRepBuilderAPI_MakeFace(plate_wire(record, plane)).Face()
    pressing = BRepPrimAPI_MakePrism(section, gp_Vec(0, 0, a["carrierGauge"])).Shape()
    opening = cylinder(0, 0, inside + 2, plane - 1, plane + a["carrierGauge"] + 1)
    plate = combine(BRepAlgoAPI_Cut, [pressing], [opening])
    body = combine(BRepAlgoAPI_Fuse, [shell], [plate])
    holes = [
        cylinder(x, y, record["service"]["bolts"]["diameter"] / 2, plane - 1, plane + a["carrierGauge"] + 1)
        for x, y in mounts(record)
    ]
    return combine(BRepAlgoAPI_Cut, [body], holes)


def make_bolt(record):
    """Smooth major diameter matching the hardware library. No tapped-thread fit."""
    spec = hub_bolt_spec(record)
    profile = spec["profile"]
    base = spec["headBase"]
    shank = turned([(0, profile[0][0]), *((r, z) for z, r in profile), (0, base)])
    reach = spec["flat"] / sqrt(3)
    hexagon = face([(reach * cos(i * pi / 3), reach * sin(i * pi / 3), base - 1) for i in range(6)])
    head = BRepPrimAPI_MakePrism(hexagon, gp_Vec(0, 0, spec["headHeight"] - base + 1)).Shape()
    return combine(BRepAlgoAPI_Fuse, [shank], [head])


def make_nut(record):
    data = record["service"]["shaftNut"]
    flat = record["replacement"]["acrossFlats"]
    a = record["estimates"]
    base, ring = a["shaftSeat"], data["flange"] / 2
    level = base + a["nutFlangeHeight"]
    rim = turned(
        [
            (0, base),
            (ring - 0.4, base),
            (ring, base + 0.4),
            (ring, level - 0.5),
            (ring - 0.5, level),
            (0, level),
        ]
    )
    hexagon = face(
        [(flat / sqrt(3) * cos(i * pi / 3), flat / sqrt(3) * sin(i * pi / 3), level - 1) for i in range(6)]
    )
    top = base + data["height"]
    head = BRepPrimAPI_MakePrism(hexagon, gp_Vec(0, 0, top - level + 1)).Shape()
    blank = combine(BRepAlgoAPI_Fuse, [rim], [head])
    hole = cylinder(0, 0, data["diameter"] / 2, base - 1, top + 1)
    return combine(BRepAlgoAPI_Cut, [blank], [hole])


def inspect(shape, key, record):
    solid = one_solid(shape)
    d, a, s = record["catalog"], record["estimates"], record["service"]
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(solid, b, False, False)
    x0, y0, z0, x1, y1, z1 = b.Get()
    holes, concentric, planes, flats = [], [], [], []
    for raw in elements(solid, TopAbs_FACE):
        surface = BRepAdaptor_Surface(TopoDS.Face_s(raw))
        if surface.GetType() == GeomAbs_Cylinder:
            c = surface.Cylinder()
            require(abs(c.Axis().Direction().Z()) > 0.99999999, "Tilted hub feature")
            x, y = c.Location().X(), c.Location().Y()
            if hypot(x, y) < EPS_MM:
                concentric.append(c.Radius() * 2)
            else:
                holes.append((x, y, c.Radius() * 2))
        if surface.GetType() == GeomAbs_Plane:
            p = surface.Plane()
            n, q = p.Axis().Direction(), p.Location()
            if abs(n.Z()) > 0.99999999:
                planes.append(q.Z())
            elif abs(n.Z()) < 1e-8:
                flats.append(2 * abs(q.X() * n.X() + q.Y() * n.Y()))
    centers, bore, check = [], None, []
    if key == "flange":
        limits = a["neckEnd"], a["pilotEnd"]
        axial = [0.0, -a["web"], a["shaftSeat"], a["brakeLand"]]
        diameters = [d["flange"], d["wheelPilot"], d["brakePilot"], a["recess"], a["centerBore"]]
        centers, bore = studs(record), record["replacement"]["knurl"] + a["knurlRelief"]
        check.extend([x1 - x0 - d["flange"], y1 - y0 - d["flange"]])
    elif key == "carrier":
        limits = -d["offset"] - a["pilotTail"], a["sealPlane"]
        axial = [-d["offset"], a["carrierGauge"] - d["offset"]]
        diameters = [d["hubPilot"], 2 * a["outerRace"]]
        centers, bore = mounts(record), s["bolts"]["diameter"]
    elif key == "stud":
        spec = stud_recipe(record)
        limits = -spec["length"], spec["head"]
        axial = [0.0, -spec["shoulder"]]
        diameters = [spec["diameter"], spec["knurl"], spec["headDiameter"]]
    elif key == "bolt":
        spec = hub_bolt_spec(record)
        limits = -s["bolts"]["length"], spec["headHeight"]
        axial = [0, spec["headBase"]]
        diameters = [s["bolts"]["diameter"], 24.0]
        require(len(flats) == 6, "Expected six mounting bolt flats")
        check.extend(v - spec["flat"] for v in flats)
    elif key == "nut":
        limits = a["shaftSeat"], a["shaftSeat"] + s["shaftNut"]["height"]
        axial = [a["shaftSeat"] + a["nutFlangeHeight"]]
        diameters = [s["shaftNut"]["flange"], s["shaftNut"]["diameter"]]
        require(len(flats) == 6, "Expected six axle nut flats")
        check.extend(v - record["replacement"]["acrossFlats"] for v in flats)
    else:
        raise ValueError(key)
    check.extend([z0 - limits[0], z1 - limits[1]])
    check.extend(min(abs(p - v) for p in planes) for v in axial)
    check.extend(min(abs(c - v) for c in concentric) for v in diameters)
    drilled = [(x, y, v) for x, y, v in holes if abs(bore - v) < EPS_MM] if centers else []
    require(len(drilled) == len(centers), "Check hub bolt count")
    for x, y in centers:
        check.append(min(hypot(x - u, y - v) for u, v, _ in drilled))
    error = max(map(abs, check))
    require(error <= EPS_MM, f"Recheck {key} boundary representation, discrepancy {error} mm")
    mass = volume(solid)
    require(mass > 0, "No enclosed volume")
    return dict(
        volume_mm3=mass,
        maxNumericError_mm=error,
        limits=[z0, z1],
        holes=sorted(drilled),
        concentric=sorted(concentric),
        axial=sorted(planes),
    )


def translated(shape, u, v, w, reverse=False):
    t = gp_Trsf()
    if reverse:
        t.SetRotation(gp_Ax1(gp_Pnt(), gp_Dir(1, 0, 0)), pi)
    t.SetTranslationPart(gp_Vec(u, v, w))
    return BRepBuilderAPI_Transform(shape, t, True).Shape()


def intersections(solids, record, rotor, cover):
    """Exercise checked solids on both sides of the master datum.

    A mirrored instance shares this master's intersection volumes. Separate
    mesh tests in front.py exercise both actual vehicle placements.
    """
    mount = placement(record)
    seat = mount["rotorSeat"]
    shapes = dict(
        disc=translated(rotor, 0, 0, mount["discWeb"]),
        flange=solids["flange"],
        nut=solids["nut"],
        carrier=solids["carrier"],
    )
    pairs = [("disc", "flange"), ("disc", "carrier"), ("flange", "nut"), ("flange", "carrier")]
    for i, (u, v) in enumerate(studs(record)):
        key, cap = f"stud{i + 1}", f"cover{i + 1}"
        shapes[key] = translated(solids["stud"], u, v, mount["studBack"] - seat, reverse=True)
        shapes[cap] = translated(cover, u, v, mount["coverBase"] - seat)
        pairs.extend((key, other) for other in ("flange", "carrier", "disc", cap))
    for i, (u, v) in enumerate(mounts(record)):
        key = f"bolt{i + 1}"
        shapes[key] = translated(solids["bolt"], u, v, mount["boltSeat"] - seat, reverse=True)
        pairs.extend((key, other) for other in ("carrier", "flange", "disc", "nut"))
        pairs.extend((key, f"stud{j + 1}") for j in range(len(studs(record))))
    values = {}
    for left, right in pairs:
        common = BRepAlgoAPI_Common(shapes[left], shapes[right])
        require(common.IsDone(), f"Unresolved solid intersection {left} and {right}")
        value = abs(volume(common.Shape()))
        require(value < 1e-6, f"Recheck {left} and {right}, common volume {value} mm3")
        values[f"{left}/{right}"] = value
    return values


def build(out, disc, cover, variant="timken"):
    require(sha256(disc.read_bytes()).hexdigest() == ROTOR, "Use the original checked front rotor")
    require(
        sha256(cover.read_bytes()).hexdigest()
        == "c28e1d611f2e6c4cbe5c316c6e1a8ea72d43066ee80171cf1366bfd3274357d7",
        "Use the checked visual wheel nut cover",
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        raise FileExistsError(out)
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "hub"
        stage.mkdir()
        r = recipe(variant)
        restored = {}
        for key, solid in (
            ("flange", make_flange(r)),
            ("carrier", make_carrier(r)),
            ("stud", wheel_stud(stud_recipe(r))),
            ("nut", make_nut(r)),
            ("bolt", make_bolt(r)),
        ):
            prior = inspect(solid, key, r)
            step = stage / f"GP97-{key}-visual-reference.step"
            write_step(solid, step, personal=True)
            imported = load_step(step)
            check = inspect(imported, key, r)
            require(abs(prior["volume_mm3"] / check["volume_mm3"] - 1) < 1e-8, "STEP volume change")
            # Mesh the re-imported solid once at small enough deflection to
            # examine the narrow catalog bore comparison. No later reduction.
            require(BRepMesh_IncrementalMesh(imported, 0.0015, False, 0.023, False).IsDone(), key)
            metrics = tessellate(imported, stage / f"{key}.bin")
            restored[key] = imported
            data = dict(
                recipe=r,
                source=design_id(variant),
                step=step.name,
                stepSha256=sha256(step.read_bytes()).hexdigest(),
                native=prior,
                imported=check,
                **metrics,
            )
            (stage / f"{key}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
            print(key, check["maxNumericError_mm"], metrics["vertices"], metrics["triangles"])
        contact = intersections(restored, r, load_step(disc), load_step(cover))
        result = dict(
            placement=placement(r),
            volume_mm3=contact,
            units="mm",
            source=design_id(variant),
            limits="Analytic study with estimated profiles. No physical clearance inference.",
        )
        (stage / "pairs.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
        print(len(contact), "solid pairs, maximum common volume", max(contact.values()))
        stage.rename(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path, help="original checked review directory")
    parser.add_argument("out", type=Path)
    parser.add_argument("--variant", choices=["timken", "gm"], default="timken")
    args = parser.parse_args()
    build(
        args.out,
        args.review / "CAD-02/GP97-front-rotor-visual-reference.step",
        args.review / "Cap-01/GP97-wheel-nut-cover-visual-reference.step",
        args.variant,
    )
