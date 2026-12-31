"""Install one master per hub component, check the two assembled front corners.

Apply one profile correction to all four QD1 occurrences. Preserve the tire,
rim, mounting plane and in-plane coordinates. All source faces survive.
"""

import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from ..datums import TRACK, WB
from ..mesh import Mesh, join, unit
from ..review.cover_specs import BASE_X
from ..review.cover_specs import recipe as cover_spec
from ..review.rotor_specs import recipe as disc_spec
from ..review.running_gear import cad_reference
from ..review.source_check import require
from .front_specs import design_id, mounts, placement, recipe, studs
from .source import PARENT, Surface, collect, read, report

NAMES = {
    f"wheels.{axle}.{kind}.{s}"
    for s in ("L", "R")
    for axle in ("front", "rear")
    for kind in ("wheel", "brakes", "covers")
}
CROWN = {"alloy", "graphite", "gloss", "capBlack"}
MATERIALS = dict(flange="gpMachined", carrier="gpBearing", stud="gpZinc", nut="gpZinc", bolt="gpZinc")
SEAT = TRACK[0] / 2


def ramp(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t), 6 * t * (1 - t) / (hi - lo)


def wheel_profile(surface, sign, axle, position):
    """Translate the center features as one, fair into the original spoke crown.

    The internal pocket lips at the 52 mm mounting plane stay there. The
    global map is a shear with a positive axial derivative. Transform the
    original normals by its local inverse transpose. No re-triangulation.
    """
    m = surface.mesh
    p, n = m.p.copy(), m.n.copy()
    x = m.p[:, 0] * sign - TRACK[axle] / 2
    yz = m.p[:, 1:] - [axle * WB, 0]
    r = np.linalg.norm(yz, axis=1)
    base, mount = position["coverBase"], position["wheelMount"]
    lift = base - BASE_X
    radial, slope = ramp(r, 82, 165)
    along, derivative = ramp(x, mount, BASE_X)
    delta = lift * along * (1 - radial)
    jac = 1 + lift * derivative * (1 - radial)
    require(jac.min() > 0, "Wheel depth reversed")
    p[:, 0] += sign * delta
    n[:, 0] /= jac
    n[:, 1:] += (sign * n[:, 0] * lift * along * slope / np.maximum(1.0e-9, r))[:, None] * yz
    inside = np.zeros(len(x), dtype=bool)
    if surface.material == "alloy":
        # The pressed-in cap return ends on a new plane independent of the
        # face of the casting. Its 1 mm separation is an estimate.
        inside = (r <= 31.5 + 1.0e-7) & (x < 60)
        require(inside.any() and abs(x[inside].min() - mount) < 1.0e-8, "Unexpected center cap")
        span = 60 - mount
        fraction = (60 + lift - position["pilotEnd"] - 1.0) / span
        require(0 < fraction <= 1, "Recheck center cap return")
        u = (60 - x[inside]) / span
        denom = fraction + (1 - fraction) * u
        p[inside, 0] = sign * (TRACK[axle] / 2 + 60 + lift - span * u * fraction / denom)
        n[inside] = m.n[inside]
        n[inside, 0] *= (denom / fraction) ** 2
        jac[inside] = (fraction / denom) ** 2
    if surface.material == "capBlack":
        require(np.allclose(delta, lift, rtol=0, atol=1e-10), "Nut cover must move rigidly")
        require(abs((p[:, 0] * sign).min() - TRACK[axle] / 2 - base) < 1e-7, "Nut cover bearing plane")
    touched = inside | (delta != 0)
    nvar = inside | (jac != 1) | (slope * along != 0)
    n[nvar] = unit(n[nvar])
    require(np.array_equal(p[:, 1:], m.p[:, 1:]), "Changed wheel pattern")
    require(np.array_equal(p[~touched], m.p[~touched]), "Changed wheel seat or rim")
    faces = m.t[np.any(touched[m.t], axis=1)]

    def oriented(q, axes):
        a, b, c = q[faces].transpose(1, 0, 2)
        return np.einsum("ij,ij->i", np.cross(b - a, c - a), axes[faces].sum(1))

    prior, after = oriented(m.p, m.n), oriented(p, n)
    require(np.all(prior * after > 0), f"Wheel face reversal {surface.part} {surface.material}")
    return replace(surface, mesh=Mesh(p, n, m.t)), dict(
        pressedReturn=int(inside.sum()),
        shifted=int(touched.sum()),
        derivativeMin=jac.min(),
        derivativeMax=jac.max(),
        lift=lift,
    )


def masters(folder, variant="timken"):
    ref = recipe(variant)
    position = placement(ref)
    items = {}
    for key in MATERIALS:
        mesh, details = cad_reference(
            folder, key, f"GP97-{key}-visual-reference.step", ref, design_id(variant)
        )
        if key in {"stud", "bolt"}:
            places, level = (
                (studs(ref), position["studBack"]) if key == "stud" else (mounts(ref), position["boltSeat"])
            )
            # The hardware library uses local -Z out from the underside of
            # the head. Half turn around U becomes (-X, Y, -Z) in car axes.
            turn = np.array([-1.0, 1, -1])
            mesh = join([Mesh(mesh.p * turn + [level, u, v], mesh.n * turn, mesh.t) for u, v in places])
        else:
            mesh.p += [position["rotorSeat"], 0, 0]
        items[key] = mesh
    return items


def axial_cuts(mesh, sign, yz):
    """Intersections against the actual installed double-precision triangles."""
    p = mesh.p.copy()
    p[:, 0] = sign * p[:, 0] - SEAT
    a, b, c = p[mesh.t].transpose(1, 0, 2)
    u, v = b - a, c - a
    det = u[:, 1] * v[:, 2] - u[:, 2] * v[:, 1]
    valid = abs(det) > 1e-10
    lo = np.minimum(np.minimum(a, b), c)[:, 1:] - 1e-9
    hi = np.maximum(np.maximum(a, b), c)[:, 1:] + 1e-9
    for y, z in yz:
        use = valid & (lo[:, 0] <= y) & (hi[:, 0] >= y) & (lo[:, 1] <= z) & (hi[:, 1] >= z)
        d, e = y - a[use, 1], z - a[use, 2]
        s = (d * v[use, 2] - e * v[use, 1]) / det[use]
        t = (e * u[use, 1] - d * u[use, 2]) / det[use]
        inside = (s >= -1e-9) & (t >= -1e-9) & (s + t <= 1 + 1e-9)
        cut = np.sort((a[use, 0] + u[use, 0] * s + v[use, 0] * t)[inside])
        yield cut[np.r_[True, np.diff(cut) > 1e-6]] if len(cut) else cut


def cap_clearance(rows, side, sign, alloy, where):
    """Probe the thin cap surface against the axle nut and the pilot independently."""
    nut = collect(rows, "hub.nut." + side)
    pilot = collect(rows, "hub.flange." + side)
    check = {}
    for name, mesh, radii in (
        ("axleNut", nut, (14.5, 16.5, 18.2, 21.3, 23.2)),
        ("pilot", pilot, (27.3, 29.8, 31.1, 32.5, 34.1)),
    ):
        rays = [(r * np.sin(a), r * np.cos(a)) for r in radii for a in (np.arange(48) + 0.217) * np.pi / 24]
        margins = []
        for cap, hard in zip(axial_cuts(alloy, sign, rays), axial_cuts(mesh, sign, rays), strict=True):
            require(len(cap) and len(hard), f"Missing axial sample for {name}")
            margins.append(float(cap.min() - hard.max()))
        require(min(margins) > 0, f"{name} crosses the alloy display surface")
        check[name] = dict(count=len(margins), min=min(margins), max=max(margins))
    # 98953.1 is an open, 19 mm hex, 27.5 mm long replacement. A lower
    # bound on outside radius across flats already exceeds the cover recess.
    # No compatible seat geometry was measured. Show a conditional shortfall
    # if the small end starts at or outside the nominal wheel mounting plane.
    est = cover_spec()["estimates"]
    limit = where["coverBase"] + est["shoulder"] - 1.8
    require(est["recessRadius"] + 0.5 < 19 / 2, "Reassess narrow cover recess")
    check["wheelNut"] = dict(
        included=False,
        replacement="98953.1",
        overall=27.5,
        coverNarrowsAt=limit,
        earliestAssumedStart=where["wheelMount"],
        stationDifferenceAtEarliest=limit - where["wheelMount"] - 27.5,
        assumedSeatUnknown=True,
    )
    return check


def measurements(rows, side, sign, altered, variant="timken"):
    """Repeat the former cradle rays and check installed pilots, axes and pocket envelopes."""
    ref, disc = recipe(variant), disc_spec("front")["replacement"]
    where = placement(ref)
    flange = collect(rows, "hub.flange." + side)
    rotor = collect(rows, "wheels.front.brakes." + side)
    alloy = collect(rows, "wheels.front.wheel." + side, ("alloy",))
    cover = collect(rows, "wheels.front.covers." + side)
    shanks = collect(rows, "hub.stud." + side)
    # First 36 traces reproduce the exact earlier comparison stations.
    rays = [[r * np.sin(a), r * np.cos(a)] for r in (42, 47, 68) for a in (np.arange(12) + 0.23) * np.pi / 6]
    rays.extend(
        [
            [r * np.sin(a), r * np.cos(a)]
            for r in (36.8, 40, 48.5, 69.5, 71.5)
            for a in (np.arange(72) + 0.33) * np.pi / 36
        ]
    )
    joints = []
    for yz, f, r in zip(rays, axial_cuts(flange, sign, rays), axial_cuts(rotor, sign, rays), strict=True):
        require(len(f) == len(r) == 2, f"Ambiguous flange crossing {yz}")
        require(
            np.allclose(
                [*f, *r],
                [where["studBack"], where["rotorSeat"], where["rotorSeat"], where["wheelMount"]],
                rtol=0,
                atol=1e-7,
            ),
            "Recheck wheel stack",
        )
        joints.append(dict(yz=yz, flange=f.tolist(), web=r.tolist(), axialGap=float(r[0] - f[1])))
    holes = []
    for i, (y, z) in enumerate(studs(ref)):

        def center(p, outward):
            r = np.hypot(p[:, 1] - y, p[:, 2] - z)
            sample = p[(r < 20) & (p[:, 0] * sign - SEAT > outward)]
            require(len(sample) > 0, "Missing installed sample")
            return (sample[:, 1:].max(0) + sample[:, 1:].min(0)) / 2

        tip = center(shanks.p, where["wheelMount"])
        cap = center(cover.p, where["wheelMount"])
        bore = [
            y * disc["circle"] / ref["catalog"]["pitchCircle"],
            z * disc["circle"] / ref["catalog"]["pitchCircle"],
        ]
        distance = np.linalg.norm(bore - tip)
        nominal = disc["hole"] / 2 - ref["service"]["stud"]["diameter"] / 2 - distance
        require(
            np.linalg.norm(tip - [y, z]) < 0.01 and np.linalg.norm(cap - [y, z]) < 0.01,
            "Recheck stud or wheel cover center",
        )
        require(abs(nominal - 0.6) < 0.01, "Recheck opening circle")
        holes.append(
            dict(
                location=i + 1,
                centerYZ=tip.tolist(),
                capYZ=cap.tolist(),
                boreYZ=bore,
                centerOffset=distance,
                nominalRadialDifference=nominal,
            )
        )
    around = np.hypot(alloy.p[:, 1], alloy.p[:, 2]) <= 31.500001
    cap_min = np.min(sign * alloy.p[around, 0]) - SEAT
    require(abs(cap_min - where["pilotEnd"] - 1.0) < 1e-7, "Recheck center cap")
    require(abs(np.max(sign * shanks.p[:, 0]) - SEAT - where["studTip"]) < 1e-7, "Stud reach")
    return dict(
        reprofiledCapVertices=altered,
        contactLines=len(joints),
        frontClearance=cap_clearance(rows, side, sign, alloy, where),
        maxAbsGap=max(abs(k["axialGap"]) for k in joints),
        repeat=joints[:36],
        studs=holes,
        capReturn=cap_min,
        nominalPilotDifference=(disc["bore"] - ref["catalog"]["brakePilot"]) / 2,
        wheelCenter=sign * SEAT,
        placement=where,
    )


def install(rows, folder, variant="timken"):
    local = masters(folder, variant)
    position = placement(recipe(variant))
    revised, checks, profiles = [], {}, {}
    for sign, side in ((1, "L"), (-1, "R")):
        for axle, name in enumerate(("front", "rear")):
            key = name + side
            profiles[key] = {}
            for source in rows:
                if (
                    source.part not in {f"wheels.{name}.{part}.{side}" for part in ("wheel", "covers")}
                    or source.material not in CROWN
                ):
                    continue
                wheel, details = wheel_profile(source, sign, axle, position)
                revised.append(wheel)
                profiles[key][source.material] = details
            require(profiles[key].keys() == CROWN, "Wheel face materials")
        for key, item in local.items():
            part = Mesh(item.p + [SEAT, 0, 0], item.n, item.t)
            if sign < 0:
                part = part.mirrored()
            shade = np.full(len(part.p), 194 if key != "carrier" else 164, "u1")
            revised.append(Surface(f"hub.{key}.{side}", MATERIALS[key], part, shade))
        # The front and rear service listings both use 9595178. Share the
        # original shank and its five placements. In this study the rear
        # web is 11 mm and both rotor-hat webs are 7 mm.
        rear_position = position["wheelMount"] - disc_spec("rear")["estimates"]["web"] - 11.0
        shift = TRACK[1] / 2 + rear_position - position["studBack"]
        studs_at_rear = local["stud"]
        rear = Mesh(studs_at_rear.p + [shift, WB, 0], studs_at_rear.n, studs_at_rear.t)
        if sign < 0:
            rear = rear.mirrored()
        revised.append(
            Surface(f"hub.rearStud.{side}", MATERIALS["stud"], rear, np.full(len(rear.p), 194, "u1"))
        )
    changed = {row.parent for row in revised}
    available = [s for s in rows if s.parent not in changed] + revised
    for sign, side in ((1, "L"), (-1, "R")):
        count = profiles["front" + side]["alloy"]["pressedReturn"]
        checks[side] = measurements(available, side, sign, count, variant)
    analytic = json.loads((folder / "pairs.json").read_bytes())
    require(analytic["source"] == design_id(variant) and analytic["placement"] == position, "Stale hub check")
    return revised, dict(sides=checks, cad=analytic, wheels=profiles, variant=variant)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path)
    parser.add_argument("cad", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--variant", choices=("timken", "gm"), default="timken")
    args = parser.parse_args()
    _, proof = install(list(read(args.native, NAMES)), args.cad, args.variant)
    report(args.out, dict(parent=PARENT, **proof))
    for tag, result in proof["sides"].items():
        print(tag, result["contactLines"], result["maxAbsGap"], result["reprofiledCapVertices"])
