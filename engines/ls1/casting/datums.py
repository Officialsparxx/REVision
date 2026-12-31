"""Frame and design variables for a visual reconstruction, never machine coordinates.

Nominal sizes have inline sources keyed to the source register. An unqualified
local contour, draft, wall, hole clearance, depth or radius is an ESTIMATE from
the views listed for its part. The study has no measured host placement.
"""

from math import cos, pi, sin, sqrt

from study import master

REFERENCE = master()
D = REFERENCE["dimensions"]
PITCH, BORE, DECK = D["pitch"], D["bore"], D["deck"]
STAGGER = D["stagger"]
CYLINDERS = REFERENCE["cylinders"]
INCH = 25.4
R2 = sqrt(2)
SIDES = (1, -1)  # vehicle left, right

# f99, truckin. Centering this overall envelope about the mean of the banks
# is a reconstruction constraint, not a published #1-to-bell face dimension.
MID = (3 * PITCH + STAGGER) / 2
LENGTH = 519.0
FRONT, REAR = MID - LENGTH / 2, MID + LENGTH / 2
RAIL = -66.0  # H75X §5-12. Rounded machine setup reference, not a tolerance.
MAINS = tuple(MID + (i - 2) * PITCH for i in range(5))
MAIN_BORE = (69.871 + 69.889) / 2  # kit, bearing housing
LIFTER = (21.417 + 21.443) / 2  # kit
CAM = 4.885 * INCH  # rottler. Summit gives a different value.
CAM_SIZES = tuple(c * INCH for c in (2.327, 2.3171, 2.3073, 2.3171, 2.327))  # clevite
# Estimated external boundaries of the cast-in liners. Only the bore is specified.
LINER_RADIUS, LINER_DEPTH = 52.0, 139.0
DECK_BOLT = 52.0  # transverse distance either way from bore axis, deck survey
# Rottler prints duplicated and off-pattern entries. The following is an
# explicitly inferred regularization of the first two locations on each bank.
LIFTER_PAIR = {1: (1.404, 3.227), -1: (1.173, 3.00)}
CAP_HOLES = (-66, -42.5, 42.5, 66)
CAP_HALF = 104.0
# Recessed seat visible in side views. The photographic solve gives about
# 117.5 mm to the fastener centre in X, which includes the head projection.
CROSS_Z, CROSS_SEAT = -52, 117.5

# Inherited SBC layout is provisional on the LS1. Dowel line is above the crank.
# The peak replaces one shoulder. X positive is on the left when seen from aft.
DOWEL_Z = 2.32 * INCH
DOWELS = tuple((s * 7.69 * INCH, DOWEL_Z) for s in SIDES)
DOWEL_D = 0.621 * INCH
REAR_BOLTS = (
    (0, DOWEL_Z + 6.90 * INCH),
    ((11.79 - 7.69) * INCH, DOWEL_Z + 4.70 * INCH),
    *((s * 15.49 * INCH / 2, DOWEL_Z + row * INCH) for s in SIDES for row in (1.88, -1.88)),
)
BELL_DEPTH = 5.5 * INCH  # bh-depth, not a GM machining print
EAR = 16  # estimated height of the engine-side lugs
PAN_EARS = ((108.5, -174), (-108.5, -174))
# Three-view least squares on tremec. Rounded to 0.5 mm to locate the sketches.
# Rounding is not an uncertainty bound.
GEAR_BOLTS = (
    (98, 98.5),
    (-79.5, 113.5),
    (144, 24.5),
    (-138.5, 48),
    (-145, -56),
    (-72, -159),
    (43.5, -168.5),
    (112, -146),
)
GEAR_PINS = ((141.5, 8), (-140, 28))

# pan-profile. Chain from the front of the shallow floor to the rear face.
# The flange projects forward of that floor. The 21.03 in callout in plan
# starts at a front fastener line. Rear face is flush in the study only.
PAN_FRONT = REAR - (4.30 + 5.04 + 11.71) * INCH
SUMP = REAR - 11.71 * INCH
SHALLOW, SHOULDER, STEP, FLOOR, HEEL = (RAIL - a * INCH for a in (1.38, 2.16, 3.10, 5.62, 5.32))
# underside and gasket. The circular LH pad near the fourth main appears
# unpierced, and the final LH hole is on the ear outside the oil transfer port.
RAIL_ROWS = {-1: (-246, -139, -56, 53, 166.5), 1: (-246, -139, -33, 126)}
RAIL_HOLES = tuple((s * 119, MID + y) for s in SIDES for y in RAIL_ROWS[s]) + ((134, MID + 242),)
RAIL_BLANK = (119, MID + 51)
# Approximate centres from the gasket and replacement pan. The front
# transverse locations also use the pan2 plan. Both cover pairs, wall
# bosses and port mouths remain estimates. See survey.pan_registration.
COVER_FRONT = tuple((x, REAR - 21.03 * INCH) for x in (-89, 73))
COVER_REAR = tuple((x, REAR - 16) for x in (-85, 85))
TRANSFER = tuple((119, REAR - y) for y in (91, 59))

# Clevis faces have no registered shell-to-cradle dimensions. These local pads
# and the bushing pose are estimates. The hole separations are reported in mm.
MOUNT_DY, MOUNT_DZ = 112, 78
MOUNT_ANGLE = pi / 4
MOUNT_N, MOUNT_U = 147, 91
MOUNT_X, MOUNT_Y, MOUNT_Z = (MOUNT_N + MOUNT_U) / R2, MAINS[1] + MOUNT_DY / 2, (MOUNT_N - MOUNT_U) / R2
MOUNT_HOLES = tuple((dy * MOUNT_DY / 2, dz * MOUNT_DZ / 2) for dy in SIDES for dz in SIDES)


def station(side, i):
    return i * PITCH + (0 if side == 1 else STAGGER)


def deck_point(side, u, y, n=DECK):
    """u increases toward the exhaust rail, n is height along the bore axis."""
    return (side * (n + u) / R2, y, (n - u) / R2)


def bank(side):
    return (side / R2, 0, 1 / R2)


def pad_normal(s):
    """Normal out of block. The second tangential direction follows the bank."""
    return (s * cos(MOUNT_ANGLE), 0, -sin(MOUNT_ANGLE))


def pad_point(s, dy=0, dz=0, outward=0):
    a, _, b = pad_normal(s)
    return (s * MOUNT_X + a * outward - s * b * dz, MOUNT_Y + dy, MOUNT_Z + b * outward + s * a * dz)
