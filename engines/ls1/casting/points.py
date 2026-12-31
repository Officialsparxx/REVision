"""Inspection datums in the assembled engine frame. No mesh or view offsets."""

from cad import require

from . import datums as d
from . import mount, pan
from .kernel import Y, Z


def landmarks():
    result = []

    def add(key, title, group, source, point, axis, status="estimated"):
        result.append(
            {
                "id": key,
                "title": title,
                "group": group,
                "record": source,
                "positionMM": point,
                "axis": axis,
                "status": status,
            }
        )

    def axial(key, title, y):
        add(key, title, "Reference planes", "block", (0, y, 0), Y)

    add("origin", "Crank at cylinder 1", "Reference planes", "core", (0, 0, 0), Y, "datum")
    add("cam", "Cam at cylinder 1", "Reference planes", "block", (0, 0, d.CAM), Y, "reference")
    axial("front", "Crank at front face", d.FRONT)
    axial("rear", "Crank at rear face", d.REAR)
    axial("gear", "Crank line at T56 face", d.REAR + d.BELL_DEPTH)
    add("rail", "Rail at crank datum", "Reference planes", "block", (0, 0, d.RAIL), Z, "reference")
    for c in d.CYLINDERS:
        n = c["number"]
        add(
            f"deck{n}",
            f"Cylinder {n} at deck",
            "Bores",
            "core",
            c["deckCenter"],
            c["normal"],
            "derived" if n % 2 else "estimated",
        )
    for i, y in enumerate(d.MAINS, 1):
        add(f"main{i}", f"Main {i} at split", "Bores", "block", (0, y, 0), Y)

    for s, hand in zip(d.SIDES, ("LH", "RH"), strict=True):
        normal = d.pad_normal(s)
        add(hand + "central", hand + " pad center", "Mounts", "mount", d.pad_point(s), normal)
        for dy, dz in d.MOUNT_HOLES:
            row = "front" if dy < 0 else "rear"
            level = "upper" if dz > 0 else "lower"
            add(
                hand + row + level, f"{hand} {row} {level}", "Mounts", "mount", d.pad_point(s, dy, dz), normal
            )
        add(
            hand + "eye",
            hand + " sleeve midpoint",
            "Mounts",
            "mount",
            d.pad_point(s, 0, mount.AXIS[1], mount.AXIS[0]),
            Y,
        )

    for name, prefix, pattern, depth in (
        ("Dowel", "dowel", d.DOWELS, 0),
        ("Block hole", "bolt", d.REAR_BOLTS, 0),
        ("Pan ear", "ear", d.PAN_EARS, 0),
        ("T56 bolt", "case", d.GEAR_BOLTS, d.BELL_DEPTH),
        ("T56 pilot", "pilot", d.GEAR_PINS, d.BELL_DEPTH),
    ):
        for i, (x, z) in enumerate(pattern, 1):
            add(f"{prefix}{i}", f"{name} {i}", "Housing", "housing", (x, d.REAR + depth, z), Y)

    for i, p in enumerate(d.RAIL_HOLES + d.COVER_FRONT + d.COVER_REAR, 1):
        prefix = "Rail" if i <= len(d.RAIL_HOLES) else "Cover"
        hand = "LH" if p[0] > 0 else "RH"
        add(f"rail{i}", f"{prefix} {i} · {hand}", "Sump", "sump", (*p, d.RAIL), Z)
    for i, p in enumerate(d.TRANSFER, 1):
        add(f"transfer{i}", f"Transfer {i}", "Sump", "sump", (*p, d.RAIL), Z)
    add("union", "Filter at pad", "Sump", "sump", (*pan.FILTER, pan.FILTER_FACE), Z)

    require(len({p["id"] for p in result}) == len(result), "Duplicate datum key")
    return result
