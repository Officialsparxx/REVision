"""Read the two front ball and steering joints in the installed coordinate system.

Use full rings from decoded patches. Keep the prior nonconcentric study as
a negative control. Absolute joint locations and taper dimensions are estimates.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from ..mesh import unit
from .audit import read_groups
from .source import digest, report, require


def rings(parts, side, label, count, size, finish=None):
    items = [
        patch.mesh.p
        for patch in parts
        if patch.label == label
        and (finish is None or patch.finish == finish)
        and len(patch.mesh.p) == count * size
        and patch.mesh.p[:, 0].mean() * side > 0
    ]
    require(len(items) == 1, f"Unexpected {label} count {len(items)}")
    p = items[0].reshape(count, size, 3)
    centers = p.mean(axis=1)
    radii = np.linalg.norm(p - centers[:, None, :], axis=2)
    require(np.ptp(radii, axis=1).max() < 1e-7, f"Out of round {label}")
    return centers, radii.mean(axis=1)


def register(stem, bore, pivot):
    """Compute offset at each stud end and where it overlaps the modeled bore."""
    p, q = stem
    u, v = bore
    axis = unit(v - u)
    direction = unit(q - p)
    angle = np.degrees(np.arctan2(np.linalg.norm(np.cross(direction, axis)), abs(direction @ axis)))

    def distance(pts):
        return np.linalg.norm(np.cross(np.asarray(pts) - u, axis), axis=-1)

    a, b = (stem - u) @ axis
    start, end = max(min(a, b), 0.0), min(max(a, b), np.linalg.norm(v - u))
    require(end - start > 10, "No useful stud overlap")
    points = p + ((np.array([start, end]) - a) / (b - a))[:, None] * (q - p)
    return dict(
        studMM=stem.tolist(),
        boreMM=bore.tolist(),
        nominalPivotMM=pivot.tolist(),
        pivotAxisErrorMM=float(distance(pivot)),
        mismatchDeg=float(angle),
        endOffsetMM=distance(stem).tolist(),
        overlapLengthMM=float(end - start),
        maxOverlappingOffsetMM=float(max(distance(points))),
    )


def mating(pin, radii, bore, seat, expected):
    p, q = pin
    length = np.linalg.norm(q - p)
    z = (bore - p) @ unit(q - p)
    error = abs(radii[0] + z * (radii[1] - radii[0]) / length - seat)
    taper = 2 * (radii[0] - radii[1]) / length
    require(np.max(abs(2 * radii - expected)) < 1e-7, "Replacement end diameters")
    require(abs(taper * 6 - 1) < 1e-7, "Nominal taper")
    require(z.min() > 0 and abs(z.max() - length) < 1e-7, "Cone seating extent")
    require(max(error) < 1e-7, "Cone radius disagreement")
    return dict(
        diametersMM=(2 * radii).tolist(),
        seatDiametersMM=(2 * seat).tolist(),
        lengthMM=float(length),
        diameterPerLength=float(taper),
        maxNominalRadiusErrorMM=float(max(error)),
    )


def assess(parts, side, before):
    tag = "L" if side == 1 else "R"
    arm = parts["control." + tag]
    gear = parts["rack"]
    knuckle = parts["knuckle.front." + tag]
    tower = parts["tower.front." + tag]
    strut = parts["strut.front." + tag]
    ball_stem, bs = rings(arm, side, "Joint stem", 2, 36)
    tie_stem, ts = rings(gear, side, "Joint stem", 2, 36)
    ball_bore, bb = rings(knuckle, side, "Ball stud bore", 2, 72)
    tie_boss, tb = rings(knuckle, side, "Tie stud bore", 6, 72)
    socket, _ = rings(arm, side, "Socket", 4, 72)
    aft, _ = rings(arm, side, "Aft pivot", 4, 48, "gpSteel")
    upper, _ = rings(tower, side, "Tower dome", 17, 120)
    rod, _ = rings(strut, side, "Rod", 2, 48)
    ball_boot, _ = rings(arm, side, "Joint seal", 5, 56)
    tie_boot, _ = rings(gear, side, "Joint seal", 5, 56)
    ball, tie = ball_boot[2], tie_boot[2]
    joint = register(ball_stem, ball_bore, ball)
    steering = register(tie_stem, tie_boss[[0, -1]], tie)
    if not before:
        joint["cone"] = mating(ball_stem, bs, ball_bore, bb, [19.5, 15])
        steering["cone"] = mating(tie_stem, ts, tie_boss[[0, -1]], tb[[0, -1]], [16.002, 12.2682])
    # Top face is 4 mm above the construction center along the strut.
    # These are model definitions, not inferred photographic dimensions.
    direction = unit(rod[-1] - rod[0])
    mount = upper[7] - 4 * direction
    require(
        np.linalg.norm(np.cross(mount - rod[0], direction)) < 1e-7
        and np.linalg.norm(upper[7] - upper[8]) < 1e-7,
        "Tower registration",
    )
    caster = np.degrees(np.arctan2(mount[1] - ball[1], mount[2] - ball[2]))
    height = aft.mean(axis=0)[2] - socket[0, 2]
    return dict(
        ball=joint,
        tie=steering,
        upperCenterMM=mount.tolist(),
        socketBaseMM=socket[0].tolist(),
        aftSleeveCenterMM=aft.mean(axis=0).tolist(),
        casterDeg=float(caster),
        trimZMM=float(height),
    )


def inspect(source, output, before):
    folder = source.parent / json.loads(source.read_bytes())["suspension"]
    pieces = {"rack", "control.L", "control.R"}
    pieces.update(f"{part}.front.{side}" for part in ("tower", "strut", "knuckle") for side in ("L", "R"))
    data = read_groups(source, ["suspension"], pieces)
    results = {tag: assess(data, sign, before) for tag, sign in [("L", 1), ("R", -1)]}
    for key, corner in results.items():
        print(key, "caster", round(corner["casterDeg"], 6), "Z", round(corner["trimZMM"], 6))
        require(
            abs(corner["casterDeg"] - 3.02) < 1e-7 and abs(corner["trimZMM"] - 46.3) < 1e-7,
            "Static references",
        )
        for kind in ("ball", "tie"):
            item = corner[kind]
            angle, offset = item["mismatchDeg"], item["maxOverlappingOffsetMM"]
            print(kind, "angle", angle, "maximum centerline offset", offset, flush=True)
            require(item["pivotAxisErrorMM"] < 1e-7, "Different pivot")
            if before:
                require(abs(angle - 0.94) < 1e-7 and offset > 0.4, "Expected prior angular error")
            else:
                require(angle < 1e-7 and offset < 1e-7, "Stud registration")
    report(
        output,
        dict(
            manifestSha256=digest(source),
            suspension=digest(folder / "index.json"),
            baseline=before,
            corners=results,
        ),
    )


if __name__ == "__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("manifest", type=Path)
    cmd.add_argument("output", type=Path)
    cmd.add_argument("--prior", action="store_true")
    args = cmd.parse_args()
    inspect(args.manifest, args.output, args.prior)
