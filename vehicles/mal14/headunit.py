"""Stock radio, vents and climate face sketches, in a tilted local plane.

7 inches applies to MyLink only. The drawing has estimated slope, aspect
and trim dimensions. Controls are parked with blank screens. No functional
display, pinout, storage depth, switch travel or interchangeable module.
"""

import numpy as np

from .applications import MM, value
from .cabin_tools import Panel, rect
from .geometry import bezier, rounded, span, xyz
from .indicia import legend
from .openings import across, polygon

SINE = 0.353
COSINE = np.sqrt(1 - SINE * SINE)
ASPECT = 1.58
SCREEN_H = MM * value("myLink", "in") / np.sqrt(1 + ASPECT**2)
SCREEN_W = ASPECT * SCREEN_H
VENT = across(bezier((0, 437), (74, 437, 102, 433, 107, 354), (0, 354)))
OUTLINE = across(bezier((0, -9), (92, -9, 122, -4, 125, 56), (130, 315), (131, 422, 107, 458, 0, 458)))
INNER = across(bezier((0, 4), (81, 4, 108, 10, 108, 60), (111, 302), (112, 397, 103, 440, 0, 440)))


def frame(u, v, d=0):
    return xyz(-u, 810 - v * SINE + COSINE * d, 555 + COSINE * v + SINE * d)


def shell(m):
    p = Panel(m, "stack", frame)
    p.edge("stack.return", "soft", OUTLINE, -98, -6)
    p.inlay("stack.rim", "satin", OUTLINE - INNER, -7, 9, 6.6)
    p.border("stack.rim", "satin", OUTLINE, -1, 3.4)
    p.border("stack.rim", "bright", INNER, 2.1, 1.5)
    p.inlay("stack.bed", "control", INNER - VENT, -10, 10, 6.6)
    p.border("outlet.ring", "brushed", VENT, 0.6, 1.75)
    p.edge("outlet.duct", "soft", VENT, 0, -29)
    p.surface("outlet.duct", "gap", VENT, -29)
    for x in [-91, -64, -39, -15, 15, 39, 64, 91]:
        h = 73 - 22 * (abs(x) / 91) ** 7
        p.pad("outlet.fin", "control", x, 356 + h / 2, 3, h, -7, r=1, height=16)
    for y, w in [(361, 209), (376, 205), (391, 201), (406, 190), (421, 158)]:
        p.pad("outlet.louver", "soft", 0, y, w, 4, -1, r=1, height=20)
        p.pad("outlet.louver", "softEdge", 0, y + 0.86, w, 1.3, -0.63, r=0.48, height=0.8, bevel=0.13)
    for x in [-52, 52]:
        p.pad("outlet.slider", "soft", x, 392, 34, 9, 9, r=4, height=14, bevel=1.65)
        p.pad("outlet.slider", "polish", x, 394, 32, 4, 10, r=1.7, height=4, bevel=0.93)
    p.pad("outlet.split", "satin", 0, 395, 21, 82, 4, r=4, height=31, bevel=1.6)
    p.pad("outlet.split", "brushed", 0, 395, 2.1, 82, 4.34, r=0.86, height=1)
    p.pad("stack.cdr", "gap", 0, 143, 139, 9, 1, r=3, height=4, bevel=0.7)
    for x in [-64, 64]:
        p.pad("stack.cdr", "brushed", x, 143, 4.6, 7, 1.4, r=2, height=2)
    p.pad("stack.cdr", "under", 0, 143, 122, 3.86, 1.1, r=1, height=1)
    p.pad("stack.tray", "piano", 0, 39, 199, 48, 1.3, r=19, height=4)
    p.pad("stack.hazard", "soft", -63, 39, 49, 31, 4, r=7, height=5, bevel=1.5)
    p.stroke("stack.signal", "hot", [(-63, 46), (-70, 34), (-56, 34)], 4.61, 1.12, closed=True)
    p.pad("stack.stability", "soft", 63, 39, 49, 31, 4, r=7, height=5, bevel=1.5)
    legend(p, "stack.symbol", "OFF", 63, 34, 4.48, 2.8)
    p.stroke("stack.symbol", "label", [(58, 41), (60, 45), (66, 45), (68, 41)], 4.42, 0.48, closed=True)
    for x in [60, 66]:
        p.stroke("stack.symbol", "label", [(x, 41), (x - 1.7, 39.5), (x, 38)], 4.42, 0.45)
    p.circle("socket", "satin", 0, 32, [(20, -1), (20, 2), (19, 4), (15, 4)], cap=False)
    p.circle("socket", "soft", 0, 32, [(17, 3), (17, 9), (16, 11), (15, 11.5)])
    p.pad("socket.tab", "soft", 16, 32, 7, 20, 10, r=3, height=9)


def knob(p, name, x, y, span_r):
    r = span_r
    p.circle(name, "piano", x, y, [(r + 3, -1), (r + 3, 4), (r + 2, 6), (r - 2, 6)])
    p.arc(name, "ice", x, y, r + 0.68, 6.35, size=0.74, n=76)
    p.circle(name, "polish", x, y, [(r - 1, 5), (r - 1, 13), (r - 2, 15), (r - 3.3, 15.5), (r - 4, 14)])
    p.circle(name, "control", x, y, [(r - 3.3, 10), (r - 3.5, 15), (r - 5, 16.5)])
    for i in range(28):
        t = i * np.pi / 14
        a, b = np.cos(t) * (r - 1), np.sin(t) * (r - 1)
        p.m.bead(p.layer, name, "brushed", p.fn(x + a, y + b, np.array([7.5, 12])), 0.31, n=6, paired=False)


def radio(m):
    p = Panel(m, "radio", frame)
    knob(p, "fm.power", -99, 208, 17)
    knob(p, "fm.tune", 99, 208, 17)
    legend(p, "fm.stamp", "VOL", -99, 211, 16.85, 3.3)
    p.arc("fm.stamp", "label", -99, 204, 2.52, 16.85, start=119, end=421, size=0.38, n=24)
    p.stroke("fm.stamp", "label", [[-99, 204], [-99, 207.5]], 16.85, 0.41)
    legend(p, "fm.stamp", "TUNE", 99, 211, 16.85, 3.24)
    legend(p, "fm.stamp", "MENU", 99, 205, 16.85, 3.24)
    for x, w, t in (
        (-68, 21, "FAV"),
        (-39, 36, "1   2"),
        (0, 38, "3   4"),
        (39, 36, "5   6"),
        (68, 21, "BACK"),
    ):
        p.pad("fm.presets", "soft", x, 202, w, 21, 4.3, r=2, height=5)
        legend(p, "fm.stamp", t, x, 202, 4.64, 3.42)
    for x, w, t in (
        (-82, 20, ""),
        (-60, 22, ""),
        (-37, 22, "> II"),
        (-6, 38, "< SEEK >"),
        (24, 20, "CONFIG"),
        (46, 21, "TONE"),
        (69, 22, "INFO"),
    ):
        p.pad("fm.lower", "soft", x, 177, w, 24, 4, r=3, height=5, bevel=0.91)
        if t:
            legend(p, "fm.stamp", t, x, 177, 4.5, 2.68 if len(t) > 5 else 3.25)
    p.stroke("fm.stamp", "label", [(-82, 181), (-85.5, 176), (-78.5, 176)], 4.55, 0.61, closed=True)
    p.stroke("fm.stamp", "label", [[-85.5, 174], [-78.5, 174]], 4.55, 0.54)
    p.arc("fm.stamp", "label", -60, 177, 3.3, 4.5, size=0.4, n=24)
    p.stroke("fm.stamp", "label", [(-60, 179), (-60, 177), (-58, 176)], 4.5, 0.4)
    p.pad("fm.divider", "brushed", 0, 190, 133, 1, 3, r=0.46, height=1.4)
    with m.choice("media", "cd"):
        p.pad("cd.facade", "soft", 0, 289, 214, 122, 3, r=8, height=4, bevel=1.51)
        bay = polygon(rounded([(-100, 346), (100, 346), (86, 248), (-86, 248)], 14))
        p.inlay("cd.slope", "control", bay, 2.8, 2)
        p.border("cd.slope", "softEdge", bay, 5.1, 1.1)
        p.pad("cd.display", "black", 0, 301, 161, 65, 6.1, r=6, height=3)
        p.pad("cd.display", "lcd", 0, 302, 151, 51, 6.67, r=3, height=1)
        for x, t in [(-29, "CD/AUX"), (29, "RADIO/BAND")]:
            p.pad("cd.source", "control", x, 232, 57, 16, 6, r=6, height=5)
            legend(p, "cd.text", t, x, 232, 6.56, 3.38)
    with m.choice("media", "touch"):
        surround = polygon(
            rounded([(-109, 349), (109, 349), (109, 251), (74, 225), (-74, 225), (-109, 251)], 12)
        )
        p.inlay("touch.facade", "piano", surround, 0.2, 4.3)
        p.border("touch.facade", "black", surround, 4.1, 1.16)
        p.pad("touch.border", "black", 0, 296, SCREEN_W + 5, SCREEN_H + 5, 5.35, r=3, height=1.8)
        p.surface("touch.glass", "lcd", rect(0, 296, SCREEN_W, SCREEN_H, 0.46), 5.56, 3.8)
        p.pad("touch.tab", "polish", 0, 236, 32, 14, 8, r=2, height=5)
        p.pad("touch.tab", "softEdge", 0, 236, 26, 10, 8.75, r=2, height=2)
        for y, x, t in [(326, -92, "HOME"), (303, -92, "SRCE")]:
            legend(p, "touch.marks", t, x, y, 5, 3.2)
        p.stroke(
            "touch.phone", "label", [(-94, 282), (-95, 281), (-93, 278), (-90, 277), (-89, 278)], 5.13, 0.78
        )


def wind(p, name, x, y, d, r=3.6):
    for t in np.arange(4) * 0.5 * np.pi:
        q = np.array([[0.34, 0.27], [0.36, 1.0], [-0.21, 1], [-0.25, 0.6]]) * r
        q = q @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
        p.stroke(name, "label", q + [x, y], d, 0.56, closed=True)
    p.arc(name, "label", x, y, 0.66, d, size=0.39, n=14)


def climate(m):
    p = Panel(m, "climate", frame)
    p.pad("hvac.plate", "piano", 0, 96, 208, 65, 2, r=20, height=3, bevel=2)
    for x in [-92, 92]:
        knob(p, "hvac.outer", x, 114, 16)
    for x in [-70, -46, 46, 70]:
        p.pad("hvac.slit", "satin", x, 109, 1.62, 16, 4, r=0.55, height=3)
        p.pad("hvac.slit", "brushed", x, 82, 1.41, 16, 3.8, r=0.55, height=3)
    for x in [-58, 58]:
        for y in (110, 83):
            p.pad("hvac.keys", "soft", x, y, 21, 23, 4.4, r=2, height=4)
            p.pad("hvac.lamp", "gap", x, y - 6, 5, 2, 4.7, r=0.79, height=1)
    for sign in (-1, 1):
        p.pad("hvac.lamp", "gap", sign * 25, 104, 5, 2, 4.7, r=0.85, height=1.12)
        p.pad("hvac.lamp", "gap", sign * 25, 77, 5, 2, 4.7, r=0.85, height=1.12)
        for y in (111, 84):
            x = 26 * sign
            p.dots("hvac.mode", "label", [(x + 1, y + 5)], 1.33, 4.95, n=16)
            p.stroke(
                "hvac.mode", "label", [(x + 2, y + 2), (x, y - 1), (x - 4, y - 1), (x - 5, y - 4)], 4.95, 0.8
            )
            s = 0 if sign == 1 else 2
            p.stroke("hvac.mode", "label", [(x - 6, y + 3), (x - 2, y + 3 - s)], 4.95, 0.65)
    x = 58
    for y in (84, 111):
        path = (
            [(x - 4, y - 1.6), (x - 5, y + 2), (x, y + 4), (x + 5, y + 2), (x + 4, y - 1.6)]
            if y == 111
            else [(x - 5, y - 2), (x - 5, y + 4), (x + 5, y + 4), (x + 5, y - 2)]
        )
        p.stroke("hvac.defrost", "label", path, 5, 0.42, closed=True)
        for sign in (-1, 1):
            p.stroke(
                "hvac.defrost",
                "label",
                [(x + sign * 2, y - 4), (x + sign * 2 - 0.4, y), (x + sign * 2 + 0.36, y + 1)],
                5,
                0.38,
            )
    x = -58
    for ang in (0, np.pi / 3, 2 * np.pi / 3):
        v = np.array([np.cos(ang), np.sin(ang)]) * 4.5
        p.stroke("hvac.cold", "label", [np.array([x, 112]) - v, np.array([x, 112]) + v], 5, 0.57)
    p.stroke(
        "hvac.recirc",
        "label",
        [(-64, 83), (-63, 86), (-60, 88), (-55, 88), (-51, 85), (-51, 83)],
        5,
        0.46,
        closed=True,
    )
    legend(p, "hvac.recirc", "<", x, 85.3, 5, 2.9)
    p.pad("hvac.bar", "ice", 0, 96, 107, 1.38, 4.08, r=0.65, height=3)
    # Neither the heated-seat package nor the safety package is assumed
    # on ordinary LT. Buttons only appear on a selected equipped panel.
    with m.choice("upholstery", "leather"):
        for x in (-84, 84):
            p.pad("heated.pad", "control", x, 83, 24, 22, 4.3, r=6, height=3)
            p.stroke("heated.icon", "label", [(x - 4, 88), (x - 3, 81), (x + 4, 81)], 4.9, 0.74)
            for i in range(3):
                p.stroke(
                    "heated.icon",
                    "label",
                    [(x + i * 2 - 1, 83), (x + i * 2 - 1.44, 85), (x + i * 2 - 0.73, 87.5)],
                    4.9,
                    0.36,
                )
    for dual in (False, True):
        name = "dual" if dual else "single"
        with m.choice("climate", name):
            for sign in (-1, 1):
                if sign > 0 or dual:
                    p.arc(
                        name + ".heat", "ice", sign * 92, 114, 9.8, 16.74, start=93, end=169, size=0.88, n=20
                    )
                    p.arc(
                        name + ".heat", "hot", sign * 92, 114, 9.8, 16.74, start=10, end=87, size=0.88, n=20
                    )
                for y in (110, 83):
                    x = sign * (32 if dual else 22)
                    p.pad(name + ".vent", "control", x, y, 25.9 if dual else 43, 23, 4.55, r=4, height=5)
            if dual:
                knob(p, "dual.fan", 0, 96, 16)
                wind(p, "dual.mark", 0, 96, 17.2)
                for x, s in [(-92, "AUTO"), (92, "SYNC")]:
                    legend(p, "dual.marks", s, x, 113, 17, 3.2)
            else:
                wind(p, "single.fan", -92, 114, 17.1)
                t = np.deg2rad(span(15, 165, 9))
                p.dots(
                    "single.fan",
                    "label",
                    np.c_[-92 + 9.6 * np.cos(t), 114 + 9.6 * np.sin(t)],
                    0.85,
                    16.88,
                    n=10,
                )


def headunit(m):
    shell(m)
    radio(m)
    climate(m)
