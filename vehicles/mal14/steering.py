"""Parked wheel, pads, button pods and stalks. No steering kinematics.

Outer size and grip circumference use a secondary MY14 reference. A
round grip section is a reconstruction. The tilt, hub, column and trim
shape are visual controls only, including the airbag cover.
"""

import numpy as np

from .applications import MM, value
from .cabin_tools import Panel, beads, cushion
from .geometry import angles, bezier, rounded, span, xyz
from .indicia import legend
from .marks import emblem
from .openings import across, polygon

DRIVER = 384
WHEEL_Y = 970
WHEEL_Z = 817
SINE = 0.375
COSINE = np.sqrt(1 - SINE**2)
HAND_RADIUS = MM * value("handwheel", "in") / 2
GRIP = MM * value("handGrip", "in") / (2 * np.pi)
CENTER = HAND_RADIUS - GRIP


def wheel(u, v, d=0):
    return xyz(DRIVER - u, WHEEL_Y - v * SINE + COSINE * d, WHEEL_Z + COSINE * v + SINE * d)


def grip(t, a, plus=0):
    r = CENTER + (GRIP + plus) * np.cos(a)
    return wheel(r * np.cos(t), r * np.sin(t), (GRIP + plus) * np.sin(a))


def rim(m):
    # Shared grip surface with a material override for the leather rim.
    with m.choice("rimCover", "molded"):
        s = angles(320)[:, None]
        m.grid("steering", "handwheel.grip", "soft", grip(s, angles(44)), loop=True, wrap=True, paired=False)
    a = angles(44)
    for degrees in [38, 142, 222, 318]:
        m.bead(
            "steering",
            "handwheel.joint",
            "gap",
            grip(np.deg2rad(degrees), a, 0.08),
            0.72,
            closed=True,
            paired=False,
        )
    with m.choice("rimCover", "wrapped"):
        for low, hi in [(18, 162), (198, 247), (293, 342)]:
            arc = np.deg2rad(span(low, hi, 155))
            m.bead("steering", "handwheel.seam", "gap", grip(arc, 3.03, 0.05), 0.86, n=8, paired=False)
            beads(m, "steering", "handwheel.lace", "thread", grip(arc, 2.94, 0.14), 0.35, steps=hi - low)


def spoke(m):
    p = Panel(m, "steering", wheel)
    left = bezier(
        (0, -161),
        (47, -160),
        (58, -159, 73, -74, 95, -54),
        (108, -42, 143, -36, 163, -26),
        (164, 24),
        (156, 47, 131, 53, 104, 54),
        (0, 54),
    )
    trim = bezier(
        (0, -160),
        (39, -157),
        (51, -156, 61, -72, 89, -51),
        (100, -42, 140, -36, 162, -24),
        (162, -10),
        (106, -25, 85, -22, 73, -45),
        (61, -68, 46, -143, 34, -146),
        (0, -147),
    )
    p.inlay("spoke.cast", "soft", across(left), -25, 37, 4)
    p.inlay("spoke.rise", "satin", across(trim), 8, 13, 3)
    for sign in (-1, 1):
        for line, r, d in [(trim[:62], 3.1, 19), (trim[62:], 2.6, 19)]:
            p.stroke("spoke.edge", "satin", line * [sign, 1], d, r, n=12)
    p.inlay(
        "spoke.lower",
        "softEdge",
        across(bezier((0, -145), (35, -143), (45, -137, 59, -70, 74, -44), (0, -46))),
        11.5,
        3,
    )
    p.pad("spoke.recess", "gap", 0, -92, 28, 25, 16, r=11, height=8)
    # The central cover is a nested set of soft trapezoids. The bevel
    # remains local to the handwheel, including its tilted emblem.
    c, s = np.cos(angles(120)), np.sin(angles(120))
    shape = (abs(c) ** 3.4 + abs(s) ** 3.4) ** (-1 / 3.4)
    c, s = c * shape, s * shape
    rings = [
        wheel(c * (72 + 12 * s) * u, -13 + s * 81 * u, d)
        for u, d in [(1.01, -12), (1, 9), (0.991, 18), (0.956, 25), (0.87, 30), (0.68, 33), (0.4, 34.5)]
    ]
    m.grid("steering", "driver.cover", "slate", np.stack(rings), loop=True, paired=False, flip=True)
    m.cap("steering", "driver.cover", "slate", rings[-1], [0, 1, 0.3], paired=False, center=wheel(0, -13, 35))
    m.bead("steering", "driver.detail", "soft", rings[3], 1.07, paired=False, closed=True)
    # Slightly recessed decorative outline following the airbag cover.
    edge = wheel(c * (54 + 9 * s), -9 + s * 61, 31.75 - 0.19 * s)
    m.bead("steering", "driver.outline", "softEdge", edge, 0.92, paired=False, closed=True)
    emblem(m, "steering", "driver.bowtie", lambda u, v, d: wheel(u, v + 8, d + 35), 63)
    legend(p, "driver.stamp", "AIRBAG", 0, -40, 34.82, 3.75, mat="softEdge")
    for x in (-7, 7):
        p.stroke("driver.stamp", "softEdge", np.array([[x - 1, -32], [x, -30], [x + 1, -32]]), 34.71, 0.47)


def pod(m, side):
    # Separate left cruise and right audio controls with a common outline.
    p = Panel(m, "steering", lambda u, v, d: wheel(side * u, v, d), flip=side < 0)
    region = polygon(rounded([(69, -25), (151, -7), (145, 17), (125, 39), (79, 38)], 9))
    p.inlay("pods", "gap", region, 10, 10)
    p.border("pods", "brushed", region, 20, 1.83)
    inner = region.buffer(-3)
    p.inlay("pods", "control", inner, 19, 4)
    p.inlay("pods", "piano", polygon(rounded([(93, -15), (115, -10), (113, 35), (92, 35)], 5)), 22, 3)
    p.pad("pods.roller", "soft", 103, 12, 15, 20, 28, r=3.3, height=7, bevel=2.1)
    for y in [6, 9, 12, 15, 18]:
        p.pad("pods.rib", "softEdge", 103, y, 13, 1.6, 28.64, r=0.68, height=2)
    # Printed legends should still read from left to right when viewed
    # from behind the steering wheel. The switches themselves are handed.
    ink = Panel(m, "steering", wheel)
    if side < 0:
        legend(ink, "cruise.caption", "RES+", -102, 27, 25.34, 3.24)
        legend(ink, "cruise.caption", "SET-", -102, -4, 25.34, 3.24)
        for x, y in [(84, 20), (132, 5)]:
            p.arc("cruise.icon", "label", x, y, 4.67, 23.68, start=-19, end=204, size=0.68, n=21)
            p.stroke("cruise.icon", "label", [(x + 3, y + 4), (x, y)], 23.68, 0.59)
        p.stroke("cruise.icon", "label", [(128, 2), (135, 2)], 23.7, 0.52)
    else:
        legend(ink, "audio.caption", "SRC", 103, 12, 29.77, 2.79)
        for s, y in [("+", 19), ("-", 3)]:
            legend(ink, "audio.caption", s, 129, y, 23.67, 5)
        for j in [-1, 1]:
            p.stroke(
                "audio.icon", "label", [[99, 11 + j * 15], [103, 11 + j * 19], [107, 11 + j * 15]], 25.6, 0.72
            )
        p.stroke(
            "audio.icon", "label", [(84, 22), (80, 20), (81, 16), (85, 13), (89, 13), (90, 15)], 23.67, 0.86
        )
        p.arc("audio.icon", "label", 87, 19, 4, 23.69, start=-5, end=93, n=12, size=0.59)
        p.stroke("audio.icon", "label", [(80, -4), (84, -1), (88, -4)], 23.67, 0.81)


def column(m):
    p = Panel(m, "column", wheel)
    p.circle(
        "shaft.cover", "soft", 0, 0, [(73, -265), (74, -159), (76, -77), (71, -54), (59, -43), (45, -43)]
    )
    p.circle("shaft.break", "gap", 0, 0, [(58, -45), (58, -40), (55, -37), (49, -37)])
    p.circle("shaft.hub", "control", 0, 0, [(47, -40), (51, -33), (55, -22), (63, -9)])
    p.pad("lock.body", "soft", 78, 2, 50, 51, -123, r=13, height=35)
    p.circle("lock.surround", "bright", 80, 3, [(20, -128), (20, -120), (17, -118), (14, -119)])
    p.circle("lock.center", "control", 80, 3, [(14, -121), (13, -117), (11, -117)])
    p.pad("lock.slot", "gap", 80, 3, 2.8, 15, -116, r=1, height=3)
    for side in [-1, 1]:

        def stalk(a, b, s, side=side):
            return wheel(side * s, b + 44 + 0.108 * s, -105 + 0.21 * s + a)

        name = "turn" if side < 0 else "wiper"
        for part, r0, r1, t0, t1, shade in [
            ("rod", 11, 8, 42, 106, "soft"),
            ("switch", 11, 13, 95, 121, "control"),
            ("ring", 14, 14, 121, 151, "softEdge"),
            ("step", 14, 14, 151, 153, "gap"),
            ("grip", 14, 15, 153, 186, "control"),
            ("cap", 14, 13, 186, 190, "brushed"),
            ("cap", 13, 11, 190, 192, "soft"),
        ]:
            cushion(
                m,
                "column",
                name + "." + part,
                shade,
                [(0, 0, t0, r0, r0), (0, 0, t1, r1, r1)],
                power=2,
                count=32,
                frame=stalk,
                front=[-side, 0, 0],
                flip=side > 0,
            )
        for j in range(5):
            x = 124 + 5 * j
            m.bead(
                "column",
                name + ".ticks",
                "label",
                stalk(14.14, np.array([-1.5, j + 0.5]), x),
                0.44,
                paired=False,
                n=6,
            )


def steering(m):
    column(m)
    rim(m)
    spoke(m)
    pod(m, -1)
    pod(m, 1)
