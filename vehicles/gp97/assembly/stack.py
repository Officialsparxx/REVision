"""Optional CD/EQ receiver, climate controls and the three center outlets.

Patterns and legends follow the control photos in the 1997 handbook. Knob
sizes, fasteners, register depth and the positions on the carrier are estimates.
"""

import numpy as np

from cabin.riviera97.surfaces import circle, rounded
from cabin.riviera97.typeface import numeric

from .craft import Z, face_at
from .instruments import BLACK, BONE, GHOST, SIGNAL, information, polar, radial


def button(f, x, y, w, h, legend, height=2.6, z=0):
    f.key("Recess", "gpWelt", x, y, w, h, 2.3, z, z + 0.9, 0.38)
    f.key("Pushbutton", "gpRubber", x, y, w - 1, h - 1, 2, z + 0.55, z + 4.25, 1)
    if legend:
        f.print(legend, x, y, z + 4.35, height, 0.61, BONE, 0.123)


def receiver(f):
    f.key("Receiver body", "gpSteel", 0, 0, 188, 78, 3, -169, -3, 1)
    f.key("Radio surround", "gpVinyl", 0, 0, 216, 95, 7, -19, 1, 3)
    f.key("Faceplate", BLACK, 0, 0, 209, 89, 4, 0.8, 3.5, 1)
    p = f.offset(0, 0, 3.55)
    # Allow a full-sized 120 mm disc through the visible slot.
    p.key("CD trim", "gpRubber", 24, 34, 132, 14, 4, 0, 1.55, 0.52)
    p.key("Disc entry", "gpDeep", 24, 34, 124, 4, 1.88, 1.52, 1.8, 0.1)
    p.stroke("Felt shutter", "gpDormant", [(-36, 34), (84, 34)], 1.86, 0.72)
    p.key("Radio display", "gpWelt", -72, 28, 54, 25, 4, 0, 1.1, 0.5)
    p.key("Display well", BLACK, -72, 28, 50, 21, 3, 0.95, 1.36, 0.2)
    numeric(p, "12:00", -72, 28, 1.56, 10.8, finish=SIGNAL, ghost=False)
    p.flat("Radio lens", "gpLens", rounded(-72, 28, 50, 21, 3), 1.69)
    button(p, -85, 7.1, 26, 13, "AM FM")
    button(p, -58, 7.1, 26, 13, "CD PLAY")
    p.cap("Power reveal", "gpVinyl", -81, -22, 17, 0, 2.4)
    p.revolve(
        "Volume grip", "gpRubber", -81, -22, [(1, 14.5), (3, 15.3), (13, 15.1), (14, 14.5), (15, 12.2)], 84
    )
    p.cap("Volume cap", "gpRubber", -81, -22, 12.4, 14.3, 15.4)
    for a in np.linspace(0, 360, 42, endpoint=False):
        radial(p.offset(-81, -22), "gpWelt", a, 12.9, 14.2, 14.92, 0.53)
    p.print("VOL", -81, -22, 15.5, 3.3, 0.58, BONE)
    for i, label in enumerate(("SEEK", "TUNE")):
        y = 15 - 16 * i
        button(p, -32, y, 23.7, 14.6, label)
        for sign in [-1, 1]:
            p.flat(
                "Tune step",
                BONE,
                np.array([[0, 1.3], [-2, -0.82], [2, -0.82]]) * sign + [-32, y + 4.1 * sign],
                4.39,
            )
    p.cap("Recall", "gpRubber", -33, -25, 9.7, 0, 6, 1.2)
    p.print("RECALL", -33, -25, 6.1, 2.35, 0.59, BONE)
    for i, label in enumerate(("1 PREV", "2 NEXT", "3 RDM", "4", "5 REV", "6 FWD")):
        button(p, -7 + (i % 2) * 23.3, 13 - 19 * (i // 2), 22.6, 17.9, label, 2.59)
    button(p, 44, 17.1, 29, 12, "EJECT")
    button(p, 80, 17.1, 40, 12, "SCAN")
    # Seven independent slots and tabs, stored flat.
    for i in range(7):
        x = 36 + i * 9.42
        p.key("EQ slot", "gpWelt", x, -4, 4, 23, 1, 0, 1.1, 0.28)
        p.key("EQ slider", "gpVinyl", x, -4, 8.3, 5.5, 1.3, 1, 6.9, 1.0)
        p.stroke("Slider index", BONE, [(x - 3, -4), (x + 3, -4)], 7.08, 0.67)
        for y in (-14, -9, 1, 6):
            p.stroke("EQ scale", "gpSilverInk", [(x - 3.6, y), (x - 2.6, y)], 0.29, 0.6)
    for i, name in enumerate(("BAL", "FADE")):
        x = 39 + 19 * i
        p.cap(name, "gpRubber", x, -27, 7.62, 0, 7, 1)
        p.print(name, x, -27, 7.14, 2.56, 0.58, BONE)
    for x, name in ((77, "HR"), (92, "MIN")):
        button(p, x, -27, 14, 11, name, 2.1)
    p.print("DELCO", -56, -33, 0.22, 2.6, 0.72, "gpSilverInk")


def knob(f, a):
    f.cap("Knob seat", BLACK, 0, 0, 21.1, -0.1, 1, 0.4, 88)
    f.revolve("Selector", "gpRubber", 0, 0, [(0.8, 19.5), (4, 19.1), (13, 17.7), (17, 16.6), (18, 14.2)], 80)
    f.cap("Knob crown", "gpVinyl", 0, 0, 14.3, 17, 18.6, 0.64)
    g = f.offset(0, 0, 17, a - 90)
    g.key("Selector grip", "gpRubber", 0, 0, 11, 34, 5, -3, 11, 4)
    g.key("Index", BONE, 0, 11, 2.1, 9.6, 0.9, 10.95, 11.2, 0.1)


def defog(f, d):
    f.stroke("Screen", BONE, [(-3.5, -2), (-5, 2.8), (0, 3.5), (5, 2.8), (3.5, -2), (-3.5, -2)], d, 0.56)
    for x in (-1.85, 0, 1.85):
        f.stroke("Air", BONE, [(x, -3.6), (x + 0.45, -1), (x - 0.45, 0.3), (x, 1.8)], d, 0.48)


def climate(f):
    f.key("HVAC case", "gpVinyl", 0, 0, 219, 87, 8, -103, -3.1, 5)
    f.key("Climate panel", "gpWelt", 0, 0, 210, 82, 6, -6, 0, 2.5)
    fan = f.offset(-68, 4)
    knob(fan, 219)
    for i, a in enumerate(np.linspace(219, -39, 5)):
        fan.print(str(i) if i else "OFF", *polar(27.4, a), 0.33, 4, 0.67, BONE)
        radial(fan, BONE, a, 21.9, 23.5, 0.3, 1)
    for a in (0, 90, 180, 270):
        g = fan.offset(0, -29, 0, a)
        g.flat("Blower", BONE, [(0, 0), (1, 3.5), (4.4, 3.8), (4.4, 1.2)], 0.22)
    temp = f.offset(0, 4)
    knob(temp, 90)
    for a in range(-40, 221, 5):
        radial(temp, SIGNAL if a < 90 else "gpBlue", a, 23.7, 25.4 + abs(a - 90) * 0.031, 0.23, 1.5, "Blend")
    mode = f.offset(68, 4)
    knob(mode, 166)
    for i, a in enumerate(np.linspace(217, -37, 6)):
        g = mode.offset(*polar(27.5, a))
        if i == 0:
            g.print("MAX", 0, 0, 0.31, 3.66, 0.61, BONE)
        elif i == 5:
            defog(g, 0.32)
        else:
            g.flat("Occupant", BONE, circle(-2.7, 3.1, 1.48, 16), 0.3)
            g.stroke("Seated", BONE, [(-2.7, 1.2), (-1.8, -2), (1, -2), (2, -4.5)], 0.28, 1.17)
            if i in (1, 2):
                g.stroke("Upper air", BONE, [(5, 1), (0.4, 1), (1.8, 2.4)], 0.29, 0.76)
            if i in (2, 3, 4):
                g.stroke("Lower air", BONE, [(4, -0.65), (4, -4), (5.5, -3)], 0.29, 0.78)
            if i == 4:
                defog(g.offset(0, 9), 0.31)
    for x, label in [(-34, ""), (34, "A/C")]:
        button(f, x, -25, 23.5, 16, label, 4)
        f.cap("Indicator", GHOST, x, -13.5, 1.31, 0.15, 0.45, 0.12, 16)
    defog(f.offset(-34, -25), 4.4)


def register(f, w, h, slats=6):
    """Open register with a real throat and rotating vane geometry."""
    r = min(w, h) * 0.24
    holes = rounded(0, 0, w - 9, h - 8, r - 3, 11)
    f.key("Air register", "gpVinyl", 0, 0, w, h, r, -36, 1, 2, holes=[holes])
    f.loft("Register returns", BLACK, [(-28, holes), (1, holes)], reverse=True)
    f.flat("Duct", BLACK, holes, -28)
    for i in np.linspace(-w * 0.34, w * 0.34, 6):
        f.key("Vertical guide", "gpRubber", i, 0, 1.7, h - 12, 0.72, -25, -12, 0.36)
    for i, y in enumerate(np.linspace(-(h - 14) * 0.5, (h - 14) * 0.5, slats)):
        ww = w - (19 if i in (0, slats - 1) else 9)
        f.key("Outlet vane", "gpVinyl", 0, y, ww, 2.38, 1, -12, 1.7, 0.9)
        if i == slats // 2:
            f.key("Register tab", "gpRubber", 0, y, 21, 7.6, 3.3, -3, 8.2, 1.7)
            for x in (-6, -3, 0, 3, 6):
                f.stroke("Grip", "gpVinyl", [(x, y - 2.5), (x, y + 2.5)], 8.3, 0.69)


def stack_frame():
    tilt = np.radians(14.8)
    angle = np.radians(8.8)
    u = np.array([-np.cos(angle), np.sin(angle), 0])
    return face_at([-18, 837, 360], u, Z * np.cos(tilt) - np.cross(u, Z) * np.sin(tilt))


def build(studio):
    stack = studio.part(
        "centerStack",
        "Center vents, DIC and ashtray",
        "cockpit",
        "Supercharged display with segmented boost arc. Illustrative readouts and estimated fascia.",
        (-170, 370, 155),
        "roadTest",
        "handbook",
    )
    f = stack_frame()
    # Each face gets its own local list for independent control isolation.
    # Both the deep carrier and the front bezel need open returns.
    # The register has a modeled throat and the radio extends far aft
    # of its face in this local frame. No back plate across either opening.
    apertures = [rounded(0, -42, 222, 190, 8, 12), rounded(0, 90, 229, 68, 16, 13)]
    for name, mat, w, r, back, front in [
        ("Spine", "gpVinyl", 263, 22, -139, -24),
        ("Driver surround", "gpWelt", 242, 17, -24, -6),
    ]:
        sections = [
            (back, rounded(0, -24, w, 306, r, 14)),
            (front - 4, rounded(0, -24, w, 306, r, 14)),
            (front - 1, rounded(0, -24, w - 1.6, 304.4, r - 0.8, 14)),
            (front, rounded(0, -24, w - 5, 301, r - 2.5, 14)),
        ]
        f.loft(name, mat, sections)
        f.flat(name, mat, sections[0][1], back, apertures, reverse=True)
        f.flat(name, mat, sections[-1][1], front, apertures)
        for path in apertures:
            f.loft("Carrier return", BLACK, [(back, path), (front, path)], reverse=True)
    for i in [-1, 0, 1]:
        register(f.offset(76 * i, 90, 0), 74.82, 65)
    f.key("Ashtray reveal", "gpDeep", 0, -157, 183, 38, 13, -13, -1, 4)
    f.key("Ashtray", "gpVinyl", 0, -157, 176, 34, 11, -4, 3, 3)
    f.key("Ledge", "gpWelt", 0, -168, 102, 10, 5, 2, 10, 2.6)
    stack.panel(f)
    info = stack_frame().offset(0, 165, -6)
    information(stack, info)
    music = studio.part(
        "delco",
        "Delco CD and seven-band EQ",
        "cockpit",
        "One of the handbook radio options. Slot, controls and clock are visual estimates.",
        (-225, 490, 35),
        "handbook",
        "roadTest",
    )
    cd = stack_frame().offset(0, 3, 1)
    receiver(cd)
    music.panel(cd)
    hvac = studio.part(
        "hvac",
        "Rotary climate controls",
        "cockpit",
        "Three-dial option from the test car. Estimated knob, register and icon geometry.",
        (-195, 520, -130),
        "handbook",
        "roadTest",
    )
    air = stack_frame().offset(0, -91, 1)
    climate(air)
    hvac.panel(air)
