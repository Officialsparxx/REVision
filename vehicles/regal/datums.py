"""Documented dimensions and the datums derived from them.

Vehicle frame in millimetres. Origin midway between the front hub centres,
+X vehicle left, +Y aft, +Z up. Source keys refer to packs/gm-3800.json.
"""

DOCUMENTED = {
    # name: (value in mm, source key, native value)
    "length": (4984.0, "reg98ca", "4984 mm"),
    "width": (1845.0, "reg98ca", "1845 mm"),
    "height": (1438.0, "reg98ca", "1438 mm"),
    "wheelbase": (2769.0, "reg98ca", "2769 mm"),
    "front_track": (1576.0, "reg98ca", "1576 mm"),
    "rear_track": (1556.0, "reg98ca", "1556 mm"),
    "rim_diameter": (16 * 25.4, "reg98ca", "16 in, standard on the GS"),
    "rim_width": (6.5 * 25.4, "reg98ca", "6.5 in"),
    "bolt_circle": (115.0, "rimBuick", "5 x 115 mm"),
    # Replacement rotor listings for this car.
    "rotor": (278.0, "dimBR55036", "278 mm, front and rear"),
    "front_rotor_thickness": (32.25, "dimBR55036", "32.25 mm"),
    "rear_rotor_thickness": (11.0, "dimBR55039", "11 mm"),
}
# Whole-centimetre Transport Canada landmarks for the 1998 sedan, row 48.
# F and G locate the axles. The others are held out for the check.
CVS = {"A": 1250.0, "B": 720.0, "C": 380.0, "D": 760.0, "E": 1150.0, "F": 1090.0, "G": 1130.0}

LENGTH, WIDTH, HEIGHT, WB = (DOCUMENTED[k][0] for k in ("length", "width", "height", "wheelbase"))
TRACK = (DOCUMENTED["front_track"][0], DOCUMENTED["rear_track"][0])
# Split the rounding residual equally between the two overhangs.
_residual = LENGTH - WB - CVS["F"] - CVS["G"]
FRONT = CVS["F"] + _residual / 2
REAR = CVS["G"] + _residual / 2
NOSE, TAIL = -FRONT, WB + REAR
# P225/60R16, standard on the GS.
TIRE_WIDTH = 225.0
TIRE_RADIUS = DOCUMENTED["rim_diameter"][0] / 2 + 0.60 * TIRE_WIDTH
# On the 1997 1/2 car the hubs stand 304 to 328 mm above the ground in two side photos, 315 mm on
# average, and the photographed roof stands 1119 mm above the hubs. With 319 mm both agree with the
# documented height. Ride height is an estimate.
HUB_HEIGHT = 319.0
GROUND = -HUB_HEIGHT
# Stored positions count from the middle of the wheelbase, which keeps them inside the
# viewer's 16-bit range of 3276.7 mm. The pack records this shift.
PIVOT = (0.0, -WB / 2, 0.0)
