"""Reproduce the LS1 photo registration. Optional. Does not modify CAD.

Run in an environment with NumPy and SciPy. Pixel residuals quantify
agreement with these landmarks, not feature tolerances or machining error.
"""

import argparse
import json
from pathlib import Path

import landmarks as picks
import numpy as np
import scipy
from casting import datums as d
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation


def rms(e):
    return float(np.sqrt(np.mean(np.square(e))))


def rounded(values, precision=2):
    return np.around(values, precision).tolist()


def optimise(residual, initial, **kwargs):
    result = least_squares(residual, initial, x_scale="jac", **kwargs)
    if not result.success or not np.all(np.isfinite(result.x)):
        raise ValueError(f"Photo registration failed. {result.message}")
    return result.x


def planar(h, points):
    """Pixel to plane, with the final element of a 3 x 3 transform fixed."""
    pts = np.column_stack((points, np.ones(len(points))))
    out = pts @ np.r_[h, 1].reshape((3, 3)).T
    return out[:, :2] / out[:, 2, None]


def features(h, groups):
    return {name: rounded(planar(h, observations), 1) for name, observations in groups.items()}


def deck():
    # Local plane origin is #2 centre. Second axis points aft.
    start = [0.3, 0.008, -230, 0.035, 0.277, -182, 0.0001, -0.00054]

    def errors(h, indices):
        return np.concatenate(
            [
                np.linalg.norm(planar(h, picks.BORE_RIMS[i]) - [0, d.PITCH * i], axis=1) - d.BORE / 2
                for i in indices
            ]
        )

    omit = optimise(lambda h: errors(h, [0, 1, 3]), start)
    h = optimise(lambda h: errors(h, range(4)), start)
    expected = np.array([d.FRONT, d.REAR]) - d.STAGGER
    hits = planar(h, picks.DECK_FEATURES["ends"])[:, 1]
    return {
        "view": "usblock, RH deck, #2 at origin. Rims 2, 4, 6 and 8.",
        "radiusRMSmm": [round(rms(errors(h, [i])), 2) for i in range(4)],
        "withheld6RMSmm": round(rms(errors(omit, [2])), 2),
        "cadEndPlanesMM": rounded(expected, 1),
        "photoMinusCadEndsMM": rounded(hits - expected, 1),
        "featuresMM": features(h, picks.DECK_FEATURES),
    }


def front():
    # Timing face. Penalise moving the cam from the Rottler axis. This
    # method therefore cannot settle a dispute over the cam height.
    def residual(p):
        crank = np.linalg.norm(planar(p[:8], picks.MAIN), axis=1) - d.MAIN_BORE / 2
        cam = np.linalg.norm(planar(p[:8], picks.CAM) - p[8:10], axis=1) - d.CAM_SIZES[0] / 2
        rail = planar(p[:8], picks.RAIL)[:, 1] - d.RAIL
        out = [*crank, *cam, *(2 * rail)]
        for s, pts in zip(d.SIDES, picks.DECKS, strict=True):
            out.extend(planar(p[:8], pts) @ [s / d.R2, 1 / d.R2] - d.DECK)
        return [*out, 2 * p[8], 2 * (p[9] - d.CAM)]

    start = [-0.47, 0, 0.47 * 529, 0, 0.47, -318 * 0.47, 0, 0, 0, 124]
    p = optimise(residual, start, loss="soft_l1", f_scale=1.5, max_nfev=150)
    return {
        "view": "usblock, timing face, crank at origin.",
        "weightedPeakMM": round(float(np.max(np.abs(residual(p)))), 2),
        "inferredCamMM": rounded(p[8:10], 1),
        "featuresMM": features(p[:8], picks.FRONT_FEATURES),
    }


def pose(angles, translation, focal, axes="xyz"):
    angles = Rotation.from_euler(axes, angles, degrees=axes == "xyz").as_rotvec()
    return np.r_[angles, translation, focal]


def project(camera, points, principal):
    local = Rotation.from_rotvec(camera[:3]).apply(points) + camera[3:6]
    return local[:, :2] * camera[6] / local[:, 2:] + principal


def at_depth(camera, pixels, depth):
    """Intersect the rays of view 3 with the selected flange's axial plane."""
    inverse = Rotation.from_rotvec(camera[:3]).inv()
    centre = inverse.apply(-camera[3:6])
    rays = inverse.apply(np.c_[(np.asarray(pixels) - [800, 533]) / camera[6], np.ones(len(pixels))])
    hits = centre + rays * ((-depth - centre[2]) / rays[:, 2:])
    return rounded(-hits[:, :2], 1)


def fit_housing(upper_row, omit=()):
    """Fit the rear and lower attachment points and the three camera poses."""
    cameras = [
        pose([0.07, -0.02, 0], [10, 24, 1325], 3000, "zxy"),
        pose([1.42, -0.98, 0], [0, 18, 1160], 2960, "zxy"),
        pose([-1.52, -0.90, 0], [5, 18, 1160], 3100, "zxy"),
    ]
    # The initial gear-side pattern only seeds a free, 20-coordinate fit.
    guess = [
        (88, 113),
        (-88, 113),
        (139, 46),
        (139, 28),
        (-139, 46),
        (-139, 28),
        (-139, -54),
        (-60, -150),
        (60, -150),
        (120, -122),
    ]
    initial = np.r_[110, -166, np.ravel(guess), np.ravel(cameras)]
    fixed = np.array(d.REAR_BOLTS)
    fixed[[2, 4], 1] = d.DOWEL_Z + upper_row * d.INCH

    def points(p):
        a, z = p[0:2]
        return np.vstack((fixed, [[a, z], [-a, z]], p[2:22].reshape(-1, 2)))

    def residuals(p):
        world = np.c_[-points(p), np.r_[np.full(8, -d.EAR), np.full(10, -d.BELL_DEPTH)]]
        for i, cam in enumerate(p[22:].reshape(-1, 7)):
            obs = np.vstack((picks.RIM[i], picks.GEAR[i]))
            delta = project(cam, world, [800, 533]) - obs
            for j in np.where(obs[:, 0] >= 0)[0]:
                yield (i, int(j)), delta[j]

    def cost(p):
        return np.concatenate([e for ij, e in residuals(p) if ij not in omit])

    p = optimise(cost, initial, max_nfev=250)
    withheld = [np.linalg.norm(e) for ij, e in residuals(p) if ij in omit]
    targets = [*d.GEAR_BOLTS[:3], d.GEAR_PINS[0], d.GEAR_BOLTS[3], d.GEAR_PINS[1], *d.GEAR_BOLTS[4:]]
    return {
        "aboveDowelIN": upper_row,
        "usedCenters": len(cost(p)) // 2,
        "componentRMSpx": round(rms(cost(p)), 2),
        "componentPeakPx": round(float(np.max(np.abs(cost(p)))), 2),
        "withheldEuclideanPx": rounded(withheld),
        "panAndGearMM": rounded(points(p)[6:], 1),
        "rimOutsideMM": at_depth(p[22:29], picks.GEAR_OUTSIDE, d.BELL_DEPTH),
        "openingMM": at_depth(p[22:29], picks.GEAR_INSIDE, d.BELL_DEPTH),
        "approximateOutlineMM": at_depth(p[22:29], picks.MOUTH_OUTSIDE, d.EAR),
        "largestGearToCadCenterMM": round(float(np.max(np.linalg.norm(points(p)[8:] - targets, axis=1))), 2),
    }


def housing():
    return {
        "view": "t56, 3 views. The two pilot centres follow the corresponding side holes.",
        "reference": fit_housing(1.88),
        "comparison": fit_housing(1.68),
        "withheld": fit_housing(1.88, omit=((0, 1), (1, 9), (2, 16))),
    }


def fit_skirt(omit_mount=None):
    """Four photos of the earlier casting. Fix the rail half-spacing at 119 mm."""
    bases = {"bottom": np.eye(3), "side": np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]])}
    cameras = [pose(*obs["guess"]) for obs in picks.SKIRT]
    # Fit variables use the mid-plane of the block instead of #1 station.
    stations = np.arange(-2, 3) * d.PITCH
    start = np.r_[
        162,
        -54,
        38,
        45,
        44,
        68,
        -43,
        -248,
        -140,
        -55,
        54,
        180,
        -248,
        -140,
        -29,
        59,
        140,
        245,
        143,
        120,
        np.ravel(cameras),
    ]

    def world(p):
        x, y, z, deg, inner, outer, cross_z = p[:7]
        angle = np.deg2rad(deg)
        return {
            "mount": [
                (-(x + dz * np.sin(angle)), y + dy, z + dz * np.cos(angle))
                for dz in (-d.MOUNT_DZ / 2, d.MOUNT_DZ / 2)
                for dy in (-d.MOUNT_DY / 2, d.MOUNT_DY / 2)
            ],
            "rail": [(-119, b, d.RAIL) for b in p[7:12]]
            + [(119, b, d.RAIL) for b in p[12:17]]
            + [(p[18], p[17], d.RAIL)],
            "cross": [(-p[19], b, cross_z) for b in stations],
            "cap": [(a, b, -63) for b in stations for a in (-outer, -inner, inner, outer)],
        }

    def residuals(p):
        geometry = world(p)
        views = zip(picks.SKIRT, p[20:].reshape(-1, 7), strict=True)
        for i, (view, camera) in enumerate(views):
            for name, points in geometry.items():
                if name not in view:
                    continue
                transformed = np.array(points) @ bases[view["base"]].T
                delta = project(camera, transformed, view["pp"]) - view[name]
                yield i, name, delta

    def cost(p):
        return np.concatenate(
            [e.ravel() for i, name, e in residuals(p) if i != omit_mount or name != "mount"]
        )

    p = optimise(cost, start, loss="soft_l1", f_scale=5, max_nfev=150)
    omitted = []
    for i, name, e in residuals(p):
        if i == omit_mount and name == "mount":
            omitted.extend(np.linalg.norm(e, axis=1))
    cad = [d.MOUNT_X, d.MOUNT_Y - d.MID, d.MOUNT_Z, np.rad2deg(d.MOUNT_ANGLE)]
    return {
        "componentRMSpx": round(rms(cost(p)), 2),
        "componentPeakPx": round(float(np.max(np.abs(cost(p)))), 2),
        "withheldEuclideanPx": rounded(omitted),
        "absoluteX_midY_Z_angle": rounded(p[:4]),
        "modelMinusInferred": rounded(cad - p[:4]),
        "capHalfWidthsMM": rounded(p[4:6]),
        "crossBoltZmm": round(float(p[6]), 1),
        "railRowsFromMidMM": rounded(p[7:18], 1),
        "rearPortSideXmm": round(float(p[18]), 1),
        "crossBoltXmm": round(float(p[19]), 1),
    }


def skirt():
    return {
        "view": "early, 4 views. X magnitude, Y from midpoint, Z above crank in mm and inclination in degrees.",
        "reference": fit_skirt(),
        "withheld": fit_skirt(3),
    }


def rail_fit(pixels, model):
    """Solve pixel-to-rail homography, minimizing plane distances.

    The linear solution seeds the eight-parameter nonlinear fit. All
    controls are nominal block attachment points, with no covers or ports.
    """
    xy = np.asarray(pixels, dtype=float)
    uv = np.asarray(model, dtype=float)
    # Fix the bottom-right coefficient at one. Each match gives two rows.
    rows = np.zeros((len(xy), 2, 8))
    rows[:, 0, :2] = rows[:, 1, 3:5] = xy
    rows[:, 0, 2] = rows[:, 1, 5] = 1
    rows[:, :, 6:] = -uv[:, :, None] * xy[:, None, :]
    initial, _, rank, _ = np.linalg.lstsq(rows.reshape(-1, 8), uv.ravel(), rcond=None)
    if rank != 8:
        raise ValueError("Unconstrained pan projection")
    return optimise(lambda h: (planar(h, xy) - uv).ravel(), initial)


def pan_registration(picks):
    """Test the handed rail pattern and compare excluded features separately."""
    # Image observations run front to back on the right, then on the left.
    # Sort explicitly, including the offset rear ear on the LH row.
    rail = np.asarray(sorted(d.RAIL_HOLES, key=lambda p: (p[0] > 0, p[1])))
    pixels = np.asarray(picks["rail"])
    h = rail_fit(pixels, rail)
    withheld = []
    for i in range(len(rail)):
        fit = np.arange(len(rail)) != i
        trial = rail_fit(pixels[fit], rail[fit])
        withheld.append(planar(trial, pixels[~fit])[0] - rail[i])

    checks = {}
    for key, target in (
        ("front", d.COVER_FRONT),
        ("rear", d.COVER_REAR),
        ("oil", d.TRANSFER),
        ("extra", [d.RAIL_BLANK]),
    ):
        if key in picks:
            points = planar(h, picks[key])
            errors = points - np.asarray(target[: len(points)])
            checks[key] = {
                "photoMinusCadXYmm": rounded(errors, 1),
                "distanceMM": rounded(np.linalg.norm(errors, axis=1), 1),
            }
            if key in picks.get("ambiguity", {}):
                checks[key]["limitation"] = picks["ambiguity"][key]
    excluded = np.linalg.norm(withheld, axis=1)
    return {
        "view": picks["view"],
        "controls": "Ten shared rail centers. Exclude each in turn. Approximate planar differences only.",
        "railRMSmm": round(rms(np.linalg.norm(planar(h, pixels) - rail, axis=1)), 2),
        "leaveOneOutMM": rounded(excluded, 1),
        "leaveOneOutRMSmm": round(rms(excluded), 2),
        "excludedFeatures": checks,
        # Gasket border and the earlier block. The outside edge of a
        # replacement pan is not assumed identical to either of these.
        "landEdgeXAndForwardOfRearMM": (
            rounded((planar(h, picks["landEdge"]) - [0, d.REAR]) * [1, -1], 1) if "landEdge" in picks else []
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="New JSON report file")
    args = parser.parse_args()
    result = {
        "warning": "Photo registration only. No physical tolerance or installed position established.",
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "deck": deck(),
        "timing": front(),
        "mounts": skirt(),
        "housing": housing(),
        "sump": {key: pan_registration(view) for key, view in picks.PAN_VIEWS.items()},
    }
    with args.report.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
    print("Withheld bore 6 RMS mm", result["deck"]["withheld6RMSmm"])
    for name in ("mounts", "housing"):
        print(
            name,
            "RMS px",
            result[name]["reference"]["componentRMSpx"],
            "omitted centres, Euclidean px",
            result[name]["withheld"]["withheldEuclideanPx"],
        )


if __name__ == "__main__":
    main()
