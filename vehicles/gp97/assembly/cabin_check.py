"""Re-read the cabin in vehicle coordinates and check selected interfaces.

The inspection eye is a convenient camera, not a driver standard. The transfer
from Transport Canada 97-161 is a comparison with a different sedan.
"""

import argparse
from pathlib import Path

import numpy as np

from ..mesh import Mesh
from ..review.source_check import require
from .audit import coordinates, read_groups, test_pairs
from .clearance import Projection, merged
from .occupant import HORN, RIM_POINTS, SEATS
from .source import report

CABIN = [
    ("gauges", "steering"),
    ("gauges", "dash"),
    ("gauges", "knee"),
    ("steering", "dash"),
    ("steering", "knee"),
    ("steering", "centerStack"),
    ("steering", "shifter"),
    ("steering", "bucketL"),
    ("steering", "beltsFront"),
    ("steering", "cardFront.L"),
    ("bucketL", "console"),
    ("bucketR", "console"),
    ("bucketL", "beltsFront"),
    ("bucketR", "beltsFront"),
    ("beltsFront", "console"),
    ("bucketL", "cardFront.L"),
    ("bucketR", "cardFront.R"),
    ("bucketL", "garnish.L"),
    ("bucketR", "garnish.R"),
    ("bucketL", "rearSeat"),
    ("bucketR", "rearSeat"),
    ("bucketL", "headliner"),
    ("bucketR", "headliner"),
    ("rearSeat", "shelf"),
    ("rearSeat", "garnish.L"),
    ("rearSeat", "cardRear.L"),
    ("beltsRear", "garnish.L"),
    ("beltsRear", "cardRear.L"),
    ("pedals", "carpet"),
    ("dash", "cardFront.L"),
    ("dash", "cardFront.R"),
    ("knee", "cardFront.L"),
    ("knee", "cardFront.R"),
    ("bucketL", "pan"),
    ("bucketR", "pan"),
    ("pedals", "pan"),
    ("bucketL", "shifter"),
    ("bucketR", "shifter"),
    ("bucketL", "cardRear.L"),
    ("bucketR", "cardRear.R"),
    ("bucketL", "beltsRear"),
    ("bucketR", "beltsRear"),
    ("bucketR", "pedals"),
    ("bucketL", "pedals"),
    ("bucketL", "liners.L"),
    ("beltsFront", "pan"),
    ("beltsFront", "cardRear.L"),
    ("carpet", "steering"),
]
GLASS = [
    ("windshield", "headliner"),
    ("insideMirror", "headliner"),
    ("windshield", "dash"),
    ("windshield", "knee"),
    ("windshield", "hud"),
    ("windshield", "gauges"),
    ("backlight", "headliner"),
    ("backlight", "shelf"),
    ("backlight", "rearSeat"),
    ("backlight", "beltsRear"),
    ("heater", "shelf"),
    ("highStop", "shelf"),
    ("headliner", "quarterRoof"),
    ("windshield", "garnish.L"),
    ("backlight", "garnish.L"),
    ("quarterRoof", "garnish.L"),
    ("glass.rear.L", "garnish.L"),
    ("glass.front.L", "garnish.L"),
    ("glass.quarter.L", "garnish.L"),
    ("glass.rear.L", "cardRear.L"),
    ("glass.front.L", "cardFront.L"),
    ("glass.quarter.L", "cardRear.L"),
    ("doorFront.L", "cardFront.L"),
    ("doorRear.L", "cardRear.L"),
    ("doorFront.L", "garnish.L"),
    ("doorRear.L", "garnish.L"),
    ("windshield", "garnish.R"),
    ("backlight", "garnish.R"),
    ("quarterRoof", "garnish.R"),
    ("glass.rear.R", "garnish.R"),
    ("glass.front.R", "garnish.R"),
    ("glass.quarter.R", "garnish.R"),
    ("glass.rear.R", "cardRear.R"),
    ("glass.front.R", "cardFront.R"),
    ("glass.quarter.R", "cardRear.R"),
    ("doorFront.R", "cardFront.R"),
    ("doorRear.R", "cardRear.R"),
    ("doorFront.R", "garnish.R"),
    ("doorRear.R", "garnish.R"),
    ("windshield", "steering"),
    ("backlight", "bucketL"),
    ("backlight", "bucketR"),
    ("glass.front.L", "beltsFront"),
    ("glass.front.R", "beltsFront"),
    ("glass.rear.R", "beltsRear"),
    ("glass.rear.L", "beltsRear"),
    ("insideMirror", "dash"),
    ("insideMirror", "gauges"),
]
EYE = (379, 1340, 745)
INSTRUMENTS = (379, 1200, 690)


def camera(p, eye):
    # Reciprocal depth is affine over each triangle after perspective division.
    x, y, z = (p - eye).T
    require(y.max() < 0, "Expected all points forward of inspection eye")
    return np.c_[x, z, np.full(len(x), 1000)] * (-1000 / y[:, None])


def sight(panels, eye):
    """Trace a regular grid through each actual dial face toward the camera."""
    mesh = merged(s.mesh for name in ("steering", "dash", "knee") for s in panels[name])
    objects = Projection(Mesh(camera(mesh.p, eye), None, mesh.t), 2, -1)
    out = {}
    for label in ("Tach dial", "Speed dial", "Fuel", "Temperature"):
        dial = coordinates(panels["gauges"], label)
        center = (dial.min(0) + dial.max(0)) / 2
        u = np.array([1, 0, 0.0])
        # Recover the face normal from the thinnest principal direction.
        _, axes = np.linalg.eigh(np.cov(dial.T))
        v = np.cross(axes[:, 0], u)
        r = np.ptp(dial[:, 0]) / 2
        a, b = np.indices((61, 61)).reshape(2, -1) / 30 - 1
        disc = a * a + b * b <= 1
        q = center + (u * a[disc, None] + v * b[disc, None]) * r
        distances = objects.first(camera(q, eye))
        out[label] = dict(samples=len(q), visible=int((distances >= 0).sum()))
    return out


def landmarks(panels):
    wheel = coordinates(panels["steering"], "Steering rim")
    fixed = (wheel.max(0) + wheel.min(0)) / 2
    up = RIM_POINTS[0] - RIM_POINTS[1]
    up /= np.linalg.norm(up)
    left = np.array([1, 0, 0.0])
    axis = np.cross(up, left)
    contact = wheel[[np.argmax(wheel @ d) for d in (up, -up, left, -left)]]
    width = float(np.ptp(wheel[:, 0]))
    errors = np.linalg.norm(contact - RIM_POINTS, axis=1)
    require(abs(width - 381) < 1e-6 and errors.max() < 2, "Check outer rim")
    horn = coordinates(panels["steering"], "Pontiac recess")
    delta = horn - HORN
    center = np.array([((delta @ d).max() + (delta @ d).min()) * 0.5 for d in (left, up)])
    cover = np.linalg.norm([*center, (delta @ axis).max()])
    # The rim average is 379.25 left, the single hub reading 379. Keep
    # the module coaxial in X instead of shifting it by a quarter mm.
    require(abs(center[0] - 0.25) < 1e-6 and abs(cover - 0.25) < 1e-6, "Steering hub reference")
    foot = Projection(merged(s.mesh for s in panels["carpet"]), 2, -1)
    anchors = {}
    for hand, name in [(1, "bucketL"), (-1, "bucketR")]:
        seat = SEATS[hand]
        bolt = coordinates(panels[name], "Outer bolt reference")
        crown = bolt[np.abs(bolt[:, 2] - bolt[:, 2].max()) < 1e-6]
        point = (crown.min(0) + crown.max(0)) * 0.5
        require(np.linalg.norm(point - seat.bolt) < 1e-6, "Seat reference")
        foot_delta = -foot.first(np.array([seat.heel, seat.ball]))
        require(np.all(np.isfinite(foot_delta)), "Missing footwell")
        anchors[name] = dict(frontOutboard=point.tolist(), heelDeltaZ=foot_delta[0], ballDeltaZ=foot_delta[1])
    view = sight(panels, EYE)
    close = sight(panels, INSTRUMENTS)
    require(all(d["samples"] == d["visible"] for d in close.values()), "Check the instrument camera")
    require(
        all(view[k]["samples"] == view[k]["visible"] for k in ("Speed dial", "Tach dial")), "Dials hidden"
    )
    return dict(
        center=fixed.tolist(),
        diameter=width,
        rimResiduals=errors.tolist(),
        hornResidual=cover,
        anchors=anchors,
        eye=EYE,
        dials=view,
        closeEye=INSTRUMENTS,
        closeDials=close,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("test", choices=["cabin", "glass", "datums"])
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    groups = {
        "cabin": ["cockpit", "seats", "structure", "trim"],
        "glass": ["body", "seats", "cockpit", "trim"],
        "datums": ["cockpit", "seats", "structure"],
    }[args.test]
    if args.test == "datums":
        results = landmarks(
            read_groups(
                args.inputs, groups, {"steering", "dash", "knee", "gauges", "bucketL", "bucketR", "carpet"}
            )
        )
        report(args.output, results)
        print(results)
        return
    pairs = CABIN if args.test == "cabin" else GLASS
    panels = read_groups(args.inputs, groups, {key for pair in pairs for key in pair})
    results = test_pairs(panels, pairs)
    report(args.output, results)
    hits = {name: r["pairs"] for name, r in results.items() if r["pairs"]}
    print(len(pairs), "interfaces", hits)
    require(not hits, "Review assembly interfaces")


if __name__ == "__main__":
    main()
