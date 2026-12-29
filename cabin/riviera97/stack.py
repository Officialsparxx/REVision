"""1997 Riviera CD/cassette face and dual automatic climate control.

The local origin is the recorded fascia centre from the existing IP study.
All depths, dimensions and edge radii here are visual estimates in mm.
See docs/riviera-cabin.md for the registration, exclusions and reference views.
"""

import numpy as np

from .surfaces import Face, circle, rounded, unit
from .typeface import numeric

# sRGB appearance choices under neutral light, metalness and perceptual roughness.
FINISHES = {
    "graphite": ("27282c", 0.10, 0.48),
    "softkey": ("323337", 0.06, 0.46),
    "keyedge": ("191a1d", 0.05, 0.35),
    "blackout": ("08090c", 0.02, 0.75),
    "lensBlack": ("0b1418", 0.23, 0.21),
    "lensTrim": ("15171c", 0.23, 0.31),
    "satinEdge": ("56585a", 0.4, 0.32),
    "radial": ("45474a", 0.12, 0.58),
    "ivory": ("f6f4e9", 0.03, 0.57),
    "dimmer": ("a9a79c", 0.18, 0.56),
    "phosphor": ("74ffbe", 0.02, 0.41),
    "clockOnly": ("74ffbe", 0.02, 0.41),
    "frequencyOnly": ("192528", 0.18, 0.39),
    "amberText": ("ffb64c", 0.02, 0.43),
    "warmText": ("f54338", 0.02, 0.43),
    "metric": ("78bed1", 0.025, 0.57),
    "dialAmber": ("ffb64c", 0.02, 0.56),
    "ghost": ("192528", 0.18, 0.39),
    "climateRed": ("c33c39", 0.05, 0.55),
    "climateBlue": ("346fbd", 0.05, 0.54),
    "burl": ("a35e30", 0.07, 0.26),
    "bead": ("b77e50", 0.25, 0.24),
    "dialInk": ("202125", 0.03, 0.60),
    "dialRing": ("34353a", 0.08, 0.55),
    "mask": ("333438", 0.11, 0.55),
    "redline": ("d94538", 0.04, 0.5),
    "pianoBlack": ("111417", 0.14, 0.245),
    "rimDark": ("0f1115", 0.06, 0.34),
    "shiftHide": ("202024", 0.03, 0.382),
    "matFelt": ("333337", 0.0, 0.94),
    "shiftLace": ("494746", 0.02, 0.59),
}


# Pictorial push-to-extend travel. The original mechanism is not dimensioned.
KNOB_TRAVEL = 5.15


def panel(origin=(0, -695.48536, 844), slope=0.25764):
    normal = unit([0, 1, slope])
    right = np.array([-1.0, 0, 0])
    return Face(np.array(origin), right, np.cross(normal, right), normal)


def surround(p):
    # Perimeter returns and actual openings, including a radiused highlight at each aperture.
    rings = [(0, 57, 184, 50, 7), (0, -29, 184, 105, 9)]
    apertures = []
    for x, y, w, h, r in rings:

        def lip(cut):
            return rounded(x, y, w + 2 * cut, h + 2 * cut, r + cut, 12)

        apertures.append(lip(2.1))
        p.loft(
            "Reveal",
            "burl",
            [
                (5.9, lip(2.1)),
                (5.8, lip(1.3)),
                (5.38, lip(0.54)),
                (4.4, lip(0.05)),
                (1.0, lip(0)),
                (-5.0, lip(0)),
            ],
        )
        p.stroke("Inner bead", "bead", lip(1.85), 6.0, 0.35, True)
    boundary = rounded(0, 0, 203, 183, [5, 5, 12, 12], 12)
    p.loft(
        "Rolled edge",
        "burl",
        [
            (-14.0, rounded(0, 0, 204, 184, [6, 6, 14, 14], 12)),
            (1.0, rounded(0, 0, 207, 187, [6, 6, 14, 14], 12)),
            (4.45, rounded(0, 0, 206.6, 186.6, [6, 6, 14, 14], 12)),
            (5.56, rounded(0, 0, 205, 185, [5, 5, 13, 13], 12)),
            (5.9, boundary),
        ],
    )
    p.flat("Wood applique", "burl", boundary, 5.9, apertures)


def arrow(p, x, y, z, w, up, fill=None):
    vertices = [(x - w / 2, y - up * w * 0.22), (x + w / 2, y - up * w * 0.22), (x, y + up * w * 0.31)]
    if fill:
        p.flat("Arrow", fill, vertices, z)
    else:
        p.stroke("Chevron", "ivory", vertices, z, 0.43, True)


def button(p, name, x, y, w, h, r=1.55, d=10.85, legend=None, size=2.57):
    p.key(name + " seat", "blackout", x, y, w + 1.55, h + 1.45, np.array(r) + 0.68, 5.0, 7.8, 0.45)
    # Rounded keycap inside the moulding. A narrow shoulder is visible along
    # the top and sides, with more projection at the ends of a rocker.
    p.key(name, "softkey", x, y, w, h, r, 7.3, d, 0.91)
    if name in ("SEEK", "TUNE", "TEMP", "FAN", "AIR"):
        for side in [-1, 1]:
            p.key("Rocker shoulder", "keyedge", x, y+side*(h/2-1.35),
                  w-2.79, 1.38, .64, d-.19, d+.47, .29)
    if legend:
        p.print(legend, x, y, d + 0.16, size, 0.59)
    return d + 0.16


VOLUME_CENTER=(-66.,-49.8)


def tuner(p, *, removed=False):
    """Left control bank, with continuous up/down rockers and an indexed volume knob."""
    p.key("Tuner surround", "keyedge", -66.0, -1.6, 40.5, 44.0, [1, 7, 7, 1], 5.0, 7.25)
    for col, x in enumerate([-76.0, -56.5]):
        top, middle, lower = [("P SCAN", "SEEK", "SOURCE"), ("EJECT", "TUNE", "AM-FM")][col]
        rounded_end = 5 if col == 0 else 1.35
        with p.channel("scan" if not col else "ejectDisc"):
            button(p, top, x, 10.0, 17.3, 11.0, [1.5, rounded_end, 1.5, 1.5], legend=top, size=2.44)
            if col:
                p.key("CD eject index","keyedge",x,6.81,10.27,1.03,.48,10.62,11.48,.23)
        with p.channel(middle.lower()):
            h = button(p, middle, x, -12.85, 17.3, 25.8, [1.5, 1.5, rounded_end, 1.5], legend=middle)
            for s in [-1, 1]:
                arrow(p, x, -12.85 + s * 6.33, h, 6.17, s)
        with p.channel("band" if col else "source"):
            button(
                p,
                lower,
                x,
                -75.1,
                18.0,
                8.2,
                [1, 1, 5 if not col else 1, 5 if col else 1],
                legend=lower,
                size=2.28,
            )
    p.print("VOLUME", -66.0, -32.65, 6.45, 2.55, 0.60)
    for x, labels in [(-82.0, ("PUSH", "ON/OFF")), (-50.0, ("AUTO", "SET"))]:
        for i, s in enumerate(labels):
            p.print(s, x, -31.5 - i * 2.49, 6.43, 1.76, 0.68, finish="dimmer")
    with p.channel("autoSet"):
        button(p, "Auto set", -47.3, -43.4, 5.7, 7.7, 2.0, 8.4)
    p.cap("Security lamp","lensTrim",-47.06,-57.72,1.67,5.93,6.51,.19,30)
    p.cap("Security lens","dialInk",-47.06,-57.72,1.32,6.23,6.66,.2,30)
    p.stroke("Security badge", "dimmer", rounded(-50.7, -66.9, 10.1, 2.76, 0.46), 6.44, 0.26, True)
    p.print("THEFTLOCK", -50.7, -66.9, 6.47, 1.28, 0.56, finish="dimmer", weight=0.16)
    x, y = VOLUME_CENTER
    with p.channel("power"):
        p.cap("Volume socket", "blackout", x, y, 15.3, 5.7, 6.85)
        for start, end in [(-48, -25), (-20, 87), (93, 189)]:
            t = np.radians(np.linspace(start, end, 42))
            p.stroke(
                "Volume arc", "dimmer", np.stack([x + 14.83 * np.cos(t), y + 14.83 * np.sin(t)], 1), 7.05, 1.45
            )
    with p.channel("volume"):
        p.revolve(
            "Volume skirt",
            "keyedge",
            x,
            y,
            [
                (6.0, 11.9),
                (7.1, 13.65),
                (8.0, 13.92),
                (9.0, 13.85),
                (10.18, 12.9),
                (10.5, 12.75),
            ],
            528,
        )
        # Profiled ribs share one surface so the diameter stays independent
        # of the number of grooves. The photographic pitch is approximate.
        a=np.arange(132*4)*(2*np.pi/(132*4))
        def rim(k):
            r=(12.75+k*.19*np.tile([0.,.72,1.,.72],132))
            return np.column_stack((x+r*np.cos(a),y+r*np.sin(a)))
        p.loft("Volume grip","keyedge",[(10.5,rim(0.)),(10.99,rim(1.)),(20.94,rim(1.)),(21.39,rim(0.))])
        p.revolve("Volume lip","keyedge",x,y,[(21.39,12.75),(22.2,12.44),(22.65,11.68)],528)
        p.cap("Volume face", "keyedge" if removed else "radial", x, y, 11.95, 21.41, 23.1, 0.74, 96)
        indicator=p.offset(x,y,0.,90. if removed else 197.)
        indicator.key("Volume pointer", "ivory",8.91,0.,4.31,1.61,.79,22.95,23.38,.18)


def disc(p, *, media=False):
    # The dark throat sits below the lip. The cassette and CD are different openings.
    x, y = 20.0, 8.8
    p.key("CD and clock gasket", "blackout", 20.0, -5.5, 131.2, 46.4, [7, 2, 2, 7], 5.64, 7.86, 1.46)
    cut = rounded(x, y, 123.0, 7.1, 3.54, 14)
    p.key(
        "Smoked display",
        "lensBlack",
        20.0,
        -5.5,
        128.9,
        44.0,
        [6.78, 1.5, 1.5, 6.78],
        6.25,
        9.39,
        1.24,
        [cut],
    )
    p.loft(
        "CD slot lining",
        "lensTrim",
        [
            (9.39, cut),
            (8.46, rounded(x, y, 121.0, 5.66, 2.82, 14)),
            (7.8, rounded(x, y, 120.8, 4.82, 2.39, 14)),
        ],
    )
    p.flat("CD slot", "blackout", rounded(x, y, 121.0, 5.0, 2.4), 7.85)
    for sign in (-1,1):
        p.key("Disc felt lip", "rimDark", x, y+sign*1.31, 113.5, 1.79, .84, 7.78, 8.09, .13)
    p.stroke("Display rim", "graphite", rounded(20.,-5.5,127.4,42.65,[5.85,1.,1.,5.85],16), 9.41,.36,True)
    for s in [-1, 1]:
        p.flat(
            "Slot guide",
            "satinEdge",
            [(x + s * 58.0, y - 1.73), (x + s * 60.38, y), (x + s * 58.8, y + 1.59)],
            8.0,
        )
    p.print("COMPACT", 75.2, 2.38, 9.57, .84, .74, weight=.168)
    p.print("DISC", 75.2, .27, 9.57, 2.43, .69, weight=.17)
    p.print("DIGITAL AUDIO", 75.2, -1.75, 9.59, 1.02, 0.53, weight=0.17)
    # The same seven-segment cells display either the clock or an FM station.
    # The decimal is to the left of the final digit. No duplicate face layer.
    numeric(p,"10:34",12.,-13.24,9.62,11.72,.52,name="Clock and frequency",addressable=True)
    p.cap("Frequency point","frequencyOnly",22.07,-20.15,.78,9.46,9.62,.05,18)
    # Band and memory bank annunciators share one amber row.
    for label, x, lit in [("AM", -33.15, False), ("FM", -25.5, True),
                          ("1", -21.74, True), ("2", -18.79, False)]:
        with p.channel("display.band"+label):
            p.print(label, x, -15.25, 9.62, 2.87, 0.61, "amberText" if lit else "ghost",name="Band")
    with p.channel("display.manual"):
        p.print("MANUAL", 60.7, -10.0, 9.62, 2.36, 0.57, "amberText")
    # Faint legends behind the smoked lens. The setting sequence comes from
    # the owner's book. Individual unlit legend positions are estimated.
    for tag, text, x, y in [
        ("class","CLASS",42.75,-10.), ("rock","ROCK",42.75,-14.91),
        ("pop","POP",42.75,-19.81), ("jazz","JAZZ",59.5,-14.91),
        ("talk","TALK",59.5,-19.81), ("cw","C & W",74.,-14.91),
        ("scan","SCAN",74.,-19.81),
    ]:
        with p.channel("display."+tag):
            p.print(text,x,y,9.62,2.32,.59,"ghost",name="Tone and scan")
    p.print("ST", -23.0, -20.78, 9.58, 2.36, 0.6, "ghost")
    if media:
        media_indicators(p)
        return
    for label, x, y in [("TAPE IN", -20.2, -8.6), ("CD", -9.3, -8.6)]:
        p.print(label, x, y, 9.58, 2.36, 0.6, "ghost")


def audio_settings(p):
    p.key("Audio shelf", "blackout", 22.0, -38.85, 124.0, 13.4, [6, 6, 1, 1], 6.0, 7.8, 0.35)
    p.key("Audio controls", "softkey", 22.0, -38.85, 122.7, 12.2, [5.75, 5.75, 0.8, 0.8], 7.0, 8.85, 0.51)
    with p.channel("tone"):
        p.key("Tone rim","graphite",-28.,-38.74,15.34,7.71,3.78,8.49,9.23,.31)
        p.key("Tone","pianoBlack",-28.,-38.74,13.89,6.1,3.,9.,11.09,1.24)
        p.print("TONE",-28.,-38.74,11.26,2.06,.61)
    for i, (x, label) in enumerate(
        zip([-6.0, 10.74, 27.6, 44.45, 61.25, 75.1], ["BASS", "TREB", "FADE", "BAL", "HRS", "MIN"])
    ):
        y = -38.5
        r = 3.31 if i < 4 else 2.04
        # The socket stays seated when a push-to-extend knob is out.
        p.cap(label+" collar","blackout",x,y,r+.68,8.42,9.4)
        with p.channel(label.lower()):
            if i<4:
                p.revolve(label,"keyedge",x,y,[(3.81,2.77),(9.21,2.77),(9.54,3.16),
                                                (9.91,r),(11.64,r),(11.94,3.17)])
                p.revolve(label+" crown","pianoBlack",x,y,[(11.88,3.19),(12.23,3.12),
                            (12.65,2.78),(13.01,2.21),(13.24,1.48),(13.35,.61)])
                p.flat(label+" crown","pianoBlack",circle(x,y,.61,54),13.35)
                p.cap(label+" index","dimmer",x-.53,y+1.85,.36,12.85,13.27,.08,16)
            else:
                p.cap(label,"pianoBlack",x,y,r,9.15,10.69,.69)
        left = x - r - 3.12
        p.stroke(
            "Leaders", "ivory", [(left, y - 1.07), (left, y + 0.38), (x - r - 1.14, y + 0.38)], 9.07, 0.34
        )
        p.print(label, left - 0.16, y - 2.83, 9.05, 1.67, 0.65, weight=0.147)


def media_indicators(p):
    """Control functions are documented. Unlit glass artwork is inferred."""
    for tag, text, x, y, h in [
        ("tapeIn","TAPE",-22.16,-8.6,2.36), ("inside","IN",-15.78,-8.6,2.36),
        ("discIn","CD",-9.3,-8.6,2.36), ("side","SIDE",-33.3,-20.78,2.36),
        ("play","PLAY",-11.32,-15.25,2.31), ("track","TRACK",-11.32,-20.78,2.17),
        ("rand","RAND",33.65,-13.6,2.0), ("autoSet","AUTO SET",8.,-23.54,2.06),
    ]:
        with p.channel("display."+tag):
            p.print(text,x,y,9.62,h,.59,"ghost",name="Media")
    for sign,tag,x in [(-1,"sideA",-38.86),(1,"sideB",-33.41)]:
        with p.channel("display."+tag):
            p.flat("Direction","ghost",[(x-1.73*sign,-9.97),(x+1.84*sign,-8.60),
                (x-1.73*sign,-7.23)],9.62)
    with p.channel("display.nr"):
        noise_symbol(p,-39.65,-15.25,9.62,"ghost")


def noise_symbol(p,x,y,z,ink):
    for side in (-1,1):
        t=np.linspace(-np.pi/2,np.pi/2,16)
        edge=np.column_stack([np.cos(t)*1.1-1.12,np.sin(t)*1.23])
        p.stroke("Noise reduction mark",ink,edge*[side,1]+[x,y],z,.36,True)


def flap(p):
    """Empty cassette well. The loaded appearance occupies a separate part."""
    p.key("Cassette flap", "keyedge", 22.0, -55.44, 62.5, 10.77, 0.74, 7.24, 8.29, 0.41)
    p.print("DOLBY NR", 23.0, -55.3, 8.47, 1.82, .61, "dimmer")
    noise_symbol(p,13.2,-55.3,8.47,"dimmer")
    p.stroke("Noise reduction badge", "dimmer", rounded(23.0, -55.3, 14.5, 3.88, 0.47), 8.45, 0.28, True)


def cartridge(p):
    """Only the edge seen in the photographed deck. No transport or internal geometry."""
    y=-56.07
    p.key("Cassette shadow","blackout",22.,-55.44,63.12,10.91,.85,7.42,7.73,.12)
    holes=[rounded(9.,y,6.91,2.95,1.25),circle(26.53,y,1.67,32)]
    holes.extend(rounded(x,y,1.42,3.03,.46) for x in (18.41,38.48))
    p.key("Loaded cassette edge","graphite",22.,y,57.89,7.42,.68,7.58,8.32,.31,holes)
    for i,cut in enumerate(holes):
        centre=cut.mean(axis=0)
        p.loft("Shell aperture","keyedge",[(8.32,cut),(7.84,.9*(cut-centre)+centre)])
        p.flat("Aperture shadow","blackout",cut,7.83)
        if i==1:
            p.cap("Recessed spot","dimmer",*centre,.97,7.79,8.02,.09,27)
            p.stroke("Edge recess","satinEdge",circle(*centre,.78,28),8.06,.19,True)
    for x,w in [(.86,14.43),(16.82,8.08),(33.25,9.47),(45.15,10.71)]:
        p.key("Cassette joint","rimDark",x,y-1.92,w,.24,.11,8.28,8.45,.04)
    p.stroke("Shell edge","radial", [(-6.21,y+3.22),(49.94,y+3.22)],8.4,.35)


def cassette(p, *, separate=False):
    p.key("Tape surround", "graphite", 22.0, -55.02, 124.0, 18.8, 1.0, 5.9, 7.31)
    p.key("Recess", "blackout", 22.0, -55.02, 72.9, 16.43, 2.0, 6.84, 7.61)
    p.loft(
        "Tape well",
        "lensTrim",
        [
            (7.55, rounded(22, -55.0, 72.9, 16.43, 2.0)),
            (9.2, rounded(22, -55.0, 72.81, 16.2, 2.0)),
            (9.46, rounded(22, -55.0, 71.35, 14.91, 1.75)),
            (8.31, rounded(22, -55.0, 68.9, 12.87, 1.5)),
            (7.65, rounded(22, -55.0, 67.12, 11.91, 1.2)),
        ],
    )
    for sign in (-1, 1):
        p.key("Tape guide", "dimmer", 22.0 + sign * 33.32, -55.46, 1.27, 8.8, 0.23, 7.37, 8.4, 0.24)
    if not separate:
        flap(p)
    for i, txt in enumerate(["EJECT", "RECALL"]):
        x = -30.15 + i * 104.5
        with p.channel("recall" if i else "ejectTape"):
            button(p, "Tape " + txt, x, -55.14, 16.45, 14.46, 1.3, legend=txt, size=2.31)
            if not i:
                p.key("Raised index", "keyedge", x, -59.59, 9.46, 1.13, 0.53, 10.74, 11.57, 0.23)
    for i, txt in enumerate(["PREV", "NEXT", None, None, "SIDE", "RAND"]):
        x = -30.15 + i * 20.9
        with p.channel(f"preset{i+1}"):
            button(
                p,
                "Preset " + str(i + 1),
                x,
                -72.7,
                18.18,
                14.52,
                [1.34, 1.34, 5 if i == 0 else 1.4, 5 if i == 5 else 1.4],
            )
            p.stroke("Preset surround","satinEdge",rounded(x,-69.51,13.25,5.8,2.85),10.93,.31,True)
            p.key("Preset insert", "pianoBlack", x, -69.51, 12.53, 5.29, 2.55, 10.71, 11.92, 0.94)
            p.print(str(i + 1), x, -69.51, 12.09, 2.52, 0.61)
            if txt:
                p.print(txt, x, -75.97, 11.04, 2.59, 0.60)
            else:
                s = 1 if i == 3 else -1
                for ox in [-1.97, 1.97]:
                    p.flat(
                        "Transport arrows",
                        "ivory",
                        [(x + ox + s * 1.8, -75.8), (x + ox - s * 1.66, -77.07), (x + ox - s * 1.66, -74.53)],
                        11.04,
                    )


def radio(p):
    p.key("Receiver return", "blackout", 0.0, -29.0, 183.5, 104.3, 8.65, -11.8, 4.31, 2.2)
    p.key("Delco fascia", "graphite", 0.0, -29.0, 181.73, 103.74, 8.01, 2.07, 6.18, 1.5)
    tuner(p)
    disc(p, media=True)
    audio_settings(p)
    cassette(p, separate=True)


def fan(p, x, y, d, size, finish, *, on_glass=False):
    if on_glass:
        p.flat("Fan hub",finish,circle(x,y,size*.16,14),d)
    else:
        p.cap("Fan hub", finish, x, y, size * 0.16, d - 0.23, d, 0.04, 14)
    for a in (0, 90, 180, 270):
        blade = p.offset(x, y, d, a)
        t = np.linspace(-0.14, 1.86 * np.pi, 24)
        pts = np.stack([size * (0.39 + 0.34 * np.cos(t)), size * (0.503 + 0.48 * np.sin(t))], 1)
        pts[-1] = [0, 0]
        blade.stroke("Fan blade", finish, pts, 0.0, size * 0.103, True)


def demist(p, x, y, d, front):
    if front:
        t = np.linspace(-1.0, 1.0, 19)
        edge = np.column_stack([3.53 * t, 1.83 - 0.95 * t * t]).tolist() + [(2.2, -1.48), (-2.2, -1.48)]
    else:
        edge = rounded(0, 0.24, 6.93, 3.95, 0.3)
    p.stroke("Defrost icon", "ivory", np.array(edge) + [x, y], d, 0.34, True)
    for off in [-1.23, 0, 1.23]:
        p.stroke(
            "Heat",
            "ivory",
            np.array([[-0.15, -2.44], [0.16, -1.5], [-0.17, -0.86], [0, 0.69]]) + [x + off, y],
            d,
            0.27,
        )
        arrow(p, x + off, y + 0.63, d, 1.0, 1, "ivory")


def climate(p):
    p.key("Climate return", "blackout", 0.0, 57.0, 183.5, 49.66, 6.6, -8.5, 5.4, 2.11)
    p.key("ComforTemp", "keyedge", 0.0, 57.0, 180.45, 47.6, 5.83, 4.21, 7.3, 1.05)
    for x, keys in [(-76.0, ("AUTO", "OFF")), (59.0, ("VENT", "RECIRC")), (77.45, ("FRONT", "REAR"))]:
        for s, txt in zip((1, -1), keys):
            y = 57.0 + s * 10.71
            r = [1.41] * 4
            if x < 0 or x > 70:
                r[(1 if x < 0 else 0) if s > 0 else (2 if x < 0 else 3)] = 4.0
            with p.channel(txt.lower()):
                d = button(p, txt, x, y, 16.49, 19.02, r)
                p.key("Indicator","dimmer",x,y+s*6.63,7.35,1.63,.78,10.69,11.13,.13)
                if x > 70:
                    demist(p, x, y + 2.16, d, txt == "FRONT")
                p.print(txt, x, y - (2.23 if x > 70 else 0.48 * s), d, 2.68, 0.58)
            with p.channel("display."+txt.lower()):
                p.flat(txt+" indicator","phosphor" if txt=="AUTO" else "ghost",rounded(x,y+s*6.63,6.79,1.31,.61),11.27)
    for i, (x, txt) in enumerate(zip([-57.17, -38.52, -19.83], ["TEMP", "FAN", "AIR"])):
        with p.channel(txt.lower()):
            d = button(p, txt, x, 57.0, 16.55, 40.82, 1.52)
            for s in (1, -1):
                arrow(
                    p,
                    x,
                    57.0 + s * 10.08,
                    d,
                    5.83,
                    s,
                    ("climateRed" if s > 0 else "climateBlue") if not i else "ivory",
                )
                p.key("Rocker grip", "keyedge", x, 57.0 + s * 16.09, 9.43, 3.1, 1.55, 10.62, 12.83, 0.91)
            if i == 1:
                fan(p, x, 59.56, d, 2.51, "ivory")
            if i == 2:
                p.print("FLOW", x, 54.96, d, 2.88, 0.61)
            p.print(txt, x, [57.0, 53.75, 59.03][i], d, 2.86, 0.63)
    p.key("Screen gasket", "blackout", 19.76, 57.0, 60.44, 42.82, 1.49, 6.77, 7.82)
    p.key("Temperature window", "lensBlack", 19.76, 57.0, 58.56, 41.83, 1.0, 7.35, 8.39, 0.4)
    numeric(p, "34", 25.0, 54.25, 8.63, 8.52, 0.52, name="Temperature", addressable=True)
    with p.channel("display.ext"):
        p.print("EXT", 21.5, 46.44, 8.63, 2.2, 0.65, "phosphor")
    p.print("F", 30.0, 46.44, 8.63, 2.36, 0.68, "phosphor")
    p.stroke("Degrees", "phosphor", circle(28.19, 47.22, 0.59, 18), 8.64, 0.26, True)
    with p.channel("display.blower"):
        fan(p, 28.59, 64.33, 8.62, 3.35, "phosphor",on_glass=True)
        p.stroke(
            "Fan scale", "phosphor", [(11.7,65.86),(11.7,61.86),(24.34,61.86),(24.34,65.86)], 8.62, 0.42
        )
    # The manual describes the outlet arrows but does not dimension the
    # dark portions of the display. Their artwork and locations are estimates.
    for tag,y,angle in [("windshield",65.5,38.),("mid",56.75,0.),("floor",48.,-38.)]:
        with p.channel("display."+tag):
            p.offset(2.,y,0.,angle).flat("Air direction","ghost",[
                (-5.,-.58),(1.36,-.58),(1.36,-1.87),(5.,0.),(1.36,1.87),(1.36,.58),(-5.,.58)
            ],8.62)
    for i in range(7):
        with p.channel(f"display.fan{i+1}"):
            p.flat(
                "Fan level",
                "phosphor" if i < 4 else "ghost",
                rounded(12.9 + i * 1.7, 64.08, 1.3, 2.72, 0.12, 3),
                8.62,
            )


def components():
    for key, build in [("bezel", surround), ("radio", radio), ("flap", flap), ("cartridge", cartridge), ("climate", climate)]:
        p = panel()
        build(p)
        yield key, p.surfaces
