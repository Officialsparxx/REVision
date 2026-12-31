"""Conservative floor sampling in the core area of the F-body pan.

These vertical chords catch local breakthroughs. An oblique wall has a
different thickness from its vertical chord. No fluid or seal test is implied.
"""

from math import cos, floor, pi, sin

from cad import EPS_MM, require
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Dir, gp_Lin, gp_Pnt
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT

from . import datums as d
from .exchange import NAME, WARNING, check_recipes, digest, read_json, read_native, reopen_step, write_json
from .kernel import Z


def grid(lo, hi, pitch):
    return [lo + i * pitch for i in range(floor((hi - lo) / pitch) + 1)]


def sample(body, label):
    query = IntCurvesFace_ShapeIntersector()
    query.Load(body, EPS_MM)
    start = d.FLOOR - 10
    length = d.RAIL - start + 15
    axis = gp_Dir(*Z)
    results = []

    turn = d.PAN_FRONT + 4.30 * d.INCH
    # Deliberately offset the stations from aligned bolt axes and arc seams.
    for name, x0, x1, y0, y1, pitch in (
        ("floor", -93.17, 93.23, d.PAN_FRONT + 17.41, d.REAR - 26.2, 3.0),
        ("shallow transition", -35.73, 51.28, turn - 56.13, turn + 24.28, 1.0),
    ):
        worst = (float("inf"), None)
        thin = miss = odd = total = 0
        failed = []
        for y in grid(y0, y1, pitch):
            for x in grid(x0, x1, pitch):
                total += 1
                ray = gp_Lin(gp_Pnt(x, y, start), axis)
                query.Perform(ray, 0, length)
                require(query.IsDone(), "Floor intersection failed")
                cuts = sorted(query.WParameter(i) for i in range(1, query.NbPnt() + 1))
                if len(cuts) < 2:
                    miss += 1
                    if len(failed) < 5:
                        failed.append([x, y])
                    continue
                if len(cuts) % 2:
                    odd += 1
                chord = cuts[1] - cuts[0]
                if chord < worst[0]:
                    worst = (chord, [x, y, cuts[0] + start])
                if chord < 1:
                    thin += 1
        results.append(
            {
                "name": name,
                "originMM": [x0, y0],
                "limitMM": [x1, y1],
                "pitchMM": pitch,
                "count": total,
                "open": miss,
                "odd": odd,
                "belowOneMM": thin,
                "examples": failed,
                "minFirstChordMM": worst[0],
                "minAtMM": worst[1],
            }
        )
        print(
            label, name, total, "open", miss, "first chord <1 mm", thin, "odd", odd, "min", worst, flush=True
        )
    return results


def check_cover_bores(body, label):
    """Probe the pan alone. Covers and fasteners are outside the assembly.

    Each axial line just inside the bore must be open across the full wall.
    An adjacent ring must pass through solid continuously between the two
    indicated stations. A single correct circular mouth is insufficient.
    """
    query = IntCurvesFace_ShapeIntersector()
    query.Load(body, EPS_MM)
    classifier = BRepClass3d_SolidClassifier(body)
    axis = gp_Dir(*Z)
    rows = []
    for tag, centers, radius, bottom in (
        ("front", d.COVER_FRONT, 4.5, d.RAIL - 7),
        ("rear", d.COVER_REAR, 3.4, d.HEEL + 5),
    ):
        for x, y in centers:
            for i in range(24):
                theta = 2 * pi * (i + 0.37) / 24
                for r, material in ((radius - 0.4, False), (radius + 2, True)):
                    a, b = x + r * cos(theta), y + r * sin(theta)
                    start, end = (bottom, d.RAIL - 0.5) if material else (d.FLOOR - 2, d.RAIL + 2)
                    line = gp_Lin(gp_Pnt(a, b, start), axis)
                    query.Perform(line, 0, end - start)
                    require(
                        query.IsDone() and not query.NbPnt(), f"Discontinuity at {tag} cover {x}, {i}, {r}"
                    )
                    classifier.Perform(gp_Pnt(a, b, (start + end) / 2), EPS_MM)
                    require(
                        classifier.State() == (TopAbs_IN if material else TopAbs_OUT),
                        f"Unexpected material at {tag} cover {x}, {i}, {r}",
                    )
            rows.append(
                {
                    "cover": tag,
                    "centerXYmm": [x, y],
                    "clearRadiusMM": radius - 0.4,
                    "landRadiusMM": radius + 2,
                    "landZmm": [bottom, d.RAIL - 0.5],
                    "samplesEach": 24,
                }
            )
    print(label, "cover bores and collars", len(rows), flush=True)
    return rows


def check_transfer_walls(block, pan):
    """Look for breakthroughs next to a transfer port, independent of the seat tests."""
    results = []
    for part, body, z0, z1 in (
        ("pan", pan, d.RAIL - 13, d.RAIL - 3),
        ("block", block, d.RAIL + 1, d.RAIL + 30),
    ):
        query = IntCurvesFace_ShapeIntersector()
        query.Load(body, EPS_MM)
        classifier = BRepClass3d_SolidClassifier(body)
        for x, y in d.TRANSFER:
            for i in range(32):
                theta = 2 * pi * (i + 0.23) / 32
                a, b = x + 10.5 * cos(theta), y + 10.5 * sin(theta)
                start = gp_Pnt(a, b, z0)
                query.Perform(gp_Lin(start, gp_Dir(*Z)), 0, z1 - z0)
                classifier.Perform(start, EPS_MM)
                require(
                    query.IsDone() and not query.NbPnt() and classifier.State() == TopAbs_IN,
                    f"Broken {part} transfer wall at {x}, {y}, {i}",
                )
            results.append(
                {"part": part, "centerXYmm": [x, y], "radiusMM": 10.5, "intervalZmm": [z0, z1], "samples": 32}
            )
    return results


def export(base):
    check_recipes(base)
    source = base / (NAME + ".step")
    info = read_json(base / "step-checks.json")
    require(info["sha256"] == digest(source), "STEP changed")
    pan = base / "sump" / "pan.brep"
    require(read_json(pan.parent / "verified.json")["masters"]["pan"]["brep"] == digest(pan), "Pan changed")
    output = {"sha256": info["sha256"], "warning": WARNING}
    block = base / "block" / "block.brep"
    require(
        read_json(block.parent / "verified.json")["masters"]["block"]["brep"] == digest(block),
        "Block changed",
    )
    original = read_native(pan)
    output["wallsNative"] = check_transfer_walls(read_native(block), original)
    output["native"] = sample(original, "native")
    output["coversNative"] = check_cover_bores(original, "native")
    placed, _ = reopen_step(source)
    output["wallsReopened"] = check_transfer_walls(placed["block"], placed["pan"])
    output["reopened"] = sample(placed["pan"], "STEP")
    output["coversReopened"] = check_cover_bores(placed["pan"], "STEP")
    for feature in ("covers", "walls"):
        require(output[feature + "Native"] == output[feature + "Reopened"], f"Missing {feature} checks")
    for groups in (output["native"], output["reopened"]):
        for area in groups:
            require(
                area["open"] == 0 and area["odd"] == 0 and area["belowOneMM"] == 0,
                f"Incomplete pan floor at {area['name']}",
            )
    write_json(base / "floor.json", output)
