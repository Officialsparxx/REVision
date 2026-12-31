"""Compare registered flange observations with nearby CAD section edges.

This is a one-way, in-sample contour check. Axial offset, camera error,
occlusion and wall draft contribute. It is not a tolerance or clearance.
"""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np


def edges(section):
    path = section["pieces"]["housing"]["path"]
    segments = []
    for loop in path.split("Z"):
        if not loop:
            continue
        points = np.array([p.split() for p in loop.removeprefix("M").split("L")], dtype=float)
        spans = np.roll(points, -1, axis=0) - points
        length = np.linalg.norm(spans, axis=1)
        # Exclude the drilled circles while retaining the isolated patch
        # between the hydraulic cutouts. It has a short perimeter.
        if np.max(np.ptp(points, axis=0)) > 18:
            segments.append(np.column_stack((points, spans))[length > 1e-7])
    return np.vstack(segments)


def check(group, section):
    segments = edges(section)
    u, v = segments[:, :2], segments[:, 2:]
    vv = np.einsum("ij,ij->i", v, v)
    errors = []
    for x, z in group:
        point = [x, 0, z]
        sample = np.array([np.dot(point, section["right"]), -np.dot(point, section["up"])])
        rel = sample - u
        t = np.einsum("ij,ij->i", rel, v) / vv
        delta = rel - v * np.clip(t[:, None], 0, 1)
        errors.append(float(np.min(np.linalg.norm(delta, axis=1))))
    return {
        "count": len(errors),
        "rmsMM": round(float(np.sqrt(np.mean(np.square(errors)))), 2),
        "maxMM": round(max(errors), 2),
        "peakAtMM": group[int(np.argmax(errors))],
        "distanceMM": np.round(errors, 2).tolist(),
    }


def compare(folder, survey):
    cuts = json.loads((folder / "sections.json").read_text(encoding="utf-8"))
    digest = sha256((folder / "LS1-F-body-study.step").read_bytes()).hexdigest()
    if digest != cuts["sha256"]:
        raise ValueError("Sections do not describe this STEP")
    planes = {cut["id"]: cut for cut in cuts["sections"]}
    report = {"sha256": digest, "scope": "In-sample edge differences only. No fit assessment."}
    for name, section in [
        ("approximateOutlineMM", "bell"),
        ("rimOutsideMM", "gearbox"),
        ("openingMM", "gearbox"),
    ]:
        stats = check(survey["housing"]["reference"][name], planes[section])
        report[name] = stats
        print(name, "RMS mm", stats["rmsMM"], "peak mm", stats["maxMM"], "at", stats["peakAtMM"])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    base = args.folder
    data = json.loads((base / "survey.json").read_text(encoding="utf-8"))
    if args.compare:
        compare(args.compare, data)
    else:
        with (base / "profiles.json").open("x", encoding="utf-8") as stream:
            json.dump(compare(base, data), stream, ensure_ascii=False, allow_nan=False, indent=2)
            stream.write("\n")
