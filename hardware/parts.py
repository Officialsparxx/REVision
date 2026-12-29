"""Expand the design records without a CAD dependency. Lengths are mm."""

from math import sqrt
from pathlib import Path

CATALOG = Path(__file__).with_name("catalog.json")
INCH = 25.4


def metricrow(row, kind):
    d, pitch = row["diameter"], row["pitch"]
    result = dict(
        kind=kind,
        diameter=d,
        pitch=pitch,
        unit="mm",
        thread="M%d × %g" % (d, pitch),
        status="Standard envelope",
    )
    if kind == "washer":
        result.pop("thread")
        result.pop("pitch")
        return result
    result["basicInternalMinor"] = round(d - 5 * sqrt(3) * pitch / 8, 6)
    return result


def parts(data):
    if data["schema"] != 1 or data["units"] != "mm":
        raise ValueError("Expected schema 1 in millimetres")
    for row in data["metric"]:
        d, h = row["diameter"], row["hex"]
        s, n, w = row["screw"], row["nut"], row["washer"]
        for length in s["lengths"]:
            yield dict(
                **metricrow(row, "screw"),
                id=f"hex-M{d}x{length}",
                title=f"M{d} × {length} hex screw",
                family="ISO 4017 reference",
                length=length,
                head=s["head"],
                flats=h["max"],
                root=s["rootMin"],
                limits={"flats": [h["min"], h["max"]], "head": s["limits"]},
                sources=["hex", "cross", "thread"],
                estimates=dict(
                    landHeight=0.3, bearingDiameter=h["max"] - 0.5, bevelDeg=30, endRelief=row["pitch"] * 0.55
                ),
                limitations="Nominal under-head length. Maximum flats and nominal head height. Plain major diameter. No thread runout, plating, grade or torque claim.",
            )
        yield dict(
            **metricrow(row, "nut"),
            id=f"nut-M{d}",
            title=f"M{d} hex nut",
            family="ISO 4032 reference",
            height=n["height"],
            flats=h["max"],
            bore=d,
            limits={"flats": [h["min"], h["max"]], "height": n["limits"]},
            estimates=dict(chamferDeg=30, endDiameter=h["max"] - 0.6),
            sources=["nut", "cross", "thread"],
            limitations="Maximum height and across-flats width. Plain nominal major-diameter bore for assembly. Not a tap-drill diameter.",
        )
        yield dict(
            **metricrow(row, "washer"),
            id=f"washer-M{d}",
            title=f"M{d} plain washer",
            family="ISO 7089 reference",
            bore=w["id"],
            outside=w["od"],
            height=w["thickness"],
            sources=["flat", "cross"],
            estimates={},
            limits={"bore": [w["id"], w["idMax"]], "outside": [w["odMin"], w["od"]], "height": w["limits"]},
            limitations="Minimum bore, maximum OD and nominal thickness. Edge burrs and coatings omitted.",
        )
    for original in data["special"]:
        special = dict(original)
        special.update(
            unit="mm",
            status="Partial replacement reference",
            family=special["authority"] + " " + special["part"],
            thread="M%d × %g" % (special["diameter"], special["pitch"]),
            limits={},
        )
        if special["kind"] == "wheelNut":
            special.update(
                title="Wheel nut · open cone",
                flats=special["hex"],
                height=special["lengthIn"] * INCH,
                outside=special["outerIn"] * INCH,
                bore=special["diameter"],
                basicInternalMinor=round(special["diameter"] - 5 * sqrt(3) * special["pitch"] / 8, 6),
            )
        elif special["kind"] == "wheelStud":
            special.update(
                title="Wheel stud · smooth knurl envelope",
                length=special["underHead"],
                head=special["estimates"]["headThickness"],
                shoulder=special["underHead"] - special["listedThreadLengthIn"] * INCH,
            )
        else:
            raise ValueError("Unknown hardware class")
        yield special
