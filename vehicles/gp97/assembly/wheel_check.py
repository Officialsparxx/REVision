"""Recover bolt, pilot and spindle centers from the installed package sections.

The nominal pattern only selects a neighborhood. Each fit uses the actual
boundary vertices and passes a circumferential coverage check. Measurements
are model residuals relative to the rotor axis in mm, not fit allowances.
"""

import argparse
from pathlib import Path

import numpy as np

from ..review.rotor_specs import recipe
from .audit import cross, read_groups
from .corner_check import measured_basis
from .pose import origin
from .source import digest, report, require


def fit(points, near, radius):
    # A least-squares circle independent of tessellation density or seam reuse.
    planar = points[:, 1:]
    mask = np.abs(np.linalg.norm(planar - near, axis=1) - radius) < 1.0e-4
    q = planar[mask]
    require(len(q) >= 12, f"Missing {radius:g} ring at {near}")
    a = np.c_[q * 2, np.ones(len(q))]
    x, _, rank, _ = np.linalg.lstsq(a, (q * q).sum(1), rcond=None)
    require(rank == 3, "Degenerate ring")
    center = x[:2]
    delta = q - center
    t = np.sort(np.arctan2(delta[:, 1], delta[:, 0]))
    require(np.diff(np.r_[t, t[0] + 2 * np.pi]).max() < 0.58, "Missing arc")
    radii = np.linalg.norm(delta, axis=1)
    require(np.ptp(radii) < 1.0e-6 and abs(radii.mean() - radius) < 1.0e-6, "Ring profile")
    return center, points[mask, 0]


def ports(axle, side):
    wheel = "wheels." + axle + "."
    names = [wheel + k + "." + side for k in ("wheel", "brakes", "caliper", "covers")]
    if axle == "front":
        names += ["hub." + name + "." + side for name in ("carrier", "bolt", "flange", "stud", "nut")]
    else:
        names += ["hub.rearStud." + side, "bearing." + side]
    return names


def bolts(panels, side, local, zero):
    """The three inboard bolts have a pattern distinct from the five wheel studs."""
    carrier = local("hub.carrier.")
    bolt = local("hub.bolt.")
    knuckle = panels["knuckle.front." + side]
    bores = local("knuckle.front.", lambda p: p.label == "Knuckle bores" and len(p.mesh.p) == 88)
    pads = local("knuckle.front.", lambda p: p.label == "Hub bolt pad")
    results = []
    for angle in (0, 120, 240):
        t = np.radians(angle)
        expected = zero + 58 * np.array([np.sin(t), np.cos(t)])
        housing, through = fit(carrier, expected, 6)
        shaft, stem = fit(bolt, expected, 6)
        casting, target = fit(bores, expected, 6.55)
        pad, seats = fit(pads, expected, 6.55)
        head, flange = fit(bolt, expected, 11.65)
        axis = max(np.linalg.norm(c - housing) for c in (shaft, casting, pad, head))
        contact = max(
            abs(flange.min() - seats.min()),
            abs(seats.max() - target.min()),
            abs(target.max() - through.min()),
        )
        tip = bolt[np.linalg.norm(bolt[:, 1:] - expected, axis=1) < 12.05, 0].max()
        reach = tip - flange.min()
        require(axis < 1e-7 and contact < 1e-7 and abs(reach - 51) < 1e-7, "Bearing screw registration")
        require(stem.min() < through.min() and stem.max() > through.max(), "Short housing bolt")
        results.append(
            dict(
                angleDeg=angle,
                axisYZ=(housing - zero).tolist(),
                offsetMM=axis,
                stackResidualMM=contact,
                lengthMM=reach,
                tipPastHousingMM=tip - through.max(),
            )
        )
    # Check every triangle, including the strut ear and the pickup route.
    require(cross(knuckle, panels["hub.bolt." + side])["pairs"] == 0, "Knuckle blocks a housing bolt")
    return results


def cap_axis(world, wheel_center, rotor_axis):
    """Find the small outboard cap ring in the wheel itself.

    Use the recovered disc normal only to pick a region around its axis
    and choose a sign. The ring plane, center and face station are fitted
    from the wheel, with no prescribed station, angle or cap radius.
    """
    displacement = world - wheel_center
    station = displacement @ rotor_axis
    radius = np.linalg.norm(displacement - station[:, None] * rotor_axis, axis=1)
    near = world[(radius < 0.5) & (station > 0)]
    require(len(near) >= 48, "Missing small wheel face ring")
    # Reject duplicated seam samples before fitting the outermost ring.
    furthest = (near - wheel_center) @ rotor_axis
    ring = np.unique(near[furthest > furthest.max() - 1e-5], axis=0)
    require(len(ring) >= 48, "Truncated wheel cap")
    anchor = ring.mean(axis=0)
    _, values, frame = np.linalg.svd(ring - anchor, full_matrices=False)
    require(values[1] > 0.1 and values[2] < 1e-7, "Nonplanar face ring")
    plane = (ring - anchor) @ frame[:2].T
    a = np.c_[2 * plane, np.ones(len(ring))]
    solution, _, rank, _ = np.linalg.lstsq(a, np.einsum("ij,ij->i", plane, plane), rcond=None)
    require(rank == 3, "Cap circle rank")
    delta = plane - solution[:2]
    angles = np.sort(np.arctan2(delta[:, 1], delta[:, 0]))
    require(np.diff(np.r_[angles, angles[0] + 2 * np.pi]).max() < 0.17, "Incomplete cap arc")
    center = anchor + solution[:2] @ frame[:2]
    distances = np.linalg.norm(ring - center, axis=1)
    normal = frame[2] if frame[2] @ rotor_axis > 0 else -frame[2]
    angle = np.degrees(np.arctan2(np.linalg.norm(np.cross(normal, rotor_axis)), normal @ rotor_axis))
    travel = (center - wheel_center) @ rotor_axis
    residual = np.linalg.norm(center - wheel_center - travel * rotor_axis)
    require(abs(travel - 72.6) < 1e-7 and max(residual, angle) < 1e-7, "Photo cap registration")
    require(abs(distances - 0.1).max() < 1e-7, "Changed wheel cap ring")
    return dict(
        wheelCenterMM=wheel_center.tolist(),
        outwardAxis=rotor_axis.tolist(),
        ringNormal=normal.tolist(),
        ringVertices=len(ring),
        capCenterMM=center.tolist(),
        axialMM=float(travel),
        eccentricityMM=float(residual),
        normalDifferenceDeg=float(angle),
        ringRadiusMM=float(distances.mean()),
    )


def corner(panels, axle, hand):
    side = "L" if hand > 0 else "R"
    name = ("front", "rear")[axle]
    prefix = "wheels." + name + "."
    basis, camber, toe = measured_basis(panels[prefix + "brakes." + side][0].mesh, hand)

    def local(part, keep=lambda p: True):
        points = np.vstack([p.mesh.p for p in panels[part + side] if keep(p)])
        return ((points - origin(axle, hand)) @ basis) * [hand, 1, 1]

    disc = local(prefix + "brakes.")
    zero, _ = fit(disc, np.zeros(2), 139)
    require(np.linalg.norm(zero) < 1e-7, "Rotor center offset")
    pilot = local("hub.flange." if axle == 0 else "bearing.")
    studs = local("hub.stud." if axle == 0 else "hub.rearStud.")
    covers = local(prefix + "covers.")
    ref = recipe(name)["replacement"]
    y0, web = fit(disc, zero, ref["bore"] / 2)
    y1, land = fit(pilot, zero, 35.3)
    require(np.linalg.norm(y0 - y1) < 1e-7 and abs(web.min() - land.min()) < 1e-7, "Pilot registration")
    require(abs(web.max() - 52) < 1e-7 and abs(np.ptp(web) - 7) < 1e-7, "Rotor web")
    # Find each shank and disc bore independently, then compare their centers.
    holes = []
    for angle in np.arange(5) * np.pi * 2 / 5:
        radial = np.array([np.sin(angle), np.cos(angle)])
        center = zero + 57.5 * radial
        stud, pins = fit(studs, center, 6)
        opening, _ = fit(disc, zero + 59 * radial, ref["hole"] / 2)
        cap, base = fit(covers, center, 13.9)
        mismatch = np.linalg.norm(stud - opening)
        difference = ref["hole"] / 2 - 6 - mismatch
        require(abs(mismatch - 1.5) < 1e-6 and difference > 0, "Stud opening")
        require(np.linalg.norm(cap - stud) < 1e-7 and np.linalg.norm(stud - center) < 1e-7, "Nut cover axis")
        holes.append(
            dict(
                studYZ=stud.tolist(),
                discYZ=opening.tolist(),
                centerOffsetMM=mismatch,
                coverEccentricityMM=np.linalg.norm(cap - stud),
                sideDifferenceMM=difference,
                pilotToCoverMM=base.min() - land.max(),
                smoothShankLimitMM=pins.max(),
            )
        )
    wheel = np.vstack([patch.mesh.p for patch in panels[prefix + "wheel." + side]])
    measured = cap_axis(wheel, origin(axle, hand), hand * basis[:, 0])
    report_data = dict(
        alignment=measured,
        rotorYZMM=zero.tolist(),
        camberDeg=camber,
        perSideToeDeg=toe / 2,
        studHoles=holes,
        brakePilotDifferenceMM=ref["bore"] / 2 - 35.3,
        borePilotOffsetMM=np.linalg.norm(y0 - y1),
        coverBaseMM=covers[:, 0].min(),
    )
    if not axle:
        report_data["mounts"] = bolts(panels, side, local, zero)
    else:
        centers = local("bearing.", lambda p: p.label == "Wheel openings")
        for index, t in enumerate(np.arange(5) * np.pi * 2 / 5):
            seat, _ = fit(centers, zero + 57.5 * np.array([np.sin(t), np.cos(t)]), 6.4)
            require(np.linalg.norm(seat - holes[index]["studYZ"]) < 1e-7, "Rear flange holes")
    return report_data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    names = {}
    for side in ("L", "R"):
        for i, axle in enumerate(("front", "rear")):
            names[(side, i)] = ports(axle, side)
    subset = {item for group in names.values() for item in group} | {"knuckle.front.L", "knuckle.front.R"}
    panels = read_groups(args.manifest, ["body", "suspension"], subset)
    require(set(panels) == subset, "Missing wheel study section")
    results = {}
    for (side, i), items in names.items():
        name = ("front", "rear")[i] + side
        results[name] = corner(panels, i, 1 if side == "L" else -1)
        pairs = {}
        for j, a in enumerate(items):
            for b in items[j + 1 :]:
                count = cross(panels[a], panels[b])["pairs"]
                require(count == 0, f"Wheel crossing {a} / {b} with {count} triangle pairs")
                pairs[a + "/" + b] = count
        results[name]["contacts"] = pairs
        print(
            name,
            len(pairs),
            "pairs, 5 wheel bores,",
            len(results[name].get("mounts", [])),
            "front mounting bolts",
        )
    report(args.output, dict(manifestSha256=digest(args.manifest), corners=results))


if __name__ == "__main__":
    main()
