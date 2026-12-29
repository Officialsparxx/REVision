"""Documented dimensions and the datums derived from them.

Vehicle frame in millimetres. Origin midway between the front hub centres,
+X vehicle left, +Y aft, +Z up. Source keys refer to packs/gm-3800.json.
"""

DOCUMENTED = {
    # name: (value in mm, source key, native value)
    "length": (4991.0, "gp98Guide", "4991 mm, sedan"),
    "width": (1846.0, "gp98Guide", "1846 mm"),
    "height": (1390.0, "gp98Guide", "1390 mm"),
    "wheelbase": (2807.0, "gp98Guide", "2807 mm"),
    "front_track": (1568.0, "gp", "156.8 cm, 1997 US manual"),
    "rear_track": (1552.0, "gp", "155.2 cm, 1997 US manual"),
    "rim_diameter": (16 * 25.4, "gp98Guide", "16 in"),
    "rim_width": (6.5 * 25.4, "gp98Guide", "6.5 in"),
    "bolt_circle": (115.0, "gpRim1997", "5 x 115 mm"),
    "rotor": (278.0, "G97Disc", "278 mm, front and rear"),
    "front_rotor_thickness": (32.2, "G97Disc", "32.2 mm"),
    "rear_rotor_thickness": (11.0, "G97Disc", "11 mm"),
}
# Whole-centimetre Transport Canada landmarks for the 1997 sedan, row 490.
# F and G locate the axles. The others are held out for the check.
CVS = {"A": 1270.0, "B": 740.0, "C": 380.0, "D": 750.0, "E": 1200.0, "F": 1090.0, "G": 1100.0}

LENGTH, WIDTH, HEIGHT, WB = (DOCUMENTED[k][0] for k in ("length", "width", "height", "wheelbase"))
TRACK = (DOCUMENTED["front_track"][0], DOCUMENTED["rear_track"][0])
# Split the rounding residual equally between the two overhangs.
_residual = LENGTH - WB - CVS["F"] - CVS["G"]
FRONT = CVS["F"] + _residual / 2
REAR = CVS["G"] + _residual / 2
NOSE, TAIL = -FRONT, WB + REAR
TIRE_WIDTH = 225.0
TIRE_RADIUS = DOCUMENTED["rim_diameter"][0] / 2 + 0.60 * TIRE_WIDTH
# Estimated from the drawn wheel centre, scaled by the documented height.
HUB_HEIGHT = 330.8
GROUND = -HUB_HEIGHT
ROOF = HEIGHT - HUB_HEIGHT
# Packing pivot shared with the front cradle pack. It cancels in the viewer.
PIVOT = (0.0, -1458.292, 325.4266)
