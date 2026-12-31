"""Reproduce the two local GTP nameplate estimates. Source images stay outside the pack."""

import numpy as np
import shapely as sh
from scipy.optimize import root

from ..cameras import photo_view
from ..outline import fair, lift, poly, soft
from ..shape import LANDMARKS, curve, monotone
from .emblems import DOOR_CENTER
from .measure import part

# Frozen rim-only pose in front-hub millimetres. Reproduced and compared to
# the app's cameraFit in verify.mjs. Do not use any body point to fit this pose.
CAMERA = dict(
    eye=[18081.19481445, -8789.67620433, 720.69267984],
    right=[0.48862382751, 0.87249426849, -0.00071179016],
    up=[-0.00345916986, 0.00275304504, 0.9999902274],
    forward=[-0.87248770154, 0.48861659017, -0.00436330928],
    focal=7012.63459205,
)


def us97(points):
    offset = points - CAMERA["eye"]
    scale = CAMERA["focal"] / (offset @ CAMERA["forward"])
    return 830 + scale * (offset @ CAMERA["right"]), 496 - scale * (offset @ CAMERA["up"])


def ca98(points):
    return photo_view(np.array(LANDMARKS["cameras"]["left"]), points, "left").T


def badge_location(tables):
    """Minimize dependence on the global alignment using two local fractions.

    Measure between the two door seams on the nameplate's image row, and
    between the side molding and the upper edge of the lower cladding.
    """
    door = part(tables, "doorFront", "paint")
    sill = monotone(curve("side", "cladding"))
    points = curve("side", "molding_front")
    strip = soft(poly(fair(points[np.argmin(points[:12, 0]) :])).buffer(1), 8)
    readings = {}

    def estimate(project, pixels):
        xs, ys = project(door.p)
        tri = door.t[(door.p[door.t[:, 0], 0] > 0) & (door.p[door.t, 2].min(1) < 300)]
        a, b = tri.ravel(), tri[:, [1, 2, 0]].ravel()
        left, x, right, upper, y, lower = pixels
        observed = np.array([(x - left) / (right - left), (y - upper) / (lower - upper)])

        def ratios(yz):
            station, height = yz
            lo, hi = strip.intersection(sh.LineString([(station, 10), (station, 480)])).bounds[1::2]
            pos = lift(
                np.array([[station, height], [station, (lo + hi) / 2], [station, sill(station)]]), "side"
            )
            pos[:, 0] += [2, 5, 2]  # representative stand-off on the three modeled features
            (u, _, _), (v, top, base) = project(pos)
            selected = (ys[a] - v) * (ys[b] - v) < 0
            i, j = a[selected], b[selected]
            cuts = xs[i] + (v - ys[i]) * (xs[j] - xs[i]) / (ys[j] - ys[i])
            return np.array([(u - cuts.min()) / np.ptp(cuts), (v - top) / (base - top)])

        result = root(lambda yz: ratios(yz) - observed, [725.0, 150.0])
        diff = ratios(DOOR_CENTER) - observed
        if not result.success or abs(diff).max() > 0.02:
            raise ValueError("Review the nameplate readings and surface")
        return dict(
            pixels=pixels,
            ratios=observed.tolist(),
            derivedYZ=result.x.round(1).tolist(),
            modelMinusPhotoFraction=diff.tolist(),
        )

    for name, projection, marks in (
        ("US97page4", us97, [715, 793, 1047, 615, 678, 711]),
        ("CA98page3", ca98, [1182, 1226, 1344, 317, 387, 425]),
    ):
        readings[name] = estimate(projection, marks)
    return dict(estimatedYZ=DOOR_CENTER, readings=readings, cameraUS97=CAMERA)
