"""Inspect a native or re-opened solid. Thresholds test kernel interchange only."""

import math
from dataclasses import dataclass

from cad import EPS_MM, elements, require
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepGProp import BRepGProp
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.gp import gp_Lin, gp_Pnt
from OCP.GProp import GProp_GProps
from OCP.TopAbs import TopAbs_FACE, TopAbs_OUT, TopAbs_SOLID
from OCP.TopoDS import TopoDS

from . import datums as d
from .kernel import X, Y, Z, bounds, step
from .mount import AXIS, EYE_R, SLEEVE_R


@dataclass(frozen=True)
class Bore:
    title: str
    point: tuple
    axis: tuple
    radius: float


def dot(p, q):
    return sum(x * y for x, y in zip(p, q, strict=True))


def axial_bore(title, xz, y, radius):
    return Bore(title, (xz[0], y, xz[1]), Y, radius)


def block_checks():
    features = []
    for c in d.CYLINDERS:
        center = step(c["deckCenter"], c["normal"], -40)
        features.append(Bore(f"Liner seat {c['number']}", center, c["normal"], d.LINER_RADIUS))
    for i, y in enumerate(d.MAINS):
        features.append(axial_bore(f"Crank saddle {i + 1}", (0, 0), y, d.MAIN_BORE / 2))
        features.append(axial_bore(f"Cam station {i + 1}", (0, d.CAM), y, d.CAM_SIZES[i] / 2))
        for x in d.CAP_HOLES:
            features.append(Bore("Main cap thread", (x, y, 15), Z, 4.3))
        for s in d.SIDES:
            features.append(Bore("Cross bolt", (s * 109, y, d.CROSS_Z), X, 4.4))
            features.append(Bore("Skirt recess", (s * 126, y, d.CROSS_Z), X, 9.5))
    for s in d.SIDES:
        for dy, dz in d.MOUNT_HOLES:
            features.append(Bore("Mount pad", d.pad_point(s, dy, dz, -6), d.pad_normal(s), 4.3))
        for i in range(4):
            y = d.station(s, i) - d.PITCH / 2
            for a in d.LIFTER_PAIR[s]:
                p = d.deck_point(s, -d.CAM / d.R2, y + a * d.INCH, 144)
                features.append(Bore("Lifter bore", p, d.bank(s), d.LIFTER / 2))
        for i in range(5):
            y = d.station(s, i) - d.PITCH / 2
            for a in d.SIDES:
                p = d.deck_point(s, a * d.DECK_BOLT, y, d.DECK - 20)
                features.append(Bore("Main head bolt", p, d.bank(s), 5))
            p = d.deck_point(s, -106, y, d.DECK - 9)
            features.append(Bore("Upper head bolt", p, d.bank(s), 3.4))
    for xy in d.RAIL_HOLES:
        features.append(Bore("Pan rail", (*xy, d.RAIL + 4), Z, 3.4))
    for xy in d.TRANSFER:
        features.append(Bore("Transfer port", (*xy, d.RAIL + 5), Z, 7.5))
    for xz in d.REAR_BOLTS:
        features.append(axial_bore("Bell bolt", xz, d.REAR - 8, 4.3))
    for xz in d.DOWELS:
        features.append(axial_bore("Housing dowel", xz, d.REAR - 9, d.DOWEL_D / 2))
    return features


def housing_checks():
    front, rear = d.REAR + 4, d.REAR + d.BELL_DEPTH - 5
    return [
        *(axial_bore("Block and pan bolt", p, front, 5.65) for p in d.REAR_BOLTS + d.PAN_EARS),
        *(axial_bore("Dowel socket", p, front, d.DOWEL_D / 2) for p in d.DOWELS),
        *(axial_bore("Transmission bolt", p, rear, 4.3) for p in d.GEAR_BOLTS),
        *(axial_bore("Gear pilot", p, rear, 5) for p in d.GEAR_PINS),
    ]


def pan_checks():
    from . import pan

    return [
        *(Bore("Rail clearance", (*p, d.RAIL - 4), Z, 4.5) for p in d.RAIL_HOLES + d.COVER_FRONT),
        *(Bore("Long rear clearance", (*p, d.RAIL - 44), Z, 3.4) for p in d.COVER_REAR),
        *(Bore("Transfer port", (*p, d.RAIL - 5), Z, 7.5) for p in d.TRANSFER),
        *(axial_bore("Pan ear", p, d.REAR - 5, 4.3) for p in d.PAN_EARS),
        *(Bore("Baffle pedestal", (*p, pan.BAFFLE_Z - 6), Z, 2.5) for p in pan.BAFFLE_SUPPORT),
        Bore("Pan thread", (*pan.FILTER, pan.FILTER_FACE + 8), Z, 10),
        Bore("Level sender", (-130, *pan.LEVEL), X, 10),
        Bore("Drain port", (125, *pan.DRAIN), X, 6),
    ]


def mount_checks(side, part):
    s = {"lh": 1, "rh": -1}[side]
    if part == "pressing":
        return [
            Bore("Block clearance", d.pad_point(s, dy, dz, 1), d.pad_normal(s), 6.4)
            for dy, dz in d.MOUNT_HOLES
        ]
    if part == "shell":
        from .mount import FLANGE

        return [
            Bore("Pressing joint", d.pad_point(s, s * y, z, 13 if z > 0 else 19), d.pad_normal(s), 4.8)
            for y, z in FLANGE
        ]
    return [
        Bore("Mounting eye", d.pad_point(s, 0, AXIS[1], AXIS[0]), Y, SLEEVE_R if part == "rubber" else EYE_R)
    ]


def measurements(key):
    from . import pan

    if key == "block":
        return block_checks()
    if key == "housing":
        return housing_checks()
    if key == "pan":
        return pan_checks()
    if key == "baffle":
        return [Bore("Baffle hole", (*p, pan.BAFFLE_Z - 1), Z, 3.6) for p in pan.BAFFLE_SUPPORT]
    if key == "union":
        return [
            Bore("Union opening", (*pan.FILTER, pan.FILTER_FACE - 10), Z, 7),
            Bore("Union pan end OD", (*pan.FILTER, pan.FILTER_FACE + 8), Z, 10),
            Bore("Union filter end OD", (*pan.FILTER, pan.FILTER_FACE - 12), Z, 11),
        ]
    kind, number = key.split("-")
    if kind == "cap":
        y = d.MAINS[int(number) - 1]
        return [
            axial_bore("Bearing split", (0, 0), y, d.MAIN_BORE / 2),
            *(Bore("Vertical screw", (x, y, -12), Z, 5.6) for x in d.CAP_HOLES),
            *(Bore("Cross bolt", (s * 97, y, d.CROSS_Z), X, 3.4) for s in d.SIDES),
        ]
    if kind == "liner":
        row = d.CYLINDERS[int(number) - 1]
        return [Bore("Piston bore", step(row["deckCenter"], row["normal"], -19), row["normal"], d.BORE / 2)]
    return mount_checks(kind, number)


def surface_index(shape):
    cylinders, planes = [], []
    count = 0
    for face in elements(shape, TopAbs_FACE):
        count += 1
        s = BRepAdaptor_Surface(TopoDS.Face_s(face))
        if s.GetType() == GeomAbs_Cylinder:
            c = s.Cylinder()
            axis = c.Axis()
            cylinders.append(
                (
                    gp_Lin(axis),
                    axis.Direction().Coord(),
                    c.Location().Coord(),
                    c.Radius(),
                    s.FirstVParameter(),
                    s.LastVParameter(),
                )
            )
        if s.GetType() == GeomAbs_Plane:
            plane = s.Plane()
            planes.append((plane.Axis().Direction().Coord(), plane))
    return count, cylinders, planes


def check_opening(cylinders, bore):
    """Compare centre, direction and diameter at the actual axial probe."""
    target = gp_Pnt(*bore.point)
    residual = math.inf
    for line, direction, origin, r, first, last in cylinders:
        if abs(r - bore.radius) > EPS_MM or abs(dot(direction, bore.axis)) < 1 - 1e-10:
            continue
        t = dot(bore.point, direction) - dot(origin, direction)
        residual = min(residual, max(line.Distance(target), 2 * abs(bore.radius - r), first - t, t - last))
    require(residual < EPS_MM, f"{bore.title} {bore.point} absent or off by {residual:g} mm")
    return residual


def required_planes(key):
    if key == "block":
        yield (0, d.FRONT, 0), Y
        yield (0, d.REAR, 0), Y
        yield (0, 0, d.RAIL), Z
        for s in d.SIDES:
            yield d.deck_point(s, 0, 0), d.bank(s)
            yield d.pad_point(s), d.pad_normal(s)
    if key == "housing":
        yield (0, d.REAR, 0), Y
        yield (0, d.REAR + d.BELL_DEPTH, 0), Y
    if key == "pan":
        yield (0, d.REAR, 0), Y
        yield (0, 0, d.RAIL), Z
        yield (0, 0, d.FLOOR), Z
        yield (0, 0, d.SHALLOW), Z
    if key.startswith("liner-"):
        c = d.CYLINDERS[int(key.split("-")[-1]) - 1]
        yield c["deckCenter"], c["normal"]
        yield step(c["deckCenter"], c["normal"], -d.LINER_DEPTH), c["normal"]
    if key.startswith("cap-"):
        yield (0, 0, 0), Z
    if key.endswith("pressing"):
        s = 1 if key.startswith("lh-") else -1
        yield d.pad_point(s), d.pad_normal(s)


def limits(key):
    """Bounds anchored to the master. Other contours are checked on reimport."""
    if key == "block":
        return {0: -230, 3: 230, 1: d.FRONT, 4: d.REAR, 2: d.RAIL}
    if key == "housing":
        return {1: d.REAR, 4: d.REAR + d.BELL_DEPTH}
    if key == "pan":
        return {4: d.REAR, 5: d.RAIL, 2: d.FLOOR}
    return {}


def volume(shape):
    """Use adaptive integration for lofts and cut B-spline faces."""
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props, 1e-8, True, True)
    return props.Mass()


def inspect(key, shape):
    bodies = list(elements(shape, TopAbs_SOLID))
    require(len(bodies) == 1 and BRepCheck_Analyzer(shape).IsValid(), f"{key} must be a valid single solid")
    mass = volume(shape)
    require(math.isfinite(mass) and mass > 0, f"{key} has invalid volume")
    bb = bounds(shape)
    features = measurements(key)
    count, cs, ps = surface_index(shape)
    check = BRepClass3d_SolidClassifier(shape)
    errors = []
    for bore in features:
        errors.append(check_opening(cs, bore))
        check.Perform(gp_Pnt(*bore.point), EPS_MM)
        require(check.State() == TopAbs_OUT, f"Occluded {bore.title} at {bore.point}")
    planes = list(required_planes(key))
    for pt, axis in planes:
        e = min((p.Distance(gp_Pnt(*pt)) for n, p in ps if abs(dot(n, axis)) > 1 - 1e-10), default=math.inf)
        require(e < EPS_MM, f"{key} lacks plane at {pt} along {axis}")
        errors.append(e)
    for i, x in limits(key).items():
        require(abs(bb[i] - x) < EPS_MM, f"{key} bound {i} at {bb[i]}, expected {x}")
        errors.append(abs(bb[i] - x))
    return {
        "boundsMM": list(bb),
        "volumeMM3": mass,
        "faces": count,
        "bores": len(features),
        "planes": len(planes),
        "maxErrorMM": max(errors),
    }
