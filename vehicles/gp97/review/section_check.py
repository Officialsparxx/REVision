"""Independent all-segment readback from the finished inspection HTML."""

import argparse
import base64
import gzip
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

from tools.grand_prix import verify_table

from .source_check import decode, require


def payload(section):
    def raw(name, kind, n):
        return np.frombuffer(base64.b64decode(section[name], validate=True), kind).reshape(-1, n)

    points = raw("points", "<f8", 2)
    where = raw("edges", "<u4", 4)
    require(
        np.array_equal(points.min(0), section["min"]) and np.array_equal(points.max(0), section["max"]),
        "chart extrema",
    )
    return points[where[:, :2]], where[:, 2:]


def centerlines(chart, table, survey):
    """Recover the two centerline cuts and the twelve markers embedded in the worksheet."""
    segments, marks = defaultdict(list), defaultdict(list)
    study = chart["surrounds"]
    require([r["row"] for r in study["compilations"]] == [490, 501, 544, 510, 512, 582, 612], "CVS rows")
    require({r["compiled"] for r in study["compilations"]} == {1997}, "independent year count")
    for key, sign, y in (("A", 1, survey["nose"]), ("B", -1, survey["tail"])):
        data = study[key]
        expected = survey["reference"][key]
        require(
            data["reference"] == expected
            and abs(data["referenceY"] - y - expected * sign) < 1e-8
            and data["model"] == survey["model"][key]
            and abs(data["bumper"]["xyz"][1] - y) < 1e-8,
            "bumper datum",
        )
        path, sources = payload(data["trace"])
        for ends, (row, face) in zip(path, sources, strict=True):
            segments[row].append((face, ends))
        require(len(data["marks"]) == 6, "surround landmark count")
        for mark in [data["bumper"], *data["marks"]]:
            row = table["entries"][mark["row"]]
            require(
                row["group"].split("|")[-1] == mark["part"]
                and row["mat"] == mark["material"]
                and mark["xyz"][0] == 0,
                "surround landmark source",
            )
            marks[mark["row"]].append(mark)
        for mark in data["marks"]:
            span = (mark["xyz"][1] - y) * sign
            require(
                abs(mark["fromBumper"] - span) < 1e-8
                and abs(mark["minusReference"] - span + expected) < 1e-8
                and any(
                    face == mark["face"] and np.any((line == mark["xyz"][1:]).all(1))
                    for face, line in segments[mark["row"]]
                ),
                "surround landmark distance",
            )
        if key == "A":
            require(data["model"] is None, "unresolved windshield intersection")
        else:
            require(abs(data["model"] - data["marks"][0]["fromBumper"]) < 1e-8, "rear dark band")
    return segments, marks


def check(folder, page):
    script = re.search(rb'<script id="data" type="application/json">([^<]+)</script>', page.read_bytes())
    content = json.loads(script.group(1))
    chart = content["chart"]
    table = json.loads((folder / "gp97.json").read_bytes())
    verify_table(table)
    for name, data in content["table"].items():
        require(table[name] == data, "embedded " + name)
    for item in [chart, content["report"]["extents"]]:
        require(
            item["revision"] == table["revision"] and item["tableSha256"] == table["tableSha256"], "revision"
        )
    batches = defaultdict(dict)
    count = 0
    for section in chart["stations"]:
        station = section["station"]
        for name, data in section["traces"].items():
            lines, source = payload(data)
            for row in np.unique(source[:, 0]):
                hit = source[:, 0] == row
                faces = source[hit, 1]
                require(
                    table["entries"][row]["group"].split("|")[-1] == name
                    and station not in batches[row]
                    and len(np.unique(faces)) == len(faces),
                    "source mapping",
                )
                batches[row][station] = (faces, lines[hit], [station, 0], [0, 1])
                count += len(faces)
    require(count == chart["sourceSegments"], "segment count")
    glass_count = 0
    for name, data in chart["glazing"].items():
        pane = content["report"]["measurements"]["survey"]["glazing"][name]
        center = np.asarray(pane["centerYZ"])
        axis = np.asarray(data["axisYZ"])
        require(abs(np.dot(axis, center[-1] - center[0])) < 1e-8, "glass transverse axis")
        require(abs(np.linalg.norm(axis) - 1) < 1e-10, "glass transverse scale")
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(center, axis=0), axis=1))]
        require([s["fraction"] for s in data["profiles"]] == [0.15, 0.25, 0.50, 0.75, 0.85], "pane stations")
        for record in data["profiles"]:
            fraction, origin = record["fraction"], np.asarray(record["origin"])
            distance = fraction * arc[-1]
            k = np.searchsorted(arc, distance)
            along = (distance - arc[k - 1]) / (arc[k] - arc[k - 1])
            expected = (1 - along) * center[k - 1] + along * center[k]
            require(np.linalg.norm(origin - expected) < 1e-8, "pane section location")
            path, source = payload(record["trace"])
            points = np.unique(path.reshape(-1, 2), axis=0)
            require(len(points) == len(path) + 1 and abs(points[:, 0]).min() < 1e-8, "glass continuity")
            width = np.linalg.norm(np.diff(points, axis=0), axis=1).sum()
            require(abs(record["width"] - width) < 1e-8, "glass transverse arc")
            require(abs(record["chord"] - np.linalg.norm(points[-1] - points[0])) < 1e-8, "glass chord")
            require(abs(record["rise"] - np.ptp(points[:, 1])) < 1e-8, "glass depth")
            for row in np.unique(source[:, 0]):
                hit = source[:, 0] == row
                faces = source[hit, 1]
                require(
                    table["entries"][row]["group"].split("|")[-1] == name
                    and table["entries"][row]["mat"] in {"solar", "gloss"}
                    and len(np.unique(faces)) == len(faces),
                    "glass origin",
                )
                batches[row][(name, fraction)] = (faces, path[hit], origin, axis)
                glass_count += len(faces)
    worst = 0.0
    plan = defaultdict(list)
    for record in chart["plan"]["rows"]:
        for i, hit in enumerate(record["hits"]):
            entry = hit["entry"]
            row = table["entries"][entry]
            expected = ["hood", "quarterRoof", "quarterRoof", "decklid"][i]
            require(row["group"].split("|")[-1] == expected and row["mat"] == "paint", "plan layer")
            require(
                abs(record["x"] - hit["point"][0]) < 1e-8
                and abs(hit["model"] - hit["point"][1] - 1087) < 1e-8,
                "plan coordinates",
            )
            drawing = (record["pixels"][i] + [0.5, -0.5, 0.5, -0.5][i] - 103) * 4991 / 581.5
            require(abs(hit["model"] - drawing - hit["delta"]) < 1e-8, "plan comparison")
            plan[entry].append(hit)
    require(sum(map(len, plan.values())) == 44, "paint edge count")
    surrounds, markers = centerlines(chart, table, content["report"]["measurements"]["survey"])
    center_count = sum(map(len, surrounds.values()))
    with gzip.open(folder / "gp97.gz") as g, gzip.open(folder / "gp97Normals.gz") as n:
        for k, row in enumerate(table["entries"]):
            p, _, t, _ = decode(g, n, row)
            require(row["mat"] == chart["materials"][k], "material")
            # This shell has a native center seam. Both endpoints must already
            # exist on the very same source triangle, with no interpolation.
            for face, ends in surrounds.pop(k, []):
                tri = p[t[face]]
                edge = tri[tri[:, 0] == 0, 1:]
                require(
                    len(edge) == 2 and (np.array_equal(edge, ends) or np.array_equal(edge[::-1], ends)),
                    "centerline edge",
                )
            for marker in markers.pop(k, []):
                require((p[t[marker["face"]]] == marker["xyz"]).all(1).any(), "landmark vertex")
            for hit in plan.pop(k, []):
                a = p[t[hit["face"]]]
                edge = np.roll(a, -1, axis=0) - a
                to_hit = np.asarray(hit["point"]) - a
                ratio = np.clip((edge * to_hit).sum(1) / (edge * edge).sum(1), 0, 1)
                error = np.linalg.norm(to_hit - ratio[:, None] * edge, axis=1).min()
                require(error < 1e-8, "paint boundary edge")
            for faces, segments, origin, axis in batches.pop(k, {}).values():
                # Check endpoints on the original edges in the hub frame for
                # both fixed-Y and oblique planes, without reusing the cutter.
                tri = p[t[faces]]
                a = tri[:, None]
                direction = tri[:, None, [1, 2, 0]] - a
                point = np.empty((len(segments), 2, 1, 3))
                point[:, :, :, 0] = segments[:, :, [0]]
                point[:, :, 0, 1:] = origin + segments[:, :, [1]] * axis
                ray = point - a
                t01 = np.clip((direction * ray).sum(3) / (direction * direction).sum(3), 0, 1)
                distances = np.linalg.norm(ray - t01[:, :, :, None] * direction, axis=-1)
                worst = max(worst, float(distances.min(2).max()))
                require(np.all(np.any(segments[:, 0] != segments[:, 1], axis=1)), "empty trace")
    require(
        not plan and not batches and not markers and not surrounds and worst < 1e-8,
        "reference edge deviation",
    )
    print(center_count, "longitudinal edges, 12 landmarks and both bumper coordinates checked.")
    print(count, "vehicle and", glass_count, "glass section lines checked. Largest edge error in mm:", worst)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("page", type=Path)
    args = cli.parse_args()
    check(args.folder, args.page)
