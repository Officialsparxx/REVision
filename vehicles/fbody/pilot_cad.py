"""Native and STEP masters for the loose pilot study. All internal contours estimated."""

import argparse
import math
from pathlib import Path

from . import component, pilot


def masters(api, group):
    if group != "pilot":
        raise ValueError("Expected CT1078 pilot")
    d = pilot.reference()
    k, turn = api.k, api.gp.turned
    r, m, h = d["outside"], d["shoulder"], d["half"]
    t, a, b = d["track"], d["opening"], d["bore"]
    low, high = d["low"], d["high"]
    if not (b < a < t < m < r and -h < low - 1.8 < low < high < h - 4.3):
        raise ValueError("Recheck sleeve and needle lengths")

    def annulus(radius, start, end, internal, probe):
        return dict(
            bounds=(-radius, -radius, start, radius, radius, end),
            holes=[((0, 0, probe), internal)],
            lands=[((0, 0, probe), k.Z, radius)],
        )

    # Two metallic lips are visible at the open end. Reconstruct a sleeve
    # separately so a better section need not replace the rolling elements.
    shell = turn([
        (m + 0.52, -h), (r - 0.55, -h), (r - 0.22, -h + 0.13), (r, -h + 0.45),
        (r, h - 0.38), (r - 0.15, h - 0.14), (r - 0.47, h),
        (a + 0.65, h), (a + 0.23, h - 0.18), (a, h - 0.5), (a, h - 1.15),
        (m, h - 1.15), (m, -h + 0.57), (m + 0.15, -h + 0.19),
    ])
    shell_check = annulus(r, -h, h, m, 0)
    shell_check["lands"].append(((0, 0, h - 0.83), k.Z, a))
    yield "shell", shell, shell_check

    race_end = high + 0.85
    roll = m - 0.04
    lip = -h + 0.35
    race = turn([
        (a + 0.53, lip), (roll - 0.33, lip), (roll - 0.1, lip + 0.13),
        (roll, lip + 0.38), (roll, race_end), (t + 0.28, race_end),
        (t, race_end - 0.28), (t, low - 0.85), (a + 0.17, low - 0.85),
        (a + 0.17, lip + 0.34), (a + 0.28, lip + 0.1),
    ])
    yield "race", race, annulus(roll, lip, race_end, t, 0)

    # The seal stops at the nominal bore. No interference or preload modeled.
    back = h - 1.15
    seal = turn([
        (b + 0.81, race_end), (roll - 0.29, race_end), (roll, race_end + 0.31),
        (roll, back), (a + 0.24, back), (b + 0.31, back - 0.32),
        (b, back - 0.51), (b, back - 0.81), (b + 0.52, back - 1.05),
        (b + 0.72, back - 1.83), (b + 0.37, race_end + 0.53),
    ])
    yield "seal", seal, annulus(roll, race_end, back, b, back - 0.69)

    # Punch every through-window in one operation. The short uncut end
    # bands keep the retainer a single solid. Clearance is illustrative.
    i, o = d["pitch"] - 0.22, d["pitch"] + 0.25
    cap, base = high + 0.72, low - 0.72
    sleeve = turn([(i, base), (o, base), (o, cap), (i, cap)])
    nr = d["radius"]
    slot = k.prism(k.X, i - 0.8, o + 0.8, k.rect(-nr - 0.08, nr + 0.08, low - 0.1, high + 0.1), 0.16)
    apertures = [k.rotate(slot, k.Z, 2 * math.pi * j / d["count"]) for j in range(d["count"])]
    cage = k.cut(sleeve, *apertures)
    cage_check = annulus(o, base, cap, i, cap - 0.3)
    probes = []
    for j in range(2 * d["count"]):
        angle = math.pi * j / d["count"]
        x, y = (d["pitch"] * f(angle) for f in (math.cos, math.sin))
        for z in (low + 0.25, 0, high - 0.25):
            probes.append(((x, y, z), bool(j % 2)))
    yield "cage", cage, dict(**cage_check, samples=probes)

    needle = turn([
        (0, low), (nr - 0.21, low), (nr - 0.06, low + 0.04), (nr, low + 0.19),
        (nr, high - 0.19), (nr - 0.06, high - 0.04), (nr - 0.21, high), (0, high),
    ])
    yield "needle", needle, dict(bounds=(-nr, -nr, low, nr, nr, high), lands=[(k.ZERO, k.Z, nr)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    print(component.save(args.out, "pilot", pilot.metadata, masters))


if __name__ == "__main__":
    main()
