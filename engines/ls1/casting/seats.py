"""Probe interface lands and swept hole paths. No thread or hardware model."""

from dataclasses import dataclass
from math import cos, pi, sin

from cad import EPS_MM, require
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Dir, gp_Lin, gp_Pnt
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT

from . import datums as d
from . import mount, pan
from .kernel import X, Y, Z, step

SIDE_MM = 0.02
SAMPLES = 16


@dataclass(frozen=True)
class Joint:
    part_a: str
    part_b: str
    label: str
    center: tuple
    axis: tuple
    radius: float
    clearance: float
    depth_a: float
    depth_b: float


def joints():
    """Normals point from the first part to the second, millimetres."""
    for s, hand in zip(d.SIDES, ("lh", "rh"), strict=True):
        press = hand + "-pressing"
        for dy, dz in d.MOUNT_HOLES:
            yield Joint("block", press, "Isolator pad", d.pad_point(s, dy, dz), d.pad_normal(s), 9, 4, 18, 3)
        for y, z in mount.FLANGE:
            p = d.pad_point(s, s * y, z, 11.4 if z > 0 else 17.4)
            yield Joint(press, hand + "-shell", "Pressing flange", p, d.pad_normal(s), 5.6, 4.5, 2.5, 4)
    for p in d.REAR_BOLTS:
        yield Joint("block", "housing", "Bell bolt", (p[0], d.REAR, p[1]), Y, 8.4, 4, 18, d.EAR + 0.5)
    for p in d.DOWELS:
        yield Joint("block", "housing", "Bell dowel", (p[0], d.REAR, p[1]), Y, 10, 7.5, 18, 10)
    for p in d.PAN_EARS:
        yield Joint("pan", "housing", "Pan ear", (p[0], d.REAR, p[1]), Y, 8.4, 4, 18, d.EAR + 0.5)
    for xy in d.RAIL_HOLES:
        yield Joint("pan", "block", "Pan bolt", (*xy, d.RAIL), Z, 7, 3.2, 10, 14)
    for xy in d.TRANSFER:
        yield Joint("pan", "block", "Oil interface", (*xy, d.RAIL), Z, 10.5, 7, 9, 16)
    for xy in pan.BAFFLE_SUPPORT:
        yield Joint("pan", "baffle", "Baffle post", (*xy, pan.BAFFLE_Z - pan.PRESSING), Z, 6, 2.2, 10, 7)
    yield Joint("union", "pan", "Filter fitting", (*pan.FILTER, pan.FILTER_FACE), Z, 11, 6.5, 23, 13)
    for i, y in enumerate(d.MAINS, 1):
        for x in d.CAP_HOLES:
            yield Joint(f"cap-{i}", "block", "Main bearing", (x, y, 0), Z, 7.5, 4, 64, 36)
        for s in d.SIDES:
            yield Joint(
                f"cap-{i}",
                "block",
                "Main cross bolt",
                (s * d.CAP_HALF, y, d.CROSS_Z),
                (s, 0, 0),
                6,
                3,
                20,
                31,
            )


def polar(center, axis, r, n):
    """Orthonormal in-plane pair for the Y, Z and inclined XZ axes."""
    theta = (n + 0.25) * (2 * pi / SAMPLES)
    a, b = (X, Z) if axis == Y else (Y, (axis[2], 0, -axis[0]))
    return step(step(center, a, r * cos(theta)), b, r * sin(theta))


def solid_at(checker, point):
    checker.Perform(gp_Pnt(*point), EPS_MM)
    return checker.State() == TopAbs_IN


def clear(checker, solid, p, axis, first, last):
    """A segment with no boundary crossing could be entirely inside the solid."""
    path = gp_Lin(gp_Pnt(*p), gp_Dir(*axis))
    checker.Perform(path, first, last)
    require(checker.IsDone(), "Could not intersect line and B-rep")
    if checker.NbPnt():
        return False
    solid.Perform(gp_Pnt(*step(p, axis, (first + last) / 2)), EPS_MM)
    return solid.State() == TopAbs_OUT


def inspect(placed):
    checks = {}
    lines = {}
    report = []
    for row in joints():
        a, b = row.part_a, row.part_b
        for part in (a, b):
            if part in checks:
                continue
            checks[part] = BRepClass3d_SolidClassifier(placed[part])
            lines[part] = IntCurvesFace_ShapeIntersector()
            lines[part].Load(placed[part], EPS_MM)
        axis, p = row.axis, row.center
        points, blocked = 0, 0
        for i in range(SAMPLES):
            q = polar(p, axis, row.radius, i)
            if solid_at(checks[a], step(q, axis, -SIDE_MM)) and solid_at(checks[b], step(q, axis, SIDE_MM)):
                points += 1
        for i in range(SAMPLES + 1):
            q = p if i == SAMPLES else polar(p, axis, row.clearance, i)
            if not (
                clear(lines[a], checks[a], q, axis, -row.depth_a, -SIDE_MM)
                and clear(lines[b], checks[b], q, axis, SIDE_MM, row.depth_b)
            ):
                blocked += 1
        if blocked or points < SAMPLES:
            print(row.label, a, b, [round(x, 2) for x in p], points, blocked, flush=True)
        report.append(
            {
                "joint": row.label,
                "parts": [a, b],
                "centerMM": p,
                "normal": axis,
                "ringRadiusMM": row.radius,
                "landSamples": points,
                "rayRadiusMM": row.clearance,
                "rangeMM": [-row.depth_a, row.depth_b],
                "blocked": blocked,
            }
        )
    return {"samples": SAMPLES, "insideMM": SIDE_MM, "joints": report}
