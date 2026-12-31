"""Make and audit the offline evidence pages for the reviewed sedan assembly.

This is a record of one revision. The narrative and pinned subjects must be
reviewed again for any new geometry. No selection by newest file or glob.
"""

import argparse
import base64
import gzip
import json
import re
from hashlib import file_digest, sha256
from html import escape
from math import hypot
from pathlib import Path
from urllib.parse import quote
from zipfile import ZIP_STORED, ZipFile

from ..review.source_check import require

HERE = Path(__file__).parent
DOCS = HERE.parents[2] / "docs"
TABLE = "93ac22429ff6fa5dc438ca242baa61edf960fede63f4469253461e5003c756fb"
SECTION_PAGE = "Grand-Prix-Inspection.html"
VIEWER = "REVision-Grand-Prix.html"
NATIVE = "Grand-Prix-1997-GTP-Assembly-Native.zip"
GLB = "1997-Grand-Prix-GTP.glb"
ORIGINALS = {
    VIEWER: "573415885a90badae592222b4fe2bc7999adee8f46fee5281775cd60dd76abdd",
    NATIVE: "49dd9316040f90ccda7ec2d6d797e05e9cbcee4ad809cfd3922e49696da5bd9c",
    GLB: "a6a21b76959ef222782411c7e62b0595289678c27ba27cda4c231e3b305d5fc4",
    "Inspection.png": "7f85bda2189f1b07c52adfae132b6bf26f3c0346771e67f8475db98aef93b520",
    SECTION_PAGE: "281740148561be2abc23d49d62101bafc833bc577ade541373416464e0a6c628",
}
PAIRS = {
    "inside": "Interior and shell",
    "interface": "Body interfaces",
    "support": "Mounts and supports",
    "furnishings": "Furnishings",
    "bay": "Engine compartment",
    "cooling": "Cooling and front end",
    "floor": "Floor, fuel and exhaust",
    "corners": "Suspension and wheels",
    "engine": "Installed powertrain",
}
SKINS = "bay cockpit cooling pipes seats shafts structure suspension tank trim".split()
HUBS = {"Timken": "Hub-03", "GM": "Hub-03-GM"}
SOLIDS = {
    "flange": "Driven flange",
    "carrier": "Bearing carrier",
    "stud": "Wheel stud",
    "bolt": "Flange bolt",
    "nut": "Axle nut",
}
REPORTS = (
    "audit-cuts-22 master-22 khronos-22 verify-22 datums-19b glass12 sight-22 front03 seal-mesh19 "
    "seal-step19 wheel_check-22b fixture_check-22b routing_check-22b glass-22b cabin-22b "
    "panel-panes19b panel-skin19b panel-joints19b panel-panes22 panel-skin22 panel-joints22 returns-22 pins-20 pins-21 pins-22b joint-delta21 "
    "seat-check22b glb-descriptor22 paint-22 host-22b headroom-22"
).split()
MANIFEST = "Review-files.sha256"


def skin_key(section):
    return section + "-skins22"


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def clean(data, name):
    require(
        not re.search(rb"(?i)(?:\b[a-z]:[\\/]|[/\\]users[/\\]|\.local[\\/]|file://)", data),
        f"Local path in {name}",
    )
    return data


def read_inspector(review):
    src = (review / SECTION_PAGE).read_text("utf8")
    found = re.search(r'<script id="index" type="application/json">(.+?)</script>', src, flags=re.S)
    require(found is not None, "No inspector index")
    index = json.loads(found[1])
    require(index["tableSha256"] == TABLE and len(index["cuts"]) == 71, "Inspector mismatch")
    covered = set()
    for i, cut in enumerate(index["cuts"]):
        text = (review / "Sections" / f"{i}.js").read_text("ascii")
        encoded = re.fullmatch(r"window\.readPlane\(" + str(i) + r',"([A-Za-z0-9+/=]+)"\);\n', text)
        require(encoded is not None, f"Section {i + 1} wrapper")
        decoded = gzip.decompress(base64.b64decode(encoded[1], validate=True))
        require(
            sha256(decoded).hexdigest() == cut["digest"] and len(decoded) == cut["count"] * 36,
            f"Section {i + 1} data",
        )
        covered.update(cut["traces"])
        # Every stored segment must belong to exactly one part and one row.
        spans = sorted((offset, count) for group in cut["traces"].values() for _, offset, count in group)
        position = 0
        for start, size in spans:
            require(start == position and size > 0, "Unassigned or reused segment")
            position += size
        require(position == cut["count"], "Incomplete segment table")
    require(covered == {p["key"] for p in index["parts"]}, "Missing section")
    return index


def verify_base(review):
    for name, signature in ORIGINALS.items():
        require(digest(review / name) == signature, f"Unexpected review asset {name}")
    index = read_inspector(review)
    with ZipFile(review / NATIVE) as source:
        table = json.loads(source.read("geometry/gp97.json"))
        require(table["tableSha256"] == TABLE and table["revision"] == index["revision"], "Wrong archive")
        require(index["rows"] == [[r["mat"], r["corners"]] for r in table["entries"]], "Source rows changed")
    return index


def write_only(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(data)


def collect(review, checks, models, output, index):
    records = {}

    def include(path, name):
        raw = clean(path.read_bytes(), name)
        write_only(output / "Evidence" / name, raw)
        if name.endswith(".json"):
            records[name[:-5]] = json.loads(raw)

    include(review / "GTP-1997-assembly" / "proof.json", "proof.json")
    for key in [*REPORTS, *(x + "-22b" for x in PAIRS), *(skin_key(x) for x in SKINS)]:
        include(checks / (key + ".json"), key + ".json")
    for tag, folder in HUBS.items():
        src = models / folder
        include(src / "pairs.json", tag + "/pairs.json")
        for name in SOLIDS:
            include(src / ("GP97-" + name + "-visual-reference.step"), tag + "/" + name + ".step")
    check_records(records, index)
    return records


def check_panels(r, proof):
    reveal = proof["reveal"]
    changed = reveal["correction"]["rows"]
    require(
        len(changed) == 10
        and sum(item["changedPositions"] for item in changed.values()) == 34170
        and sum(len(item["reversedFaces"]) for item in changed.values()) == 60,
        "Different glass repair",
    )
    returns = r["returns-22"]
    require(
        returns["tableSha256"] == TABLE
        and returns["parentSection"] == reveal["parentSection"]
        and returns["body"] == proof["sources"]["body"],
        "Different return measurement",
    )
    for name, samples in (("windshield", 7632), ("backlight", 6888)):
        joint = returns["checks"][name]
        profile = joint["profile"]
        require(
            joint["before"]["samples"] == joint["after"]["samples"] == samples
            and joint["before"]["minMM"] > 1.7
            and joint["after"]["maxMM"] < 3e-13
            and max(
                abs(w)
                for tag in ("beforeLocalMM", "afterLocalMM")
                for strip in profile[tag]
                for _, _, w in strip
            )
            < 0.011,
            "Unexpected roll projection",
        )
        require(
            len(profile["vertices"]) == 2
            and all(len(ids) == 5 for ids in profile["vertices"])
            and profile["originMM"] == profile["afterMM"][0][0]
            and profile["originMM"][0] >= 0,
            "Unexpected profile station",
        )
    for tag in ("panes", "skin", "joints"):
        report = r["panel-" + tag + "22"]
        require(
            (report["tableSha256"], report["parent"], report["body"], report["group"])
            == (TABLE, proof["parent"], proof["sources"]["body"], tag),
            "Stale panel check " + tag,
        )
        prior = r["panel-" + tag + "19b"]
        require(
            prior["parent"] == proof["parent"]
            and prior["group"] == tag
            and prior["body"] == reveal["parentSection"]
            and prior["parts"] == report["parts"]
            and prior["checks"].keys() == report["checks"].keys(),
            "Unmatched prior panel check " + tag,
        )
    prior = r["panel-panes19b"]["checks"]
    panes = r["panel-panes22"]["checks"]
    require(
        len(panes) == 8
        and sum(v["current"] for v in prior.values()) == 17428
        and all(v["current"] == 0 for v in panes.values()),
        "Check pane crossings",
    )
    joints = r["panel-joints22"]["checks"]
    require(
        len(joints) == 74 and sum(v["current"] > 0 for v in joints.values()) == 18,
        "Review seams",
    )
    for key, result in joints.items():
        prior = r["panel-joints19b"]["checks"][key]
        if key in ("glass.front.L/doorFront.L", "glass.front.R/doorFront.R"):
            require(
                prior["current"] - result["current"]
                == prior["currentMaterials"]["seal/seal"] - result["currentMaterials"]["seal/seal"]
                == 10,
                "Front door return",
            )
        else:
            require(prior == result, "Different seam " + key)
    skin = r["panel-skin22"]["checks"]
    require(skin == r["panel-skin19b"]["checks"] and len(skin) == 6, "Sheet metal changed")
    for key, count in (("quarterRoof", 118), ("hood", 32)):
        hit = skin[f"{key}/{key}"]
        require(
            hit["previousMaterials"]["paint/paint"] == hit["currentMaterials"]["paint/paint"] == count
            and "paint/paint" not in hit["addedMaterials"],
            "Changed exterior folds",
        )
    paint = r["paint-22"]
    require(
        (paint["tableSha256"], paint["parent"], paint["body"])
        == (TABLE, proof["parent"], proof["sources"]["body"]),
        "Different paint locations",
    )
    for key, y0, y1, z1 in (("quarterRoof", 2420, 3505, 721), ("hood", -885, -873, 320)):
        sample = paint["checks"][key]
        require(
            sample["pairs"]
            == len(sample["nativePairs"])
            == skin[f"{key}/{key}"]["currentMaterials"]["paint/paint"]
            and y0 < sample["minMM"][1] < sample["maxMM"][1] < y1
            and sample["maxMM"][2] < z1,
            "Recheck paint locations " + key,
        )


def check_hubs(r, proof):
    hub = proof["hubs"]
    require(hub == {k: v for k, v in r["front03"].items() if k != "parent"}, "Front study changed")
    for side in hub["sides"].values():
        require(side["contactLines"] == 396 and side["maxAbsGap"] < 1e-8, "Rotor seating")
    wheels = r["wheel_check-22b"]
    require(
        wheels["manifestSha256"]
        == r["fixture_check-22b"]["manifestSha256"]
        == "98fb7c34f58f816418a361433bd82773d2272aa00b798a8bd45695139b7d4fe7",
        "Corner installation",
    )
    for name, corner in wheels["corners"].items():
        initial = name.startswith("front")
        face = corner["alignment"]
        require(
            face["ringVertices"] == 60
            and abs(face["axialMM"] - 72.6) < 1e-8
            and face["eccentricityMM"] < 1e-7
            and face["normalDifferenceDeg"] < 1e-7
            and abs(corner["camberDeg"] + (0.94 if initial else 1)) < 1e-8
            and abs(corner["perSideToeDeg"] - 0.05) < 1e-8,
            "Cap to spindle alignment " + name,
        )
        require(
            len(corner["contacts"]) == (36 if initial else 15)
            and not any(corner["contacts"].values())
            and len(corner["studHoles"]) == 5
            and len(corner.get("mounts", [])) == (3 if initial else 0),
            "Wheel attachment " + name,
        )


def anchor_rows(records):
    anchors = []
    for axle in ("front", "rear"):
        for side, hand in (("L", "left"), ("R", "right")):
            assigned = records["wheel_check-22b"]["corners"][axle + side]
            center = assigned["alignment"]["capCenterMM"]
            name = local(SECTION_PAGE + "#part=wheels." + axle + ".wheel." + side, axle.title() + " " + hand)
            cells = "".join(f"<td>{v:.3f}</td>" for v in center)
            anchors.append(f"""<tr><th scope="row">{name}</th>{cells}
                <td>{assigned["camberDeg"]:.2f}°</td><td>{assigned["perSideToeDeg"]:+.2f}°</td></tr>""")
    return "\n".join(anchors)


def check_joints(r, index, proof):
    old, new = r["pins-20"], r["pins-22b"]
    delta = r["joint-delta21"]
    require(
        old["baseline"]
        and not new["baseline"]
        and old["suspension"] == delta["previous"]
        and new["suspension"] == proof["sources"]["suspension"]
        and r["pins-21"]["suspension"] == delta["suspension"]
        and new["corners"] == r["pins-21"]["corners"]
        and new["manifestSha256"] == r["wheel_check-22b"]["manifestSha256"],
        "Different steering joints",
    )
    require(
        delta["sameFaceIndices"]
        and delta["sameVisibilityBytes"]
        and delta["moved"] == 2124
        and len(delta["movedByRow"]) == 16
        and delta["rows"] == 224
        and delta["vertices"] == 342918
        and delta["polygons"] == 319124,
        "Joint geometry changed",
    )
    hosts = r["host-22b"]
    require(
        hosts["previous"] == delta["suspension"]
        and hosts["manifestSha256"] == new["manifestSha256"]
        and hosts["suspension"] == new["suspension"]
        and hosts["unaffectedRows"] == 192 and hosts["unaffectedParts"] == 22
        and hosts["retainedPatches"] == 61,
        "Unexpected host revision",
    )
    for name in ("control.L","control.R","rack"):
        info=hosts["checks"][name]
        gear=name=="rack"
        target={"Joint stem":156, "Joint seal":416, "Socket":266} if gear else {"Joint stem":74,"Joint seal":0, "Socket":152}
        require(
            info["previous"] == target and info["current"] == dict.fromkeys(target,0)
            and info["intraPart"]["pairs"]==(561 if gear else 1653)
            and not info["intraPart"]["contacts"]
            and len(info["envelopes"])==(2 if gear else 1)
            and all(item["openEdges"] == 0 and item["euler"]==(2 if gear else -4) for item in info["envelopes"]),
            "Internal joint shape " + name,
        )
        if not gear:
            require(len(info["mounts"]) == 3 and all(t["axisResidualMM"]<1e-7 for t in info["mounts"]), "Arm mounting pattern")
    seats = r["seat-check22b"]
    require(
        seats["suspension"] == new["suspension"]
        and seats["radialComparisons"] == 7200
        and abs(seats["minimumMM"]) < 1e-7
        and 0.033 < seats["maximumMM"] < 0.0331
        and seats["maxPredictionErrorMM"] < 1e-7,
        "Joint tessellation",
    )
    descriptor = r["glb-descriptor22"]
    tags = descriptor["metadata"]
    require(
        descriptor["tableSha256"] == TABLE
        and descriptor["glbSha256"] == ORIGINALS[GLB]
        and tags["units"] == "metre"
        and tags["revision"] == index["revision"]
        and tags["assessment"]["accuracy"] == "Estimated"
        and tags["assessment"]["confidence"] == "Low",
        "Assembly export metadata",
    )
    readings = iter(index["examples"][13:])
    for side in ("L", "R"):
        before, after = [v["corners"][side] for v in (old, new)]
        for label in ("upperCenterMM", "socketBaseMM", "aftSleeveCenterMM", "casterDeg", "trimZMM"):
            require(before[label] == after[label], "Changed hard point " + label)
        for name, offset in [("ball", 0.558), ("tie", 0.492)]:
            prior, current = before[name], after[name]
            require(
                prior["nominalPivotMM"] == current["nominalPivotMM"]
                and abs(prior["mismatchDeg"] - 0.94) < 1e-7
                and abs(prior["maxOverlappingOffsetMM"] - offset) < 0.0005
                and current["maxOverlappingOffsetMM"] < 1e-7
                and current["mismatchDeg"] < 1e-7
                and current["cone"]["maxNominalRadiusErrorMM"] < 1e-7,
                "Check " + name + " axis",
            )
            example = next(readings)
            wide, narrow = current["cone"]["diametersMM"]
            slope = hypot(current["cone"]["lengthMM"], (wide - narrow) / 2)
            require(abs(example["lengthMM"] - slope) < 1e-7, "Taper slope length")


def check_headroom(r):
    scan = r["headroom-22"]
    probes = scan["probes"]
    require(
        scan["tableSha256"] == TABLE
        and scan["manifestSha256"] == r["wheel_check-22b"]["manifestSha256"]
        and (scan["angleAftDeg"],scan["addIn"],scan["comparisonIn"]) == (8,4,38.3)
        and scan["largestRayDifferenceMM"] < 1e-7
        and len(probes) == 20
        and scan["triangles"] == {"lining":25296,"paint":146726},
        "Headroom inputs changed",
    )
    by_case = {(p["side"],p["lateral"],p["shiftMM"]): p for p in probes}
    for side,lateral,length,delta in (
        ("L","cushion",862.24,-8.98), ("R","cushion",860.90,-10.32),
        ("L","outboard",856.28,-14.94), ("R","outboard",853.20,-18.02),
    ):
        for shift in (-240,-120,0,120,240):
            p = by_case[side,lateral,shift]
            d = p["lining"]["distanceMM"]
            require(
                p["paint"]["distanceMM"] > d
                and abs((d/25.4 + scan["addIn"]) - p["analogueIn"]) < 1e-8
                and abs(p["deltaMM"] - (p["analogueIn"]-scan["comparisonIn"])*25.4) < 1e-8,
                "Inconsistent roof line",
            )
            if shift == 0:
                require(round(d,2)==length and round(p["deltaMM"],2)==delta,"Different roof origin")
    results = [p["analogueIn"] for p in probes]
    require(round(min(results),2)==36.59 and round(max(results),2)==38.04,"Different sensitivity")


def check_records(r, index):
    proof = r["proof"]
    check_panels(r, proof)
    check_hubs(r, proof)
    check_joints(r, index, proof)
    check_headroom(r)
    audit = r["verify-22"]
    native = audit["decoded"]
    glb = audit["glb"]
    require(
        native["rows"] == len(index["rows"]) == 1669
        and native["vertices"] == 6468630
        and native["polygons"] == 7312831
        and native["triangles"] == 11255477
        and native["zeroAreaHalves"] == 73
        and native["maxAxisErrorMM"] < 0.00012
        and glb["parts"] == 275 and glb["batches"] == 1547
        and glb["vertices"] == 6273623 and glb["triangles"] == 10899739
        and glb["collapsed"] == 0,
        "Resolution or conversion changed",
    )
    cuts = r["audit-cuts-22"]
    master = r["master-22"]
    for obj in [proof, audit, cuts, master]:
        require(obj["tableSha256"] == TABLE, "Evidence for a different assembly")
    require(proof["revision"] == audit["revision"] == index["revision"], "Mismatched proof")
    require(proof["parent"] == r["front03"]["parent"] == r["glass12"]["parent"], "Different parent")
    require(proof["alignment"]["survey"] == r["glass12"]["candidate"]["survey"], "Roof survey")
    require(
        audit["extents"]["parts"] + audit["alternatives"] == index["parts"]
        and index["visible"] == len(audit["extents"]["parts"]) == 275,
        "Different part index",
    )
    require(
        audit["glb"]["sha256"] == r["khronos-22"]["sha256"] == ORIGINALS[GLB], "Different interchange copy"
    )
    require(not r["khronos-22"]["report"]["issues"]["messages"], "glTF issues")
    require(
        cuts["segments"] == sum(c["count"] for c in index["cuts"]) == 1230685
        and len(index["examples"]) == 17
        and cuts["parts"] == 311,
        "Different ruler records",
    )
    require(
        r["sight-22"]["tableSha256"] == TABLE and r["sight-22"]["body"] == proof["sources"]["body"],
        "Changed wheel anchors",
    )
    require(r["Timken/pairs"] == r["front03"]["cad"], "Check installed hub identity")
    for tag in HUBS:
        volumes = r[tag + "/pairs"]["volume_mm3"]
        require(len(volumes) == 51 and max(volumes.values()) == 0, tag + " common volume")
    require(r["GM/pairs"]["placement"] != r["Timken/pairs"]["placement"], "Repeated service control")
    for k in PAIRS:
        record = r[k + "-22b"]
        require(all(proof["sources"][a] == b for a, b in record["revisions"].items()), "Outdated " + k)
        observed = {pair: d["pairs"] for pair, d in record["contacts"].items()}
        expected = {"power.shaftSealL67/axle.R": 192} if k == "engine" else {}
        require(observed == expected, "Review intersections in " + k)
    for name in SKINS:
        check = r[skin_key(name)]
        require(
            check["section"] == name
            and check["sourceSha256"] == proof["sources"][name]
            and check["manifestSha256"] == r["wheel_check-22b"]["manifestSha256"],
            "Outdated surface check " + name,
        )
        require(
            bool(check["groups"])
            and not check["issues"]
            and all(val["crossings"] == 0 for val in check["groups"].values()),
            "Surface crossing detected in " + name,
        )
    routes = r["routing_check-22b"]
    require(
        routes["manifestSha256"] == r["wheel_check-22b"]["manifestSha256"]
        and routes["skins"] == 73 and routes["pairs"] == 193 and not routes["crossings"],
        "Route study changed",
    )
    for key in ("glass-22b", "cabin-22b"):
        require(all(v["pairs"] == 0 for v in r[key].values()), key + " changed")
    # The seal and shaft come from the same two frozen sections as the
    # independent STEP comparison. The installed test also prunes patches
    # by bounds, so its number of candidate triangles may be smaller.
    journal = r["engine-22b"]["contacts"]["power.shaftSealL67/axle.R"]
    mesh = r["seal-mesh19"]["meshPairs"]
    require(
        proof["sources"]["power"] == "8e824618f4d6900185aa0f438719ea4442708a995844784dca48f81610f2e2e5"
        and proof["sources"]["shafts"] == "b6daa0ae15262531c7679f701ec0275e79171ce1424826a6f92012bebb69a7a2"
        and all(journal[k] == mesh[k] for k in ("labels", "bounds", "pairs")),
        "Recheck the shaft seal",
    )
    step = r["seal-step19"]
    require(step["envelopeCommonMM3"] == 0 and step["controlCommonMM3"] > 0, "Seal control")


def local(link, name, extra=""):
    return f'<a href="{escape(link)}"{extra}>{escape(name)}</a>'


def record(key, label):
    return local("Evidence/" + key + ".json", label)


def readings(index):
    items = []
    for i, example in enumerate(index["examples"], 1):
        name = example["label"]
        value = example["lengthMM"]
        items.append(f"""<a class="read" href="{SECTION_PAGE}#reading={i}">
            <span><small>Cut {example["cut"] + 1:02d}</small> {escape(name)}</span>
            <b>{value:,.2f} <i>mm</i></b>
            <span class="note">{escape(example["note"])}</span>
            <span class="jump" aria-hidden="true">↗</span></a>""")
    return "".join(items)


def catalog(index):
    groups = {}
    for i, part in enumerate(index["parts"]):
        groups.setdefault(part["layer"], []).append((i, part))
    sections = []
    for name, items in groups.items():
        rows = []
        for i, p in items:
            optional = "<em>Optional</em> " if i >= index["visible"] else ""
            size = " × ".join(f"{v:,.1f}" for v in p["span"])
            rows.append(f"""<li><div>{optional}
                {local(SECTION_PAGE + "#part=" + quote(p["key"], safe=""), p["name"])}
                <small>{escape(p["key"])}</small></div>
                <p>{escape(p["status"])}</p>
                <span>{size} mm<small>{p["vertices"]:,} vertices</small></span></li>""")
        sections.append(f"""<details class="family"><summary>{escape(name)}
                         <span>{len(items)}</span></summary><ul>{"".join(rows)}</ul></details>""")
    return "\n".join(sections)


def hub_table():
    links = []
    for part, label in SOLIDS.items():
        row = "".join(
            "<td>" + local("Evidence/" + tag + "/" + part + ".step", tag + " STEP", " download") + "</td>"
            for tag in HUBS
        )
        links.append("<tr><th scope='row'>" + label + "</th>" + row + "</tr>")
    return "\n".join(links)


def observations(records):
    result = []
    for k, label in PAIRS.items():
        item = records[k + "-22b"]
        result.append(f"""<tr><th scope="row">{record(k + "-22b", label)}</th>
            <td>{item["pairs"]:,}</td><td>{item["triangleTests"]:,}</td>
            <td>{len(item["contacts"])}</td></tr>""")
    return "\n".join(result)


def headroom(records):
    readings = {
        (p["side"], p["shiftMM"]): p["analogueIn"]
        for p in records["headroom-22"]["probes"]
        if p["lateral"] == "cushion"
    }
    lines = []
    for shift in (-240, -120, 0, 120, 240):
        label = "As transferred" if not shift else f"{abs(shift)} mm " + ("forward" if shift < 0 else "aft")
        cells = "".join(f"<td>{readings[side,shift]:.2f} in</td>" for side in ("L","R"))
        lines.append(f'<tr><th scope="row">{label}</th>{cells}</tr>')
    return "\n".join(lines)


def profiles(r):
    measured = r["returns-22"]["checks"]

    def panel(key, label):
        item = measured[key]
        profile = item["profile"]
        x = profile["originMM"][0]
        a, b = profile["afterMM"]
        step = sum((u - v) ** 2 for u, v in zip(a[0], b[0], strict=True)) ** 0.5
        marks = []
        for role, heading, ox, oy, scale in [
            ("before", "Earlier", 138, 68, 17),
            ("after", "Revised ×5", 333, 53, 85),
        ]:
            middle = 110 if role == "before" else ox
            start, stop = middle - scale / 2, middle + scale / 2
            marks.append(f"""<text x="{middle}" y="28">{heading}</text>
                <path stroke="#73898e" stroke-dasharray="5 6" d="M{ox} 40 V239"/>
                <path stroke="#b5cdcb" d="M{start} 252 h{scale} M{start} 247 v10 M{stop} 247 v10"/>
                <text x="{middle}" y="279" fill="#b5cdcb">1 mm</text>""")
            for color, strip in zip(("#89dbd3", "#f0b775"), profile[role + "LocalMM"], strict=True):
                points = [(ox + scale * u, oy + scale * v) for u, v, _ in strip]
                require(all(14 < u < 426 and 39 < v < 240 for u, v in points), "Recheck view bounds")
                line = " ".join(f"{u:.4f},{v:.4f}" for u, v in points)
                dots = "".join(
                    f'<circle fill="{color}" cx="{u:.4f}" cy="{v:.4f}" r="3.6"/>' for u, v in points
                )
                marks.append(
                    f'<polyline stroke="{color}" fill="none" stroke-width="2.4" points="{line}"/>{dots}'
                )
        name = f"{label}, earlier return and revised {step:.2f} mm step at five times the scale"
        return f"""<div class="profile"><h4>{label}</h4>
            <svg role="img" aria-label="{name}" viewBox="0 0 440 292">
              <g fill="#f1f5f5" text-anchor="middle" font-size="16" font-family="Consolas, monospace">
                <path stroke="#42565d" d="M220 12 V276"/>
                {"".join(marks)}
              </g>
            </svg>
            <small>X +{x:.2f} mm &nbsp; / &nbsp; Step {step:.2f} mm</small>
          </div>"""

    return panel("windshield", "Windshield") + panel("backlight", "Rear glass")


def joint_table(reports, index):
    labels = {part["key"]: part["name"] for part in index["parts"]}

    def target(name):
        return local(SECTION_PAGE + "#part=" + quote(name, safe=""), labels[name])

    lines = []
    for key, hit in reports["panel-joints22"]["checks"].items():
        if not hit["current"]:
            continue
        first, second = key.split("/")
        old = reports["panel-joints19b"]["checks"][key]
        counts = hit["currentMaterials"]
        require(sum(counts.values()) == hit["current"], "Intersection material groups")
        detail = "<br>".join(f"{escape(k)} · {count:,}" for k, count in counts.items())
        lines.append(
            f'<tr><th scope="row">{target(first)}<br>{target(second)}</th>'
            f"<td>{old['current']:,}</td><td>{hit['current']:,}</td><td>{detail}</td></tr>"
        )
    return "\n".join(lines)


def photo_chart(r):
    glass = r["glass12"]
    old = glass["baseline"]
    current = r["proof"]["alignment"]
    # The revised seal edge and the outermost edge of all materials differ significantly.
    borders = {pane["pane"]: pane["meanAbsolute"] for pane in r["verify-22"]["photo"]["profile"]["borders"]}

    def row(label, a, b):
        require(max(a, b) <= 5 and min(a, b) >= 0, "Update source ranges")
        worse = ' class="higher"' if b > a else ""
        return f"""<tr{worse}><th scope="row">{label}</th>
           <td><meter min="0" max="5" value="{a}"></meter>{a:.2f}</td>
           <td><meter min="0" max="5" value="{b}"></meter>{b:.2f}</td>
           <td>{b - a:+.2f}</td></tr>"""

    seals = [
        row(label, old["photo"][key]["meanAbs"], borders[key])
        for label, key in [("Windshield seal", "windshield"), ("Rear glass seal", "backlight")]
    ]
    side = [
        row(
            label,
            old["archive"]["111"]["observations"][key]["meanAbsolute"],
            current["archive"]["111"]["observations"][key]["meanAbsolute"],
        )
        for label, key in [
            ("Roof", "roof"),
            ("Front side glass", "front"),
            ("Rear side glass", "rear"),
            ("Fixed quarter", "quarter"),
        ]
    ]
    return "".join(seals), "".join(side)


def appendix(source, prefix):
    # The reader is standalone. Keep links to other pages in this volume.
    # Display repository-only locators as text rather than unresolved local links.
    from markdown_it import MarkdownIt

    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    content = md.render((DOCS / source).read_text("utf8"))

    def links(m):
        url, label = m.groups()
        if url.startswith(("https://", "http://")):
            return f'<a href="{url}" rel="noopener noreferrer">{label}</a>'
        if url in ("grand-prix-assembly.md", "grand-prix.md"):
            target = "assembly" if "assembly" in url else "exterior"
            return f'<a href="#{target}">{label}</a>'
        return f'{label} <span class="locator">({url})</span>'

    content = re.sub(r'<a href="([^"]+)">(.+?)</a>', links, content, flags=re.S)
    content = re.sub(
        r"<h([1-5])>(.+?)</h\1>", lambda m: f"<h{int(m[1]) + 1}>{m[2]}</h{int(m[1]) + 1}>", content
    )
    content = content.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
    return f'<article id="{prefix}">{content}</article>'


def page(index, r):
    template = (HERE / "dossier.html").read_text("utf8")
    seals, side = photo_chart(r)
    records = [record(k, k) for k in sorted(r)]
    fields = {
        "CSS": (HERE / "dossier.css").read_text("utf8"),
        "SCRIPT": (HERE / "dossier.mjs").read_text("utf8"),
        "CATALOG": catalog(index),
        "READINGS": readings(index),
        "HUBS": hub_table(),
        "CAPS": anchor_rows(r),
        "SEALS": seals,
        "SIDE": side,
        "OBSERVATIONS": observations(r),
        "HEADROOM": headroom(r),
        "JOINTS": joint_table(r, index),
        "PROFILES": profiles(r),
        "RECORDS": "\n".join(records),
        "SOURCE": appendix("grand-prix-assembly.md", "assembly") + appendix("grand-prix.md", "exterior"),
        "TABLE": TABLE,
        "REVISION": index["revision"],
    }
    for name, body in fields.items():
        marker = "<!-- " + name + " -->"
        require(template.count(marker) == 1, "Missing field " + name)
        template = template.replace(marker, body)
    require("<!-- " not in template, "Incomplete reader")
    return clean(template.encode(), "Evidence.html")


def dossier(review, checks, models, output):
    require(not output.exists(), "Choose a fresh guide directory")
    index = verify_base(review)
    r = collect(review, checks, models, output, index)
    write_only(output / "Evidence.html", page(index, r))
    write_only(output / "README.md", clean((HERE / "guide.md").read_bytes(), "Guide"))
    print(
        "Assembly evidence",
        len(r),
        "records,",
        len(index["parts"]),
        "parts,",
        (output / "Evidence.html").stat().st_size,
        "bytes",
    )


def guide_files():
    yield "README.md"
    yield "Evidence.html"
    yield "Evidence/proof.json"
    for key in [*REPORTS, *(x + "-22b" for x in PAIRS), *(skin_key(x) for x in SKINS)]:
        yield "Evidence/" + key + ".json"
    for tag in HUBS:
        yield "Evidence/" + tag + "/pairs.json"
        for name in SOLIDS:
            yield "Evidence/" + tag + "/" + name + ".step"


def review_files():
    yield from guide_files()
    yield from (f"Sections/{i}.js" for i in range(71))
    yield from ORIGINALS


def checked_guide(folder, index):
    r = {}
    for name in guide_files():
        data = clean((folder / name).read_bytes(), name)
        if name.endswith(".json"):
            r[name.removeprefix("Evidence/").removesuffix(".json")] = json.loads(data)
    check_records(r, index)
    require(page(index, r) == (folder / "Evidence.html").read_bytes(), "Outdated evidence guide")
    require((folder / "README.md").read_bytes() == (HERE / "guide.md").read_bytes(), "Outdated instructions")


def publish(review, folder):
    index = verify_base(review)
    checked_guide(folder, index)
    require(
        all(not (review / name).exists() for name in [*guide_files(), MANIFEST]), "Preserve previous review"
    )
    for name in guide_files():
        write_only(review / name, (folder / name).read_bytes())
        require(digest(review / name) == digest(folder / name), "Changed file " + name)
    manifest = "".join(f"{digest(review / name)}  {name}\n" for name in sorted(review_files()))
    write_only(review / MANIFEST, manifest.encode("ascii"))
    print("Added guide and checksums for", len(manifest.splitlines()), "files")


def seal(review):
    index = verify_base(review)
    checked_guide(review, index)
    entries = {}
    for line in (review / MANIFEST).read_text("ascii").splitlines():
        signature, path = line.split("  ", 1)
        require(path not in entries, "Duplicate entry")
        entries[path] = signature
    require(sorted(entries) == sorted(review_files()), "Mismatched review file list")
    entries[MANIFEST] = digest(review / MANIFEST)
    for name, signature in entries.items():
        path = review / name
        require(path.resolve().is_relative_to(review.resolve()), "Asset outside review")
        require(digest(path) == signature, "File changed " + name)
    return entries


def archive(review, output):
    """ZIP is private and contains only the review allowlist. Never walk the workspace."""
    entries = seal(review)
    with ZipFile(output, "x", compression=ZIP_STORED) as bundle:
        for name in entries:
            bundle.write(review / name, name)
    audit_zip(output, entries)


def audit_zip(output, entries):
    with ZipFile(output) as source:
        require(source.namelist() == list(entries), "Review directory changed")
        for name, signature in entries.items():
            with source.open(name) as f:
                require(file_digest(f, "sha256").hexdigest() == signature, "Archive mismatch " + name)
    print(output.name, len(entries), "verified members", output.stat().st_size, "bytes", digest(output))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for action, keys in {
        "build": "review checks models output",
        "publish": "review folder",
        "archive": "review output",
        "verify": "review output",
    }.items():
        cmd = commands.add_parser(action)
        for key in keys.split():
            cmd.add_argument(key, type=Path)
    args = cli.parse_args()
    if args.command == "build":
        dossier(args.review, args.checks, args.models, args.output)
    elif args.command == "publish":
        publish(args.review, args.folder)
    elif args.command == "archive":
        archive(args.review, args.output)
    else:
        audit_zip(args.output, seal(args.review))
