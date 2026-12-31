"""Garage and Blender use the same parked study and inspection frames."""

from .applications import LENGTH, NOSE

# Before conversion each is (eye, look-at, scene width, scene height)
# in the road frame of the lofts. These are cameras, not eye points.
POSITIONS = {
    "dashboard": ("Dashboard", (0, 1610, 1168), (0, 710, 758), 1780, 954),
    "driver": ("Steering wheel", (384, 1396, 997), (384, 859, 815), 814, 636),
    "instruments": ("Instrument cluster", (384, 1037, 933), (384, 718, 857), 465, 251),
    "audio": ("Radio and climate", (0, 1220, 919), (0, 729, 745), 504, 578),
    "console": ("Center console", (-5, 1242, 1179), (0, 990, 548), 584, 708),
    "driverDoor": ("Left front door", (-390, 1080, 950), (718, 1160, 668), 1370, 873),
    "bench": ("Rear bench", (0, 1280, 1203), (0, 2240, 827), 1740, 1044),
    "overhead": ("Headliner", (0, 2135, 1002), (0, 1305, 1299), 1280, 780),
}


def views():
    def road(point):
        x, y, z = point
        return [x, round(y - NOSE - LENGTH / 2, 6), z]

    return {
        key: dict(label=label, eye=road(eye), target=road(target), width=w, height=h)
        for key, (label, eye, target, w, h) in POSITIONS.items()
    }


# The vectors are for display separation, in X-left, Y-up, Z-forward.
LAYERS = {
    "dash": (
        "Dashboard",
        (0, 345, 1450),
        "Transverse pad, glove box lid, switches and vents follow cabin photographs. No carrier or ductwork.",
    ),
    "cluster": (
        "Instruments",
        (0, 658, 1582),
        "Static face artwork follows the US examples in GM 5-8 and 5-9 and the LS close-up. No live readings or calibration.",
    ),
    "column": (
        "Column and stalks",
        (0, 438, 1901),
        "Visible shroud, stalks and lock only. Steering gear, collapsible shaft and keyed internals are absent.",
    ),
    "steering": (
        "Steering wheel",
        (0, 799, 1981),
        "14½ in outside and 4 in grip circumference are secondary references. Rim section, tilt and spoke details are estimates. No airbag.",
    ),
    "stack": (
        "Center stack",
        (0, 290, 2012),
        "Vent, surround and auxiliary controls only. Switch travels and rear housings unknown.",
    ),
    "radio": (
        "Radio",
        (0, 510, 2363),
        "Radio face only with the screen off. The housing, connectors, optional navigation and moving screen are omitted.",
    ),
    "climate": (
        "Climate controls",
        (0, 80, 2381),
        "One of two climate panels from the US owner's manual. Layout and functions are illustrative.",
    ),
    "console": (
        "Console and shifter",
        (0, 1142, 608),
        "Parked selector, brake handle, staggered cup holders, phone trays and lid. Opening paths and latch positions unknown.",
    ),
    "pedals": (
        "Driver footwell",
        (0, -312, 1317),
        "Estimated left-hand-drive pedal faces. No pivot, linkage, pedal travel or ergonomic test.",
    ),
    "frontCards": (
        "Front door trim",
        (1167, 67, 101),
        "Visible trim panels, pockets, window switches, handles and speaker patterns. No underlying frame.",
    ),
    "rearCards": (
        "Rear door trim",
        (1167, 67, -472),
        "Soft trim, latch surrounds, switches and pockets only. No rear latch, wiring or regulator.",
    ),
    "frontSeats": (
        "Front seats",
        (348, 1225, 40),
        "Bucket seats in one visual position. Tracks, foam compliance, airbag and occupant locations unknown.",
    ),
    "backSeat": (
        "Rear bench",
        (0, 821, -1274),
        "Closed split back and center armrest. Installed angles, folding paths and hinge coordinates unknown.",
    ),
    "headrests": (
        "Head restraints",
        (354, 1306, -19),
        "Four visible head restraints and exposed posts. Adjuster and restraint geometry unknown.",
    ),
    "belts": (
        "Webbing and buckles",
        (531, 907, -759),
        "Trim depiction only. No anchors, locking mechanism, belt routing or restraint performance inferred.",
    ),
    "carpet": (
        "Carpet and mats",
        (0, -996, 130),
        "Visual liner only. The floor structure and tunnel clearances are missing.",
    ),
    "parcel": (
        "Rear shelf",
        (0, 520, -1630),
        "Estimated shelf surface and speaker finishes. No trunk volume, seat pass-through or eAssist equipment inferred.",
    ),
    "pillars": (
        "Pillar trim",
        (737, 789, -264),
        "Interior reveals follow the estimated window boundaries. No cross-sections, airbag deployment paths or structure.",
    ),
    "headliner": (
        "Headliner",
        (0, 1552, -184),
        "Interior fabric surface matched to the roof choice. Drop and radii are appearance estimates.",
    ),
    "overhead": (
        "Visors and lighting",
        (0, 1938, 435),
        "Stowed visors, overhead console and lamps. Wiring, mirror features and options are unverified.",
    ),
    "insideMirror": (
        "Inside mirror",
        (0, 1210, 1364),
        "Approximate glass and stalk. No verified viewing angles, optical properties or electronics.",
    ),
}
