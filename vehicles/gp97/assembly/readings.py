"""Repeatable example measurements on the checked GTP section records.

Save the segment and an interpolation fraction, not a duplicated mesh or a
dimension copied from a label. The browser obtains its points from those
segments again and checks the 3D span before presenting a measurement.
"""

import base64
import gzip

import numpy as np

from ..review.source_check import require
from .cuts import RECORD
from .occupant import RIM_POINTS


class Plane:
    def __init__(self, index, cut, entries, values):
        self.index, self.cut, self.entries, self.values = index, cut, entries, values
        self.data = np.frombuffer(gzip.decompress(base64.b64decode(cut["data"])), RECORD)

    def edges(self, name, finish):
        items = self.cut["traces"][name]
        for row, start, n in items:
            if self.entries[row]["mat"] == finish:
                yield start, self.data["edge"][start : start + n]

    def record(self, label, info, first, last, min_span):
        points = []
        anchors = []
        for index, f in (first, last):
            a, b = self.data["edge"][index]
            p = a + (b - a) * f
            require(0 <= f <= 1 and np.any(a != b), "Invalid sample point")
            points.append(p)
            anchors.append([int(index), float(f)])
        v, w = points
        width = np.abs(v - w)
        center = (v + w) / 2
        half = np.maximum(width * 0.69, min_span / 2)
        self.values.append(
            dict(
                label=label,
                note=info,
                cut=self.index,
                points=anchors,
                lengthMM=float(np.linalg.norm(v - w)),
                box=np.r_[center - half, center + half].tolist(),
            )
        )

    def span(self, name, finish, direction):
        # Either end of a trace may be the high or low position along the selected axis.
        candidates = []
        for start, lines in self.edges(name, finish):
            keep = np.flatnonzero((lines[:, 0] != lines[:, 1]).any(1))
            pts = (lines[keep] @ direction).ravel()
            if not len(pts):
                continue
            for i in [pts.argmin(), pts.argmax()]:
                candidates.append((pts[i], int(start + keep[i // 2]), int(i % 2)))
        return min(candidates)[1:], max(candidates)[1:]

    def cone_edge(self, name, axial):
        # Both tapers end in a flat cap. Select just the two sloping
        # silhouettes and take the outboard endpoint at either extreme.
        points = []
        for start, lines in self.edges(name, "gpZinc"):
            dx, dz = np.abs(lines[:, 1] - lines[:, 0]).T
            for i in np.flatnonzero((dz > 1e-6) & (abs(12 * dx - dz) < 1e-7)):
                for end, (u, z) in enumerate(lines[i]):
                    points.append((u, z, (int(start + i), end)))
        require(bool(points), "No taper section " + name)
        z = [p[1] for p in points]
        require(abs(max(z) - min(z) - axial) < 1e-7, "Taper height " + name)
        anchors = []
        for height in (min(z), max(z)):
            at = [p for p in points if abs(p[1] - height) < 1e-7]
            anchors.append(max(at)[2])
        return anchors

    def across(self, name, finish, axis, position):
        points = []
        for start, lines in self.edges(name, finish):
            a, b = lines.transpose(1, 0, 2)
            crosses = np.flatnonzero((a[:, axis] > position) != (b[:, axis] > position))
            for i in crosses:
                d = b[i] - a[i]
                fraction = (position - a[i, axis]) / d[axis]
                value = a[i, 1 - axis] + fraction * d[1 - axis]
                points.append((value, start + i, fraction))
        require(len(points) > 0, f"Empty section {name}, {position}")
        return min(points)[1:], max(points)[1:]


def examples(table, cuts):
    values = []

    def plane(code, distance):
        i = next(j for j, c in enumerate(cuts) if c["axis"] == code and c["distance"] == distance)
        return Plane(i, cuts[i], table["entries"], values)

    center = plane("X", 0)
    for label, key in [("Windshield", "windshield"), ("Rear glass", "backlight")]:
        center.record(
            label + " chord",
            "Straight span between the fore and aft limits of the dark band on the centerline. The curved surface is longer.",
            *center.span(key, "gloss", [1, 0]),
            300,
        )
    center.record(
        "Roof skin to lining",
        "Vertical section at Y 1630. This includes the modeled space behind the headlining.",
        center.across("headliner", "gpLiner", 0, 1630)[1],
        center.across("quarterRoof", "paint", 0, 1630)[1],
        98,
    )
    center.record(
        "Hood skin to engine cover",
        "At the centerline 300 mm forward of the axle. The outer hood skin omits the inner pressing, pad and movement.",
        center.across("power.coverL67", "s2motorcover", 0, -300)[1],
        center.across("hood", "paint", 0, -300)[0],
        74,
    )
    center.record(
        "Resonator to floor",
        "Vertical section at Y 1450. Shielding, vibration and hot movement are outside this measurement.",
        center.across("rearPipe", "gpTerne", 0, 1450)[1],
        center.across("pan", "gpFloor", 0, 1450)[0],
        155,
    )
    driver = plane("X", 379)
    driver.record(
        "Steering rim",
        "Outer chord along the rim tilt in the driver cut. The plane is 0.25 mm off the modeled column center.",
        *driver.span("steering", "gpLeather", (RIM_POINTS[0] - RIM_POINTS[1])[1:]),
        205,
    )
    driver.record(
        "Seat insert to headliner",
        "Vertical span at Y 1350, through the unoccupied driver seat. Seat position, foam compression and usable headroom are unknown.",
        driver.across("bucketL", "gpInsert", 0, 1350)[1],
        driver.across("headliner", "gpLiner", 0, 1350)[0],
        300,
    )
    for hand, side in (("L", "Left"), ("R", "Right")):
        hub = plane(hand, 0)
        flange = hub.across("hub.flange." + hand, "gpMachined", 1, -44)
        web = hub.across("wheels.front.brakes." + hand, "cast", 1, -44)
        rotor = hub.across("wheels.front.brakes." + hand, "cast", 1, -119)
        hub.record(
            side + " hub flange",
            "Along the aligned spindle at radius 44. The web depth and wheel offset are estimated.",
            *flange,
            68,
        )
        hub.record(
            side + " rotor hat",
            "From the hub face to the estimated wheel mounting plane. The shoulder and web thickness need measurements.",
            *web,
            68,
        )
        hub.record(
            side + " front disc",
            "Outer friction surfaces along the spindle at radius 119. This is the as-modeled nominal extent.",
            *rotor,
            98,
        )
    # Follow the exposed outboard generator of each tapered pin. The true
    # axial height is its projection in this spindle plane. No hidden
    # construction disk at the wide shoulder is needed for the reading.
    for hand, side in (("L", "Left"), ("R", "Right")):
        for station, part, label, axial in [
            (2, "control." + hand, " lower ball stud", 27.0),
            (153, "rack", " outer tie stud", 22.4028),
        ]:
            section = plane(hand, station)
            section.record(
                side + label,
                f"Length along the outboard slope. The axial projection is {axial:.2f} mm. "
                "The small end stops at the estimated ear face. Thread and nut are omitted.",
                *section.cone_edge(part, axial),
                59,
            )
            length = np.hypot(axial, axial / 12)
            require(abs(values[-1]["lengthMM"] - length) < 1e-7, "Check " + label)
    return values
