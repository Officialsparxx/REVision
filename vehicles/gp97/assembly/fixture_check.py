"""Measure installed hardware from the saved points, independently of CAD constraints.

A nominal length, an axial interval, a concentric model bore and a physical
fit are different observations. The smooth shanks in the study prove no
engagement, assembly order, bushing preload or tool access. Units are mm.
"""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..mesh import unit
from .audit import coordinates, read_groups
from .source import digest, report, require

# GM code, nominal diameter, length, quantity, intervening ports.
# A nut is also checked on every shaft. Count exact bores, including
# the separate tabs and the thin-walled sleeves of the four-piece stacks.
SCHEDULE = {
    "10247637": (14, 82, 8, {"Clamp bore": 3}),
    "22657664": (14, 80, 4, {"Pivot tab bore": 2, "Inboard lateral pivot": 1}),
    "11516464": (
        14,
        223,
        2,
        {"Spindle rod boss bore": 1, "Outboard lateral pivot": 2, "Rod washer study": 2},
    ),
    "22656154": (12, 92, 2, {"Trailing arm pivot": 1, "Body bracket bore": 2}),
    "11517986": (
        16,
        90,
        2,
        {"Trailing arm pivot": 1, "Trailing arm lug bore": 1, "10268814 washer study": 1},
    ),
    "11588749": (10, 85, 2, {"Engine mount strut eye": 1, "Mounting bracket bore": 2}),
    "11516667": (10, 100, 2, {"Engine mount strut eye": 1, "Mounting bracket bore": 2}),
}


@dataclass
class Axis:
    start: np.ndarray
    direction: np.ndarray
    length: float
    radius: float

    @classmethod
    def from_rings(cls, ends):
        p, q = ends.mean(axis=1)
        radial = np.linalg.norm(ends[0] - p, axis=1)
        require(np.ptp(radial) < 1e-7, "Out-of-round shank")
        return cls(p, unit(q - p), np.linalg.norm(q - p), radial.mean())

    def locate(self, rings):
        c = rings.mean(axis=1)
        s = (c - self.start) @ self.direction
        off = c - self.start - s[:, None] * self.direction
        p = rings - self.start
        radial = np.linalg.norm(np.cross(p, self.direction), axis=2)
        return dict(
            axial=sorted(s.tolist()),
            offsetMM=np.linalg.norm(off, axis=1).max(),
            radiusMM=radial.min(),
            runoutMM=np.ptp(radial),
            radialDifferenceMM=radial.min() - self.radius,
        )


def bore(part, rows=2):
    p = part.mesh.p.reshape(rows, -1, 3)
    return p[[0, -1]]


def check_shanks(panels):
    bores = defaultdict(list)
    shanks = []
    for name, parts in panels.items():
        for part in parts:
            label = part.label
            if label.endswith(" nominal shank") and len(part.mesh.p) == 168:
                shanks.append((name, label.split()[0], part))
            elif label.endswith(" bore"):
                bores[label].append((name, bore(part)))
            elif part.finish == "gpSteel" and label in {
                "Trailing arm pivot",
                "Inboard lateral pivot",
                "Outboard lateral pivot",
                "Engine mount strut eye",
                "Rod washer study",
                "10268814 washer study",
            }:
                bores[label].append((name, bore(part, 4)))
    counts = Counter(code for _, code, _ in shanks)
    require(counts == {k: v[2] for k, v in SCHEDULE.items()}, "Nominal shank inventory")
    results = []
    used = set()
    for name, code, part in shanks:
        d, length, _, expected = SCHEDULE[code]
        axis = Axis.from_rings(bore(part, 3))
        require(abs(axis.length - length) < 1e-7 and abs(axis.radius * 2 - d) < 1e-7, f"Shank of {code}")
        ports = []
        for label, quantity in {**expected, code + " nut envelope bore": 1}.items():
            found = 0
            for i, (key, section) in enumerate(bores[label]):
                data = axis.locate(section)
                if data["offsetMM"] > 1e-6 or data["axial"][0] < -1e-6 or data["axial"][1] > length + 1e-6:
                    continue
                require(data["radialDifferenceMM"] > 0 and data["runoutMM"] < 1e-6, f"Bore of {code}")
                require((label, i) not in used, f"Repeated {label}")
                used.add((label, i))
                found += 1
                ports.append(dict(part=key, label=label, **data))
            require(found == quantity, f"{name} {code} {label} has {found} bores, expected {quantity}")
        results.append(
            dict(
                part=name,
                gm=code,
                diameterMM=2 * axis.radius,
                lengthMM=axis.length,
                start=axis.start.tolist(),
                direction=axis.direction.tolist(),
                ports=ports,
            )
        )
    return results


def check_links(panels):
    def matched(axis, name, label, count):
        candidates = [axis.locate(bore(part, count)) for part in panels[name] if part.label == label]
        matches = [item for item in candidates if item["offsetMM"] < 1e-6]
        require(len(matches) == 1, f"{name} {label} does not register")
        hit = matches[0]
        require(
            0 < hit["radialDifferenceMM"]
            and hit["runoutMM"] < 1e-7
            and 0 <= hit["axial"][0] < hit["axial"][1] <= axis.length + 1e-6,
            f"Link span {name}",
        )
        return hit

    result = {}
    for side, sign in [("L", 1), ("R", -1)]:

        def axes(key, label, points):
            return [
                Axis.from_rings(bore(p))
                for p in panels[key]
                if p.label == label and len(p.mesh.p) == points and p.mesh.p[0, 0] * sign > 0
            ]

        (front,) = axes("bar.front", "End link shaft study", 104)
        rear = axes("bar.rear", "M10 link stud study", 96)
        upper, lower = sorted(rear, key=lambda a: -abs(a.direction[0]))
        # Both shank studies begin 22 mm out from their socket centers.
        separation = np.linalg.norm(upper.start - 22 * upper.direction - lower.start + 22 * lower.direction)
        require(abs(separation - 7.086 * 25.4) < 0.1, "Rear end link length")
        result[side] = dict(
            frontEye=matched(front, "bar.front", "Front link eye", 6),
            frontArm=matched(front, "control." + side, "Drawn hole", 2),
            rearTab=matched(upper, "strut.rear." + side, "Stabilizer tab bore", 2),
            rearEye=matched(lower, "bar.rear", "Rear link eye", 4),
            rearSocketSpanMM=separation,
        )
    return result


def check_bracket(panels):
    """Compare separate parts. The transmission master has blind visual pads."""
    rim = coordinates(panels["power.sideCover"], "4T65-E • pad rim").reshape(-1, 192, 3)
    rings = coordinates(panels["brackets"], "Transmission bracket seat").reshape(-1, 384, 3)
    stems = [
        p.mesh.p.reshape(4, 48, 3)
        for p in panels["brackets"]
        if p.label == "10412062 visible portion" and len(p.mesh.p) == 192
    ]
    require(len(rim) == len(rings) == len(stems) == 4, "MN7 bracket pad count")
    mounts = rings.mean(axis=1)
    result = []
    used = set()
    for pad in rim:
        center = pad[pad[:, 0] == pad[:, 0].max()].mean(axis=0)
        off = np.linalg.norm(mounts[:, 1:] - center[1:], axis=1)
        i = int(off.argmin())
        require(i not in used and off[i] < 1.0e-7, "Cover pad registration")
        used.add(i)
        gap = rings[i, :, 0].min() - center[0]
        require(abs(gap) < 1.0e-9, "Bracket does not meet raised ring")
        shaft = min(stems, key=lambda p: np.linalg.norm(p.mean(axis=(0, 1))[1:] - center[1:]))
        seat = Axis.from_rings(shaft[:2]).locate(rings[i].reshape(6, 64, 3)[[0, -1]])
        require(seat["offsetMM"] < 1e-7 and abs(seat["radialDifferenceMM"] - 0.45) < 1e-6, "Bracket stem")
        result.append(dict(sourceCenterMM=center.tolist(), offsetMM=off[i], gapMM=gap, shank=seat))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    panels = read_groups(args.manifest, ["suspension"])
    panels.update(read_groups(args.manifest, ["power"], ["power.sideCover"]))
    shanks = check_shanks(panels)
    links = check_links(panels)
    bracket = check_bracket(panels)
    bores = [p for bolt in shanks for p in bolt["ports"]]
    summary = dict(
        bolts=len(shanks),
        ports=len(bores),
        maxAxisErrorMM=max(p["offsetMM"] for p in bores),
        endLinks=len(links) * 2,
        coverSeats=len(bracket),
        maxBracketGapMM=max(abs(f["gapMM"]) for f in bracket),
    )
    report(
        args.output,
        dict(
            manifestSha256=digest(args.manifest), summary=summary, shanks=shanks, links=links, bracket=bracket
        ),
    )
    print(summary)


if __name__ == "__main__":
    main()
