"""W installation of the Series II joint studies.

Recover the donor cross-sections from the baked transverse offsets and
reuse the native surfaces without resampling. Pose each cup at its own
interface. Recalculate the plain span and flexible boot rings.
"""

import numpy as np
from scipy.spatial.transform import Rotation

from ..datums import TRACK
from ..review.source_check import require
from .craft import OCCUPANTS, X
from .front_specs import placement, recipe
from .pose import installed, rotation
from .power import TRANSLATION


def parts(master, hand):
    key = "cvLeft" if hand > 0 else "cvRightL67"
    fields = master.model["components"][key]
    require(
        fields["wheelSplines"] == 33 and fields["splines"] == (34 if hand > 0 else 39),
        "Unexpected drive configuration",
    )
    for _, mat, idx, info, xyz, faces, tint in master.pieces({key}):
        p = xyz[:, (0, 2, 1)] * [1, -1, 1] + TRANSLATION
        yield "s2" + mat, idx, info["name"].split(" • ")[-1], p, faces, tint


def section_centers(p, hand):
    """Native rings remain in individual X planes, even in the posed reference."""
    x, rings = np.unique(hand * p[:, 0], return_inverse=True)
    centers = np.array([(q.min(0) + q.max(0)) / 2 for q in (p[rings == k, 1:] for k in range(len(x)))])
    return x, centers


def source_line(data, hand):
    """Recover the inherited piecewise linear offsets before installing the joints."""
    series = {
        name: section_centers(p, hand)
        for _, _, name, p, _, _ in data
        if name in ("inner race", "outer race", "CV folds", "inner folds", "shaft")
    }
    xa, ca = series["inner race"]
    xb, cb = series["outer race"]
    start, end = ca[0], cb[-1]
    x, yz = (np.concatenate(group) for group in zip(series["inner folds"], series["CV folds"], strict=True))
    slope, bias = np.polyfit(x, yz, 1)
    norm = slope @ slope
    require(norm > 1e-6, "Source shaft posture")
    a, b = [(pt - bias) @ slope / norm for pt in (start, end)]
    require(xa.min() < a < xa.max() and xb.min() < b < xb.max(), "Check CV centres")

    def center(u):
        return start + np.clip((u - a) / (b - a), 0, 1)[:, None] * (end - start)

    error = max(float(abs(center(v) - q).max()) for v, q in series.values())
    require(error < 0.01, f"Shared CV needs a different reference line ({error})")
    return a, b, center, error


def interpolate_rotations(base, target, fraction):
    relative = (base.inv() * target).as_rotvec()
    return base * Rotation.from_rotvec(np.outer(fraction, relative))


def install(piece, master, hand):
    data = list(parts(master, hand))
    ref = recipe()
    hub = placement(ref)
    plane = TRACK[0] / 2 + hub["knucklePlane"] - ref["estimates"]["pilotTail"]
    a, b, original, residual = source_line(data, hand)
    (race,) = [p for _, _, name, p, _, _ in data if name == "outer race"]
    (shaft,) = [p for _, _, name, p, _, _ in data if name == "shaft"]
    near = min(float((q[:, 0] * hand).min()) for _, _, _, q, _, _ in data)
    e = shaft[:, 0] * hand
    axis = hand * X
    inner = np.r_[hand * a, original(np.array([a]))[0]]
    # Four mm is an estimated axial step at the exposed inboard shoulder.
    seat = plane - 4 - ((race[:, 0] * hand).max() - b)
    outer = installed(seat * axis, 0, hand)
    target = outer - inner
    change = np.linalg.norm(target) - (b - a)
    target /= np.linalg.norm(target)
    turn, _ = Rotation.align_vectors(target, axis)
    scale = 1 + change / np.ptp(e)
    require(0.5 < scale < 1.5 and np.dot(target, axis) > 0.95, "Check joint spans")
    inbound, outbound = Rotation.identity(), Rotation.from_matrix(rotation(0, hand))
    spans = []
    max_radial_error = 0.0
    for mat, idx, name, p, faces, tint in data:
        s = hand * p[:, 0]
        radial = np.column_stack((np.zeros(len(p)), p[:, 1:] - original(s)))
        outboard = s.mean() > (a + b) / 2
        base = outbound if outboard else inbound
        datum, station = (outer, b) if outboard else (inner, a)
        cup = datum + np.outer(s - station, base.apply(axis))
        # Change only the plain length between the two inner boot necks.
        # All collars and both cups retain their axial and radial dimensions.
        if name == "shaft":
            step = change * (s - e.min()) / np.ptp(e)
        elif name == "shoulder":
            step = change * np.clip((s.mean() - e.min()) / np.ptp(e), 0, 1)
        else:
            step = change if outboard else 0.0
        core = inner + np.outer(s - a + step, target)
        if name in ("inner folds", "CV folds"):
            # Interpolate the rubber rings from the race to the shaft.
            t = (s - s.min()) / np.ptp(s)
            if outboard:
                t = 1 - t
            t = t * t * (3 - 2 * t)
            pose = interpolate_rotations(base, turn, t)
            line = cup + t[:, None] * (core - cup)
        elif name in ("shaft", "neck", "boot neck", "35 clamp", "shoulder"):
            pose, line = turn, core
        else:
            pose, line = base, cup
        q = line + pose.apply(radial)
        error = np.linalg.norm(q - line, axis=1) - np.linalg.norm(radial, axis=1)
        max_radial_error = max(max_radial_error, float(abs(error).max()))
        piece.put(mat, q, faces, f"Shared joint {idx[0]}/{idx[1]} · {name}", tint)
        spans.append([*idx, len(p), len(faces)])
    require(max_radial_error < 1e-8, "Unexpected CV radial change")
    center = np.array([hand * plane, 0.0, 0.0])
    shoulder = TRACK[0] / 2 + hub["shaftSeat"] - plane
    stop = shoulder + ref["service"]["shaftNut"]["height"]
    # Pilot diameters and smooth journal are visual choices. Omit unverified
    # tooth form and keep a smooth M27 major envelope through the visual nut.
    stub_axis = rotation(0, hand) @ axis
    stub = installed(center, 0, hand)
    # The 27 mm cylindrical bore on the reimported shaft nut has
    # 547 segments starting on +Y. Use the identical azimuths. Two
    # independently faceted versions of the same nominal cylinder would
    # cross in alternating strips. There is no implied thread clearance.
    span = np.array([
        (-10,24), (-5,27), (-1,28), (0,27), (.5,15.8), (shoulder-4,15.8),
        (shoulder-3,13.5), (stop-.9,13.5), (stop,12.6)
    ])
    theta = hand * np.arange(547) * (2*np.pi/547)
    radial = np.c_[np.zeros_like(theta), np.cos(theta), np.sin(theta)]
    q = (center + span[:,0,None,None] * axis + span[:,1,None,None] * radial)
    piece.skin("gpMachined",installed(q,0,hand),label="33 spline end envelope")
    end = stub + stub_axis * stop
    total = hand * end[0] - near
    compressed = [554.5, 560.0] if hand > 0 else [620.0, 622.0]
    return dict(
        inboardX=hand * near,
        center=inner.tolist(),
        outerCenter=outer.tolist(),
        outerX=end[0],
        sourceFitMM=residual,
        radialRoundTripMM=max_radial_error,
        spanChangeMM=float(change),
        outerTip=end.tolist(),
        outerAxis=stub_axis.tolist(),
        shaftAxis=target.tolist(),
        displaySpanX=total,
        referenceLengths=compressed,
        comparisonOnly=[total - h for h in compressed],
        axialScale=float(scale),
        slices=spans,
    )


def build(studio, master):
    proof = {}
    for hand, side, name in OCCUPANTS:
        note = (
            "34 internal splines. 554.5 and 560 mm replacement lengths."
            if hand > 0
            else "39 male splines. 620 and 622 mm replacement lengths."
        )
        part = studio.part(
            "axle." + side,
            name + " half-shaft",
            "shafts",
            note + " Shared CV shapes, new shaft span. Installed length and plunge unknown.",
            (hand * 528, 0, -87),
            "series",
            "axles",
            "drive",
        )
        proof[side] = install(part, master, hand)
    return proof
