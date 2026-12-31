"""Static US instrument faces and binnacles. No simulated data or warning status.

GM manual 5-8 and 5-9, LS detail view and Getting to Know p. 2. The
graduations are a drawing and must never be used for calibration.
"""

import numpy as np

from .cabin_tools import Panel, section
from .geometry import bezier, span, xyz
from .indicia import legend
from .openings import across, polygon
from .steering import DRIVER


def face(u, v, d=0):
    return xyz(DRIVER - u, 697 - 0.183 * v + 0.983 * d, 857 + 0.983 * v + 0.183 * d)


def ticks(p, name, mat, x, y, start, end, n, r, h, w, d, skip=False):
    t = np.deg2rad(span(start, end, n))
    if skip:
        t = np.delete(t, np.arange(0, n + 1, 5))
    t = t[:, None]
    ds = np.array([-1, 1, 1, -1])[None, :] * w / 2
    rs = np.array([r, r, r - h, r - h])[None, :]
    q = p.fn(x + np.cos(t) * rs - np.sin(t) * ds, y + np.sin(t) * rs + np.cos(t) * ds, d)
    p.m.add(p.layer, name, mat, q, np.arange(q.size // 3).reshape(-1, 4), paired=False)


def needle(p, name, x, y, r, a, d):
    t = np.deg2rad(a)
    points = np.array([[-5, 1.67], [r, 0.58], [r, -0.58], [-5, -1.67]])
    points = points @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
    p.inlay(name, "needle", polygon(points + [x, y]), d - 0.6, 1.14)
    p.circle(name, "polish", x, y, [(6.9, d - 2), (6.9, d + 0.16), (6.2, d + 1.3)], n=40)
    p.circle(name, "gunmetal", x, y, [(5.92, d + 0.54), (5.44, d + 2)], n=40)


def marker(p, name, x, y, s):
    legend(p, name, s, x, y, 4.8, h=4.72, width=0.86)


def dials(m):
    p = Panel(m, "cluster", face)
    for sign in (-1, 1):
        x = sign * 101
        p.circle(
            "clock.ring", "piano", x, 0, [(62, -6), (62, 1), (61, 3), (59, 4), (58, 3.3), (56, 2.4)], n=96
        )
        p.circle("clock.surface", "dial", x, 0, [(57, 2.35), (57, 3.1)], n=96)
        p.arc("clock.icy", "ice", x, 0, 58, 3.7, start=-32, end=211, size=0.53, n=120)
        p.circle("clock.hub", "control", x, 0, [(35, 3.2), (33, 5), (31, 5.6), (30, 4.2)])
        p.arc("clock.hub", "brushed", x, 0, 31.1, 5.48, start=-44, end=224, size=0.66)
        needle(p, "clock.needle", x, 0, 55, 210, 8)
        if sign == 1:
            ticks(p, "speed.major", "label", x, 0, -30, 210, 8, 56, 4.6, 1.29, 4)
            ticks(p, "speed.minor", "ice", x, 0, -30, 210, 40, 56, 2.46, 0.84, 4, True)
            for i, t in enumerate(np.deg2rad(span(210, -30, 8))):
                marker(p, "speed.scale", x + 44.6 * np.cos(t), 44.6 * np.sin(t), str(i * 20))
            legend(p, "speed.caption", "MPH", x, 18, 5.8, 3.04)
        else:
            legend(p, "tach.caption", "RPM", x, 20, 5.8, 3.08)
            legend(p, "tach.caption", "X1000", x, 15.9, 5.8, 2.79)
            for key in ("stopStart", "turbo", "assist"):
                with m.choice("meters", key):
                    half = 210 if key == "turbo" else 164
                    count = 8 if key == "turbo" else 7
                    ticks(p, key + ".major", "label", x, 0, -30, half, count, 56, 4.6, 1.28, 4)
                    ticks(p, key + ".minor", "ice", x, 0, -30, half, count * 5, 56, 2.46, 0.84, 4, True)
                    for i, t in enumerate(np.deg2rad(span(half, -30, count))):
                        marker(p, key + ".scale", x + 44.6 * np.cos(t), 44.6 * np.sin(t), str(i + 8 - count))
                    if key != "turbo":
                        ticks(p, key + ".off", "label", x, 0, 172, 210, 1, 56, 4.6, 1.1, 4)
                        for s, y in [("AUTO", -4), ("STOP", -8), ("OFF", -24)]:
                            legend(p, key + ".legend", s, x - (38 if s == "OFF" else 43), y, 4.5, 2.65)

        # A shallow arched auxiliary gauge overlaps each lower dial.
        def aux(u, v, d):
            return face(x + u, -47 + v, d)

        sub = Panel(m, "cluster", aux)
        boundary = across(bezier((0, -9), (12, -9, 25, -6, 29, -2), (29, 15, 17, 29, 0, 29)))
        sub.inlay("aux.arch", "softEdge", boundary, 3.55, 3.2)
        sub.border("aux.arch", "bright", boundary, 7, 0.93)
        sub.inlay("aux.face", "dial", boundary.buffer(-1.57), 6, 1.3)
        ticks(sub, "aux.key", "label", 0, 0, 43, 137, 4, 24, 4.4, 1, 8)
        ticks(sub, "aux.minor", "ice", 0, 0, 43, 137, 20, 24, 2.38, 0.82, 8, True)
        needle(sub, "aux.hand", 0, 0, 22, 98 if sign < 0 else 133, 9.7)
        if sign > 0:
            legend(sub, "tank.e", "E", -16, 11, 8, 3.4)
            legend(sub, "tank.f", "F", 16, 11, 8, 3.4)
        else:
            for key in ("stopStart", "turbo", "assist"):
                with m.choice("meters", key):
                    if key == "assist":
                        legend(sub, key + ".economy", "ECO", 0, 16, 8.5, 3.12)
                        sub.arc(key + ".range", "green", 0, 0, 22.1, 8.61, start=73, end=107, size=1.6)
                    else:
                        legend(sub, key + ".temp", "C", -16, 11, 8, 3.4)
                        legend(sub, key + ".temp", "H", 16, 11, 8, 3.4)
                        sub.arc(key + ".temp", "hot", 0, 0, 24.1, 8.5, start=41, end=49, size=1.04, n=14)


def tunnels(m):
    # The two forward openings lean away from each other slightly.
    c, s = section(120, 3.66)
    p = Panel(m, "cluster", face)
    for side in (-1, 1):

        def shell(t, r=0, side=side):
            x = side * (103 + 10 * t + 2.5 * s) + (67.8 + 7 * t + r) * c
            z = 2 + 6 * t + (70 + 4 * t + r) * s
            return face(x, z, 69 * t + 11 * t * s - 4)

        rings = shell(span(0, 1, 26)[:, None])
        # Reverse winding in the bore, use the normal outward on its return.
        m.grid("cluster", "cluster.wall", "soft", rings, paired=False, loop=True)
        m.grid(
            "cluster",
            "cluster.wall",
            "slate",
            shell(span(0, 1, 22)[:, None], 6.48),
            paired=False,
            loop=True,
            flip=True,
        )
        arc = span(0, np.pi, 13)[:, None]
        border = shell(1, 3.24 - 3.24 * np.cos(arc)) + xyz(0, 2.71 * np.sin(arc), 0.521 * np.sin(arc))
        m.grid("cluster", "cluster.rim", "satin", border, paired=False, loop=True)
        m.cap("cluster", "cluster.bowl", "gap", rings[0], [0, 1, 0], paired=False)
        m.cap("cluster", "cluster.lens", "dialGlass", shell(0.425), [0, 1, 0], paired=False)
    p.pad("cluster.core", "soft", 0, 2, 95, 150, -7, r=10, height=46)
    p.pad("cluster.core", "piano", 0, -9, 66, 98, 2, r=5, height=15)
    p.pad("cluster.screen", "lcd", 0, -10, 54, 82, 3, r=1.7, height=3)
    p.pad("cluster.telltale", "black", 0, 54, 64, 19, 7, r=5, height=13)
    for side in (-1, 1):
        p.stroke(
            "cluster.signal", "graphite", np.array([(15, 54), (24, 54), (21, 57)]) * [side, 1], 7.36, 0.71
        )
        p.stroke("cluster.signal", "graphite", np.array([(24, 54), (21, 51)]) * [side, 1], 7.36, 0.71)


def cluster(m):
    tunnels(m)
    dials(m)
