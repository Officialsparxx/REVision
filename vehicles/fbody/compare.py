"""Check the saved outer surfaces against public photo readings.

No new mesh is built. Only the staged native positions are used. Each
landmark is sampled from a named visible component or a documented summary
of it. These are comparisons of apparent features, never fit measurements.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .archive import digest_file, pair
from .design import D, HERE, read, wheel_centers
from .study import metadata
from .survey import View


def center(p):
    """Midpoint of the visible component's axis-aligned bounds."""
    return (np.min(p, axis=0) + np.max(p, axis=0)) * 0.5


def end(p, axis, high=True, band=0.3):
    """Center of a narrow strip at an extremity, to reduce dependence on sampling."""
    x = p[:, axis]
    at = x.max() if high else x.min()
    return center(p[abs(x - at) <= band])


def at_center(p):
    return p[np.abs(p[:, 0]) <= 0.01]


def wheel(get):
    cap = get("hubCap.alloy")
    flange = get("flange.alloy")
    out = {}
    for axle in ("front", "rear"):
        label = axle[0].upper()
        hub = np.array(wheel_centers()[axle + "L"])
        out["cap" + label] = hub + [cap[:, 0].max(), 0, 0]
        out["rimTop" + label] = hub + end(flange, 2)
        out["rimBottom" + label] = hub + end(flange, 2, False)
    return out


def sides(get):
    p = get("L.door.paint")
    out = {
        "handle": center(get("L.paddle.paint")),
        "lock": center(get("L.key.chrome")),
        "fuel": center(get("L.fuel.paint")),
        "fenderMark": center(get("L.script.gloss")),
    }
    for name, axis, front in (("A", 0, True), ("B", D["wheelbase"], False)):
        # The door mesh includes the folded returns. Choose a seam endpoint
        # in the outer 8 mm of each height band, on the visible side.
        half = p[np.abs(p[:, 1] - axis) < D["wheelbase"] / 2]
        for suffix, mark in (("", half[:, 2].max()), ("Low", half[:, 2].min()),
                             ("Fold", center(get("L.doorStrip.paint"))[2] + (-1 if front else 1) * 18)):
            strip = half[np.abs(half[:, 2] - mark) < 8]
            edge = np.min(strip[:, 1]) if front else np.max(strip[:, 1])
            out["door" + name + suffix] = end(strip[abs(strip[:, 1] - edge) < 8], 0)
    for axle, station, label in (("front", 0, "F"), ("rear", D["wheelbase"], "R")):
        # Row zero is the actual aperture. The rolled bead continues up the painted side.
        arch = get("L." + axle + "Roll.paint").reshape(10, -1, 3)[0]
        out["arch" + label] = end(arch, 2, band=0.6)
        for suffix, sign in (("Low", -1), ("End", 1)):
            half = arch[(arch[:, 1] - station) * sign > 0]
            at = half[:, 2].min()
            out["arch" + label + suffix] = end(half[half[:, 2] < at + 5], 0)
    return out


def canopy(get):
    # Each top zone ends on a common station. The outermost reveal is
    # included by using the cross-car joint and selecting its outside end.
    joints = get("L.joint.seal")
    belts = get("L.belt.seal")
    door = get("L.door.solar")
    rear = get("L.wrap.solar")
    spine = get("L.spine.gloss")
    top = at_center(spine)
    cowl = at_center(get("L.cowl.gloss"))
    tail = at_center(get("L.hatchEdge.gloss"))
    return {
        "railFront": end(joints[joints[:, 1] < 1530], 0),
        "railRear": end(joints[(joints[:, 1] >= 1530) & (joints[:, 1] < 1960)], 0),
        "bandRear": end(joints[joints[:, 1] >= 1960], 0),
        "railSpineF": end(top, 1, False),
        "railSpineR": end(top, 1),
        "roof": end(top, 2, band=0.1),
        "cowl": end(cowl, 1, False),
        "hatchEnd": end(tail, 1),
        "glassEnd": end(belts, 1),
        "sailFront": end(door, 1),
        "sailRear": end(rear, 2, False),
    }


def lids(get):
    hood = get("L.hood.paint")
    return {
        "hoodCenter": end(at_center(hood), 1, False),
        "hoodSide": end(hood[hood[:, 0] > 400], 1, False),
        "cowlSide": end(hood, 1),
    }


def equipment(get):
    cap = get("L.case.paint")
    return {"mirrorOuter": end(cap, 0), "mirrorBase": end(cap, 1, False)}


def case_span(get):
    """Use the farthest vertex of each case, excluding inserts, wipers and stalks."""
    left = get("L.case.paint")[:, 0].max()
    right = get("R.case.paint")[:, 0].min()
    if not right < 0 < left:
        raise ValueError("Check DG7 case sides")
    return float(left - right)


def front(get):
    head = get("L.headRim.gloss")
    turn = get("L.turnCover.citrine")
    grille = get("grilleLip.paint")
    seam = grille[np.abs(grille[:, 0]) < 3]
    middle = at_center(get("L.fascia.paint"))
    return {
        "turnOuter": end(turn, 0),
        "turnInner": end(turn, 0, False),
        "lampInner": end(head, 0, False),
        "lampOuter": end(head, 0),
        "lampPeak": end(head, 2),
        "lampLow": end(head, 2, False),
        "noseMark": center(get("shield.chrome")),
        "fog": center(get("L.fogCover.outerlens")),
        "scoopTip": end(get("L.scoop.paint"), 0, False),
        "grilleTip": end(grille[grille[:, 2] > 120], 0),
        "grilleTop": end(seam, 2),
        "grilleLow": end(seam, 2, False),
        "nose": end(middle, 1, False),
        "noseLip": end(middle, 2, False),
    }


def rear(get):
    tail = get("L.tailRim.gloss")
    stop = get("stop.lampred")
    wing = get("bridge.paint")
    seam = get("L.separation.seal")
    cover = at_center(get("L.skin.paint"))
    lamp = get("L.running.candy")
    outlet = get("L.outlet.steel")
    return {
        "antenna": center(get("R.aerialBase.trim")) * [-1, 1, 1],
        "reflector": center(get("L.reflector.candy")),
        "tipOuter": end(tail, 0),
        "tipInner": end(tail, 0, False),
        "splitTail": end(lamp[abs(lamp[:, 2] - 427) < 3], 0, False),
        "tipPeak": end(tail, 2),
        "tipLow": end(tail, 2, False),
        "deckSeam": end(seam[seam[:, 1] > 3350], 1, False),
        "wingSide": end(wing[abs(wing[:, 0] - 685) < 3], 1),
        "wingTop": end(at_center(wing), 2),
        "wingMark": center(stop),
        "lockHatch": center(get("lockRing.chrome")),
        "panelLine": center(at_center(get("L.panelBreak.seal"))),
        "tailSeam": center(at_center(seam)),
        "tail": end(cover, 1),
        "exhaust": end(outlet, 1),
        "lipBottom": end(cover, 2, False),
    }


PROBES = dict(canopy=canopy, equipment=equipment, front=front, rear=rear, sides=sides, lids=lids, wheel=wheel)


def inspect_sections(folder):
    """Read one native section at a time. No implicit rebuild of missing data."""
    model, bounds, files = {}, {}, {}
    mirrors = None
    for name in PROBES:
        files[name] = pair(folder / name)
        with np.load(folder / name / "study.npz", allow_pickle=False) as saved:
            if json.loads(saved["metadata"].item()) != metadata(name):
                raise ValueError(f"Stale or mismatched section {name}")

            def get(label, section=saved):
                return section[label + ".p"]

            features = PROBES[name](get)
            if name == "equipment":
                mirrors = case_span(get)
            if features.keys() & model.keys() or not np.isfinite(list(features.values())).all():
                raise ValueError(f"Invalid landmarks in {name}")
            model.update(features)
            ranges = []
            for key in saved.files:
                if key.endswith(".p") and key not in ("R.aerial.gloss.p", "R.aerialBase.trim.p"):
                    points = saved[key]
                    ranges.append([points.min(0), points.max(0)])
            low, high = np.moveaxis(ranges, 1, 0)
            bounds[name] = [low.min(0), high.max(0)]
        if files[name] != pair(folder / name):
            raise ValueError(f"Study changed during photo inspection of {name}")
    return model, bounds, mirrors, files


def score(data, model, *, holdout):
    """Fit only the camera. The inspection model remains fixed in its hub frame."""
    names = list(model)
    positions = np.asarray(list(model.values()))
    used = data["checkSources" if holdout else "fitSources"]
    reports = {}
    for name, row in data["views"].items():
        if row["source"] not in used:
            continue
        points = {k: p for k, p in row["points"].items() if k.removeprefix("-") in model}
        v = View({**row, "points": points}, names, data["registration"])
        camera = v.register_only(positions)
        entry = v.report(camera, positions, True)
        entry["omitted"] = [k for k in row["points"] if k not in points]
        reports[name] = entry
    return reports


def evaluate(folder, holdout=False):
    photos = HERE / "photos.json"
    source = digest_file(photos)
    data = read(photos)
    model, bounds, mirrors, files = inspect_sections(folder)
    if digest_file(photos) != source:
        raise ValueError("Photo observations changed during inspection")
    body = [b for name, b in bounds.items() if name not in ("wheel", "equipment")]
    width = max(b[1][0] for b in body) - min(b[0][0] for b in body)
    lengths = {
        "length": max(b[1][1] for b in body) - min(b[0][1] for b in body),
        "width": width,
        "height": bounds["canopy"][1][2] + D["hubHeight"],
        "wheelbase": model["capR"][1] - model["capF"][1],
    }
    return dict(
        stage="check views" if holdout else "development views",
        inputs=files, observationsSha256=source,
        methodSha256={key: digest_file(HERE / key) for key in ("compare.py", "survey.py", "../common/cameras.py")},
        method="Projected native mesh features. Camera fitted only to named register marks per image. "
               "Signed error is projection minus hand reading. Omit plate marks because the well is empty.",
        limits="The mast and mirrors are excluded from body size. Height uses the estimated loaded road. "
               "Reported differences are model observations only. Registration and lens error remain.",
        mesh_mm={k: v.round(3).tolist() for k, v in model.items()},
        nominal_mm={k: D[k] for k in lengths},
        envelope_mm={k: round(float(v), 3) for k, v in lengths.items()},
        difference_mm={k: round(float(v - D[k]), 3) for k, v in lengths.items()},
        mirror_span_mm=round(mirrors, 3),
        views=score(data, model, holdout=holdout),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--holdout", action="store_true", help="Reserve this for the fixed review version")
    args = parser.parse_args()
    if args.report.exists():
        parser.error("Choose a fresh report path")
    result = evaluate(args.folder, args.holdout)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("x", encoding="utf8") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")
    print("Envelope minus nominal (mm)", result["difference_mm"])
    for name, row in result["views"].items():
        print(name, row["count"], "median", row["median_px"], "p90", row["p90_px"], "px")


if __name__ == "__main__":
    main()
