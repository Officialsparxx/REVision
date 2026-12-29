"""Soft trim and switch detail. All dimensions are visual estimates in millimetres."""

import numpy as np

from .surfaces import Face, Surface, circle, rounded, unit


def passenger(face, display):
    """ComforTemp passenger control, driver's view of passenger door."""
    if display:
        face.cap("Passenger display surround", "graphite", 0, 0, 32.0, -12.0, 3.0, 2.0)
        face.cap("Passenger lens", "lensBlack", 0, 0, 29.75, 2.0, 4.0, 0.85)
        face.stroke("Mask", "satinEdge", [(-29.1, -2.0), (29.1, -2.0)], 4.23, 0.55)
        for i, t in enumerate(np.linspace(-67, 67, 11)):
            angle = np.radians(t)
            x, y = np.sin(angle) * 23.0, np.cos(angle) * 23.0 - 2.0
            p=face.offset(x,y,0.,-t)
            ink="amberText" if i == 5 else "warmText" if 6 <= i <= 9 else "ghost"
            with p.channel(f"display.zone{i}"):
                p.flat("Passenger scale",ink,rounded(0.,0.,3.86,2.43,.31),4.33)
        for text, x, y in [
            ("COOLER", -16.0, 1.6),
            ("WARMER", 16.0, 1.6),
            ("PASSENGER", 0, -10.0),
            ("COMFORT", 0, -15.0),
        ]:
            ink = {"COOLER": "phosphor", "WARMER": "warmText"}.get(text, "dimmer")
            face.print(text, x, y, 4.24, 2.57, 0.62, ink)
    else:
        # The photographed thumb grip stands upright even with four warm
        # bars lit. Do not infer a static rotation from the indicated offset.
        with face.channel("passenger"):
            face.cap("Passenger dial socket", "rimDark", 0, 0, 31.0, -14.0, 3.0, 1.7)
            face.cap("Passenger dial bezel", "graphite", 0, 0, 29.94, 2.0, 4.1, 0.97)
            face.cap("Passenger knob", "rimDark", 0, 0, 21.95, 3.85, 6.78, 1.22)
            face.cap("Passenger knob face", "softkey", 0, 0, 20.47, 6.0, 8.47, 1.65)
            face.key("Passenger thumb grip", "pianoBlack", 0, 0, 13.91, 35.7, 6.72, 8.0, 19.0, 3.66)
            face.key("Grip inlay", "dimmer", 0, 0., 1.85, 30.42, 0.91, 18.94, 19.48, 0.24)
            for s in [-1, 1]:
                key = face.offset(s * 8.73, 23.78, 0.0, -s * 21)
                key.key(
                    "Cooler / warmer",
                    "climateBlue" if s < 0 else "climateRed",
                    0,
                    0,
                    10.64,
                    4.22,
                    1.98,
                    3.89,
                    4.87,
                    0.37,
                )
                for angle, c in zip(np.linspace(63*s-15,63*s+15,6), "COOLER" if s<0 else "WARMER", strict=True):
                    a = np.radians(angle)
                    face.offset(np.sin(a) * 25.45, np.cos(a) * 25.45, 4.3, -angle).print(c, 0, 0, 0, 2.53, 0.69)
            for angle, c in zip(np.linspace(-50, 50, 15), "COMFORT CONTROL", strict=True):
                if c != " ":
                    a = np.radians(angle)
                    face.offset(np.sin(a) * 25.4, -np.cos(a) * 25.4, 4.3, angle).print(c, 0, 0, 0, 2.59, 0.65)
    return face.surfaces


def wheel_controls(centre, right, up, normal):
    p = Face(centre, right, up, normal)
    for sign in [-1, 1]:
        a = sign * 0.261
        u = right * np.cos(a) - normal * np.sin(a)
        n = normal * np.cos(a) + right * np.sin(a)
        for i, label in enumerate(["SEEK", "SCAN"] if sign < 0 else ["VOL", "TEMP"]):
            origin = p.at(sign * (94.0 - i * 4.0), 1.0 - i * 41.0, 22.0 - i * 2.0)
            q = Face(origin, u, up, n, p.surfaces)
            with q.channel("wheel"+label.title()):
                q.key("Switch socket", "seam", 0, 0, 22.3, 37.0, 3.76, 9.51, 12.61)
                corners = [
                    8 if sign > 0 and not i else 2,
                    8 if sign < 0 and not i else 2,
                    8 if sign < 0 and i else 2,
                    8 if sign > 0 and i else 2,
                ]
                q.key(label + " rocker", "leather", 0, 0, 20.72, 35.0, corners, 10.6, 15.95, 1.42)
                q.print(label, 0, 1.46 if label == "SCAN" else 0, 16.15, 3.28, 0.64, weight=0.154)
                if label == "SCAN":
                    q.print("AM FM", 0, -2.66, 16.15, 2.85, 0.62, weight=0.154)
                for direction in [1, -1]:
                    q.key("Grip", "welt", 0, direction * 13.0, 10.0, 2.53, 1.2, 15.85, 17.53, 0.71)
                    q.flat(
                        "Arrow", "ivory", np.array([[-2.1, 6.21], [2.1, 6.21], [0, 8.68]]) * [1, direction], 16.16
                    )
    return p.surfaces


def embroidered(points, normal, inset=0, pitch=4.7, diameter=0.81, name="Top stitch"):
    """A continuous arc-length parameter keeps the thread spacing even on the end radii."""
    path = np.array(points)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    n = int(s[-1] / pitch)
    t = (s[-1] / n) * (np.arange(n)[:, None] + np.array([[0.05, 0.16, 0.84, 0.95]]))
    centres = np.stack([np.interp(t, s, col) for col in path.T], axis=-1)
    tangent = centres[:, 2] - centres[:, 1]
    tangent /= np.linalg.norm(tangent, axis=-1, keepdims=True)
    if np.ndim(normal) == 2:
        normal = np.stack([np.interp(t.mean(axis=1), s, col) for col in normal.T], axis=-1)
    side = np.cross(tangent, normal)
    side /= np.maximum(np.linalg.norm(side, axis=-1, keepdims=True), 1.0e-8)
    norm = np.cross(side, tangent)
    centres += (
        side[:, None, :] * inset + norm[:, None, :] * np.array([-0.34, 0.31, 0.31, -0.34])[None, :, None]
    )
    phi = np.arange(5) * 2 * np.pi / 5
    loops = centres[:, :, None] + diameter * 0.5 * (
        np.cos(phi)[:, None] * norm[:, None, None] + np.sin(phi)[:, None] * side[:, None, None]
    )
    base = np.arange(n * 20).reshape(n, 4, 5)[:, :3]
    nxt = np.roll(base, -1, axis=-1)
    quads = np.stack([base, base + 5, nxt + 5, nxt], axis=-1)
    return Surface(name, "thread", loops.reshape(-1, 3), quads.reshape(-1, 4))


def pleats(name, points):
    """Follow a seat's sewn edge. Pin perimeter vertices to preserve its joins."""
    front = "Front" in name
    right = points[:, 0].mean() < 0
    side = 0.076 if right else -0.042
    seed = 0.49 if front else 1.37
    p = points.copy()
    if "backrest face" in name or "lumbar roll" in name:
        m = p.reshape(91, 47, 3)
        x = np.linspace(-1, 1, 91)[:, None]
        v = np.linspace(0, 1, 47)
        # Fan-shaped tension folds spring from the two lower corners.
        low = "lumbar" in name
        t = 1 - v if low else v
        scale = 2.47 if low else (3.09 if front else 4.41)
        fade = np.sin(np.pi * t) ** 0.53 * np.exp(-3.8 * t) * (1.0 - x**8)
        a = (np.abs(x + side) + 0.52 * t + 0.32 * x * x * t + 0.023 * np.sin(6 * t + 2 * x)) * np.pi
        gathers = np.cos(9.1 * a + seed) + 0.63 * np.sin(16 * a + 1.9) + 0.51 * np.cos(23 * a + 0.38)
        buff = np.exp(-(((np.abs(x) - 0.56) / 0.31) ** 2))
        m[:, :, 1] += scale * fade * (gathers * buff * 2.26 + 1.9 * np.sin(10 * x + 3 * v + side))
    elif "cushion panel" in name or "thigh cushion" in name:
        inner = "panel" in name
        m = p.reshape(144, -1, 3)
        a = np.arange(144)[:, None] * np.pi / 72
        q = np.linspace(0, 1, m.shape[1])
        t = q if inner else 1 - q
        ripple = a + 0.142 * np.sin(a * 3.0 + seed) + 0.19 * t * np.cos(a * 2.0) + side
        gather = np.sin(17 * ripple + seed) + 0.63 * np.sin(33 * ripple - 1.4) + 0.39 * np.cos(47 * ripple)
        m[:, :, 2] += (4.83 if inner else 3.16) * gather * np.sin(np.pi * q) ** 0.78 * np.exp(-t * 3.3)
        if inner:
            # A pole at the middle of the old radial mesh made a starburst
            # across the seating surface. Fair its centre before sewing.
            smooth = np.clip((q - 0.29) / 0.69, 0.0, 1.0)
            c = m[:, -1, :].mean(0)
            top = m[:, :, 2]
            d = (m[:, :, 0] - c[0]) ** 2 + (m[:, :, 1] - c[1]) ** 2
            core = c[2] + 7.8 + 0.00025 * d
            top += smooth**2 * (3 - 2 * smooth) * (core - top)
        # Narrow creases across the crown of each padded thigh roll.
        if not inner:
            for i, theta in enumerate([3.63, 3.93, 4.23, 4.56, 4.95, 5.28, 5.36, 5.61, 5.79, 5.96, 0.36]):
                e = (
                    a
                    - theta
                    + 0.084 * np.sin(theta * 6.01) * q
                    + side * 0.51
                    + 0.014 * np.cos(q * 4.0 + i * 0.21)
                )
                line = np.exp(-((e / 0.024) ** 2)) * 2.36 - np.exp(-(((e - 0.036) / 0.044) ** 2)) * 1.37
                m[:, :, 2] -= line * np.sin(np.pi * q) ** 0.84
    return p


def badge(origin, normal, right, up):
    p = Face(origin, right, up, normal)
    p.key("Script underline", "rimDark", 0, 0, 52.6, 7.62, 1.23, 1.1, 2.38)
    p.print("BY BUICK", 0, 0, 2.67, 4.14, 0.88, "chrome", 0.164)
    return p.surfaces


def mirror():
    n = unit([0.155, 1.0, -0.052])
    u = unit(np.cross([0, 0, 1], n))
    p = Face(np.array([2.0, -469.0, 1218.0]), u, unit(np.cross(n, u)), n)
    p.print("NW",94.,17.8,-1.84,5.22,.86,"phosphor",.19)
    p.cap("Mirror photocell","blackout",0,25.18,1.74,-2.02,.77,.31)
    p.cap("Sensor","rimDark",0,25.18,1.24,.51,1.07,.22)
    p.key("Dimming panel","keyedge",0,-37.6,55.,13.67,[2.,2.,5.,5.],-4.92,1.11,1.37)
    for i,s in enumerate(["OFF","M","C/M"]):
        p.print(s,15.26*(i-1),-37.8-1.04*(i==1),1.3,3.09,.75)
    for d in (-1,1):
        p.flat("Slider direction","dimmer",np.array([[5.48,-35.25],[9.14,-37.04],[5.48,-38.84]])*[d,1.],1.34)
    p.key("Compass switch","graphite",0,-34.35,9.48,3.17,1.58,1.1,2.56,.59)
    p.key("Compass index","ivory",2.41,-34.35,.87,2.84,.36,2.48,2.82,.14)
    return p.surfaces


def panel_grid(name, finish, grid, closed=False):
    """Bicubic samples and regular rings keep authored quad rows in Blender."""
    indices = np.arange(grid.size // 3).reshape(grid.shape[:2])
    if closed:
        indices = np.vstack([indices, indices[:1]])
    q = np.stack([indices[:-1, :-1], indices[1:, :-1], indices[1:, 1:], indices[:-1, 1:]], -1)
    return Surface(name, finish, grid.reshape(-1, 3), q.reshape(-1, 4))


def seat_skin(name, vertices):
    """Shape the existing seat blank around the exposed face panels."""
    x, y, z = vertices.T
    v = vertices.copy()
    rear = name.startswith("Rear")
    if "head restraints" in name and not rear:
        # The original cross section ended on a short line. Cap both ends on
        # a circular section so the headrest can be examined from the aisle.
        grid = v.reshape(72, 49, 3)
        for j in [0, -1]:
            q = grid[:, j]
            q[:, 1:] = q[:, 1:].mean(0) + 0.24 * np.column_stack(
                [np.cos(np.arange(72) * np.pi / 36), np.sin(np.arange(72) * np.pi / 36)]
            )
    if "back shell" in name:
        ref = (956 if rear else 207) + (z - 396) * (0.44 if rear else 0.337)
        # At the top of each lumbar pad the old backing showed through the
        # stitching. Sink the return behind the leather, preserving the back.
        v[:, 1] += np.clip((44 - (y - ref)) / 67, 0, 1) * 38 * np.clip((980 - z) / 86, 0, 1)
    if "lower bolster" in name:
        v[:, 1] = 983.0 + (y - 939.0) * 0.69
        v[:, 2] = 394.0 + (z - 424.0) * 0.65
    if "armrest hinge" in name:
        v[:, 2] = 488 + (z - 526.0) * 0.66
        v[:, 1] = 913 + (y - 891.0) * 0.72
    if "centre shoulder pad" in name:
        v[:, 1] += 55
        v[:, 2] += 11
        v[:, 0] *= 0.97
    return v


def joined_back(lumbar, upper):
    # The two cut lines are at the same height, with a small ledge between them.
    lip = lumbar.reshape(91, 47, 3)[:, -1]
    roll = upper.reshape(91, 47, 3)[:, 0]
    t = np.linspace(0, 1, 7)[None, :, None]
    q = lip[:, None] * (1 - t) + roll[:, None] * t
    q[:, :, 2] -= 4 * np.sin(np.pi * t[:, :, 0])
    return panel_grid("Sewn lumbar return", "welt", q)


def toe_return(footpan):
    # A soft return between the carpet and the lower bulkhead closes the
    # triangular daylight holes along each side of the existing toe board.
    x = np.linspace(-738.0, 738.0, 108)
    y = -1100.0 + 144.0 * np.clip((np.abs(x) - 419.0) / 160.0, 0, 1) ** 2 * (
        3 - 2 * np.clip((np.abs(x) - 419.0) / 160.0, 0, 1)
    )
    low = np.column_stack([x, y, footpan(x, y)])
    high = np.column_stack([x, y + 33.0, np.full_like(x, 610.0)])
    t = np.linspace(0.0, 1.0, 25)[None, :, None]
    q = low[:, None] * (1 - t) + high[:, None] * t
    q[:, :, 1] += 8.0 * np.sin(t[:, :, 0] * np.pi)
    return panel_grid("Toe board sweep", "carpet", q)


def faceted_bezel(origin, normal, right, up, radius):
    p = Face(origin, right, up, normal)
    p.revolve(
        "Cluster rolled edge",
        "rimDark",
        0,
        0,
        [
            (-1.7, radius + 2.97),
            (0.41, radius + 2.76),
            (1.43, radius + 2.1),
            (1.94, radius + 1.22),
            (1.86, radius + 0.74),
            (0.87, radius + 0.55),
        ],
        112,
    )
    return p.surfaces


def transmission_legend(top):
    p = Face(
        np.array([42.0, -350.0, 0]),
        np.array([-1.0, 0.0, 0.0]),
        np.array([0.0, -1.0, 0.0]),
        np.array([0.0, 0.0, 1.0]),
    )
    for i, label in enumerate("PRND321"):
        y = (65.,32.,14.,-5.,-25.,-45.,-65.)[i]
        p.print(label, -3.53, y, 0.0, 5.68 if i == 3 else 8.05, 0.808, "ivory", 0.148)
        if i == 3:
            p.stroke("Overdrive", "ivory", rounded(-3.53, y, 8.24, 9.78, 1.67), 0.0, 1.03, True)
        p.flat("Selector index", "redline" if not i else "ghost", rounded(6.16, y, 4.0, 1.69, 0.74, 5), 0.0)
    for s in p.surfaces:
        x, y, _ = s.points.T
        s.points[:, 2] = top(y) - 8.0 - 2.55 * (x / 85.0) ** 2 - 2.34
    return p.surfaces


def lamp_switch(origin, normal, right, up):
    """Twilight Sentinel and its graduated delay control, owner's book 2-44."""
    p = Face(origin, right, up, normal)
    p.cap("Delay surround", "rimDark", 0, 0, 24.29, -1.92, 2.72, 0.67)
    p.cap("Shaft collar", "graphite", 0, 0, 15.4, 2.42, 3.26, 0.32)
    p.stroke("Shaft reveal", "satinEdge", circle(0, 0, 15.5), 3.34, 0.33, True)
    for t, txt in zip(np.linspace(-0.7, 0.7, 10), "HEADLIGHTS"):
        p.offset(np.sin(t) * 20.3, np.cos(t) * 20.3, 3.0, -np.degrees(t)).print(txt, 0, 0, 0, 2.87, 0.74)
    for turn, label in [(-1, "MAX"), (1, "MIN")]:
        x = turn * 20.17
        p.print("AUTO", x, 3.01, 3.0, 2.03, 0.73)
        p.print(label, x, 0.13, 3.0, 2.1, 0.81)
        p.stroke(
            "Delay arrow",
            "dimmer",
            np.array([[20.57, -2], [19.36, -6.17], [17.5, -9.45]]) * [turn, 1],
            3.01,
            0.39,
        )
        p.flat(
            "Delay arrow",
            "dimmer",
            np.array([[16.53, -10.73], [17.12, -8.1], [18.79, -9.32]]) * [turn, 1],
            3.02,
        )
    for t, length in zip(np.linspace(-0.69, -0.137, 7), np.linspace(4.2, 1.48, 7)):
        p.offset(0, 0, 3.0, np.degrees(t)).stroke(
            "Delay scale", "ivory", [(0, -21.24), (0, -21.24 + length)], 0.0, 0.64
        )
    p.key("Delay slot", "blackout", 5.37, -18.6, 14.0, 5.91, 2.97, 2.65, 3.18, 0.21)
    p.key("Delay tab", "keyedge", 3.42, -18.6, 8.4, 5.73, 1.91, 2.95, 7.11, 0.71)
    for dx in [1.24, 2.71, 4.22, 5.68]:
        p.key("Delay grip", "radial", dx, -18.6, 0.65, 4.5, 0.33, 7.0, 7.49, 0.2)
    # Knob cap is the original part. Add the filament bulb symbol and rays.
    p.stroke("Lamp", "ivory", circle(0, 0, 3.11, 36), 27.4, 0.76, True)
    p.stroke("Lamp", "ivory", [(-1.43, 2.79), (-1.19, 4.34), (1.19, 4.34), (1.43, 2.79)], 27.4, 0.67)
    for a in np.arange(45, 360, 45):
        p.offset(0, 0, 0, a).stroke("Lamp rays", "ivory", [(0, 4.35), (0, 5.67)], 27.4, 0.76)
    return p.surfaces


def trip_switch(origin, normal, right, up):
    p = Face(origin, right, up, normal)
    for s, pair in zip([1, -1], [("TRIP", "RESET"), ("TRAC", "CNTL")]):
        t = np.linspace(0, np.pi, 50)

        def loop(cut):
            return np.column_stack(
                [np.cos(t) * (21.7 - cut), s * (2.05 + cut + np.sin(t) * (19.23 - 1.64 * cut))]
            )

        p.loft("Trip rocker", "keyedge", [(0.9, loop(0)), (4.3, loop(0.27)), (5.81, loop(1.36))], s < 0)
        p.flat("Trip rocker", "graphite", loop(1.36), 5.81)
        p.key("Trip grip", "keyedge", 0, s * 2.62, 37.77, 2.62, 1.32, 4.9, 7.68, 0.78)
        for j, txt in enumerate(pair):
            p.print(txt, 0, s * 10.7 + 2.23 * (1 - 2 * j), 6.0, 3.12, 0.76, weight=0.153)
    return p.surfaces


def gathered_insert(vertices):
    """Follow the vertical gathered leather seen toward the rear of both doors."""
    grid = vertices.reshape(104, 27, 3).copy()
    x, y, z = grid.transpose(2, 0, 1)
    s = np.sign(x.mean())
    radial = np.linspace(1, 0.001, 27)

    # Cancel the legacy regular ribs, then space irregular tucks in millimetres.
    def smooth(x):
        t = np.clip(x, 0, 1)
        return t * t * (3 - 2 * t)

    x += s * 1.35 * np.cos(y * 0.349) * smooth((y - 61.0) / 116.0) * smooth((1 - radial) / 0.29)
    v = (z - 806.0) / 91.0
    for i, loc in enumerate([89.0, 118.0, 146.0, 173.0, 184.0, 210.0, 236.0, 254.0, 281.0, 311.0, 323.0]):
        d = y - loc - 7.4 * v * np.sin(i * 7.4) - 2.3 * np.cos(3.7 * v + i)
        a = 1.0 + 0.3 * np.sin(9.32 * i)
        x += (
            s
            * a
            * (np.exp(-((d / 3.14) ** 2)) * 4.07 - np.exp(-(((d - 4.3) / 6.5) ** 2)) * 1.75)
            * smooth((1 - radial) / 0.22)
        )
    return grid.reshape(-1, 3)


def strip_line(grid, distance, expected, name, close=False, pitch=4.82, diameter=0.89):
    """Run one row a given distance from the sewn edge along a panel's rulings."""
    strip = np.asarray(grid)
    travel = np.linalg.norm(np.diff(strip, axis=1), axis=2)
    length = np.column_stack([np.zeros(len(strip)), np.cumsum(travel, axis=1)])
    i = (length < distance).sum(axis=1).clip(1, length.shape[1] - 1)
    row = np.arange(len(i))
    a = strip[row, i - 1]
    across = strip[row, i] - a
    t = ((distance - length[row, i - 1]) / np.maximum(travel[row, i - 1], 0.0001)).clip(0, 1)
    path = a + across * t[:, None]
    along = (np.roll(path, -1, axis=0) - np.roll(path, 1, axis=0)) if close else np.gradient(path, axis=0)
    normal = np.cross(along, across)
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1.0e-8)
    normal *= np.where((normal * expected).sum(1, keepdims=True) < 0, -1, 1)
    if close:
        path = np.vstack([path, path[0]])
        normal = np.vstack([normal, normal[0]])
    return embroidered(path, normal, pitch=pitch, diameter=diameter, name=name)


def seat_threads(name, vertices):
    """Use the resculpted panel itself for both the position and the stitch angle."""
    if "cushion apron" in name:
        m = vertices.reshape(-1, 18, 3)
        outward = m[:, 0] - m[:, 0].mean(0)
        outward[:, 2] = 0.0
        yield strip_line(m, 3.13, outward, "Skirt lockstitch", True, 4.37, 0.9)
    if "raised thigh cushion" in name:
        m = vertices.reshape(-1, 34, 3)
        yield strip_line(m, 3.19, [0, 0, 1], "Cushion top stitch", True, 4.37, 0.89)
    if "lumbar roll" in name:
        m = vertices.reshape(91, 47, 3)[:, ::-1]
        yield strip_line(m, 3.34, [0, -1, 0.35], "Lumbar top stitch", False, 4.42, 0.79)
    if "side bolsters" in name:
        m = vertices.reshape(98, 46, 3)[6:-6]
        # The existing welt is at -1.02 radians about each bolster.
        edge = 46 * (1 - 1.02 / (2 * np.pi))
        cut = int(edge)
        first = m[:, cut] + (edge - cut) * (m[:, cut + 1] - m[:, cut])
        guide = m[:, cut] - m.mean(1)
        for panel in [m[:, cut + 1 :, :], m[:, cut::-1, :]]:
            yield strip_line(
                np.column_stack([first[:, None], panel]),
                2.83,
                guide,
                "Shoulder top stitch",
                pitch=4.59,
                diameter=0.92,
            )
    if "head restraints" in name:
        m = vertices.reshape(72, 49, 3)
        for s in [1, -1]:
            width = m[:, ::s]
            # Stitches ride on the two curved end gussets.
            j = 24 * (1 + 0.694)
            start = width[:, 40] + (width[:, 41] - width[:, 40]) * (j - 40)
            guide = start - m[:, 24].mean(0)
            for panel in [width[:, 41:, :], width[:, 40::-1, :]]:
                yield strip_line(
                    np.column_stack([start[:, None], panel]),
                    2.84,
                    guide,
                    "Headrest top stitch",
                    True,
                    4.38,
                    0.89,
                )
    if "map pockets" in name:
        yield strip_line(vertices.reshape(58, 36, 3)[:, ::-1], 5.2, [0, 1, -0.3], "Map pocket stitch")


def rear_arch(x):
    """Integrated padded crest on each outboard rear backrest."""
    a = np.linspace(-1.0, 1.0, 95)[:, None]
    u = np.sin(a * np.pi / 2) * 0.99995
    span = np.maximum(0, 1 - u * u)
    base = 918.0 - 3.46 * u**2
    h = 157.5 * span**0.6
    q = np.linspace(0, 1, 49)
    y0 = 1141.2 + 17.0 * u**2
    for back in (False, True):
        height = base + q * h
        y = (
            y0
            + 0.37 * (height - base)
            + span**0.45
            * (72.0 + (82.0 if back else -82.0) * np.sin(q * np.pi) ** 0.61 - 64.0 * (1 - q) ** 5)
        )
        X = x + u * 177.0 + 0.0 * q
        grid = np.stack([X, y, height], axis=2)
        panel = panel_grid(
            "Rear crest lining" if back else "Rear head restraint", "hide" if back else "seat", grid
        )
        if back:
            panel.faces = panel.faces[:, ::-1]
        yield panel
        if not back:
            yield strip_line(grid, 3.25, [0, -1, 0], "Rear crest seam")
            yield strip_line(grid[:, ::-1], 4.0, [0, -1, 0.4], "Rear crest edge")


def cap_ends(vertices, shape, name, finish):
    """Close an existing ring at its sample centroid."""
    grid = vertices.reshape(*shape, 3)
    i = np.arange(shape[0])
    f = np.column_stack([i, np.roll(i, -1), np.full_like(i, len(i))])
    for j in [0, -1]:
        edge = grid[:, j]
        yield Surface(name, finish, np.vstack([edge, edge.mean(0)]), f[:, ::-1] if j == 0 else f)


def shelf_return(vertices):
    """Return behind the backrest without moving the speakers or window flange."""
    v = vertices.copy()
    x, y, _ = v.T
    u = np.clip((1377.0 - y) / 211.0, 0.0, 1.0)
    t = np.clip((610.0 - np.abs(x)) / 206.0, 0.0, 1.0)
    y += 68.0 * (u * u * (3 - 2 * u)) * t * t * (3 - 2 * t)
    return v
