"""Build the native Regal exterior and assembled GLB for review in REVision."""

import argparse
import gzip
import json
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np

from tools.native_geometry import encode_surface, native_summary

from .body import sheet
from .datums import CAP, HEIGHT, HUB, LENGTH, NOSE, RADIUS, ROOT, TAIL, TF, TR, WB, WIDTH
from .fascia import fascia
from .glass import greenhouse, lids
from .surface import Assembly
from .trim import trim
from .wheels import wheels

STEM = "Regal-GS-1997-Study"
STUDY = {
    "vehicle": "US 1997½ Buick Regal GS sedan",
    "application": "W · FWD · 3800 Series II L67 · 4T65-E HD",
    "scope": "Exterior visual study · estimated surfaces · no fit or clearance claim",
    "limitations": "Opaque glass, no cabin, powertrain, mounts or surveyed hidden geometry.",
    "revision": "reg97-gs-study-2.1",
    "assessment": {
        "accuracy": "Visual study",
        "confidence": "Low",
        "scope": "1997½ Regal GS exterior",
        "basis": "Buick’s brochure and owner’s manual agree on a 109 in wheelbase. They give different "
        "overall lengths of 196.2 in and 194.5 in. This study uses the GS brochure dimensions and "
        "photographs of two 1997 GS cars.",
        "limits": "Body contours, lamps, glass and loaded height are estimates. Panel gaps and wheel offset "
        "are unknown. The cabin, engine and mounts are absent. Photo alignment cannot establish physical fit.",
    },
    "quality": "visual study",
    "opacity": {"lens": 0.17, "rubyLens": 0.47},
    "configuration": "Solid roof, nine-opening aluminum wheels, two-tone Bordeaux and gray appearance",
    "evidence": "docs/regal-1997.md",
    "origin": "Midpoint of the front hubs",
    "axes": "X left, Y up, Z forward",
    "nominalMM": dict(length=LENGTH, width=WIDTH, height=HEIGHT, wheelbase=WB, frontTrack=TF, rearTrack=TR),
    "derivedMM": dict(frontOverhang=-NOSE, rearOverhang=TAIL - WB, unloadedRadius=RADIUS),
    "estimatedMM": dict(hubHeight=HUB, capFace=CAP),
}
# Approximate sRGB display colours, metalness and roughness. No paint formula.
PALETTE = {
    "pearl": ("6c182e", 0.57, 0.211),
    "wine": ("471323", 0.33, 0.27),
    "graphite": ("3e4248", 0.39, 0.285),
    "gap": ("0e0b10", 0.04, 0.72),
    "seal": ("1b1c23", 0.02, 0.52),
    "darkMetal": ("35373b", 0.62, 0.31),
    "solar": ("23313b", 0.34, 0.16),
    "mirror": ("c4d0d7", 0.88, 0.12),
    "under": ("16171c", 0.0, 0.89),
    "shadow": ("22232a", 0.07, 0.77),
    "tread": ("262529", 0.0, 0.89),
    "rubber": ("303035", 0.03, 0.65),
    "sidewall": ("39383b", 0.02, 0.67),
    "wiper": ("303138", 0.45, 0.32),
    "bright": ("d4d8dd", 0.85, 0.205),
    "polished": ("f4f5f8", 0.88, 0.132),
    "alloy": ("cbd1d7", 0.77, 0.26),
    "shadowMetal": ("717579", 0.72, 0.31),
    "gunmetal": ("666971", 0.71, 0.307),
    "amber": ("f98307", 0.19, 0.185),
    "amberDark": ("a43d03", 0.36, 0.22),
    "gold": ("cfb565", 0.78, 0.192),
    "reflector": ("a0a6ab", 0.84, 0.139),
    "silvered": ("e0e5e2", 0.968, 0.118),
    "diffuser": ("bcc5c7", 0.5, 0.26),
    "bulb": ("fff1d1", 0.38, 0.17),
    "lens": ("c9d9e2", 0.24, 0.12),
    "ruby": ("870719", 0.32, 0.217),
    "red": ("bf0a1b", 0.27, 0.18),
    "rubyLens": ("8c0412", 0.32, 0.128),
    "blue": ("234385", 0.4, 0.23),
}


def assembled():
    model = Assembly()
    for build in (sheet, lids, greenhouse, trim, fascia, wheels):
        build(model)
    return model


def export(output):
    output.mkdir(exist_ok=True, parents=True)
    if any(output.iterdir()):
        raise FileExistsError("Choose an empty directory to preserve earlier studies")
    rows = []
    geometry = output / (STEM + ".gz")
    with geometry.open("xb") as archive:
        with gzip.GzipFile(fileobj=archive, mode="wb", filename="", mtime=0, compresslevel=5) as stream:
            for (part, material, _), p, f in assembled().rows():
                points = np.ascontiguousarray(p[:, [0, 2, 1]] * [1, 1, -1], dtype="<f8")
                faces = f.astype("<u4")
                visibility = np.full(len(points), 255, np.uint8)
                row, data = encode_surface(points, faces, visibility)
                hashes = [sha256(a.tobytes()).hexdigest() for a in (points, faces, visibility)]
                rows.append(dict(**row, part=part, material=material, sha256=hashes))
                stream.write(data)
    manifest = dict(
        **STUDY,
        units="mm",
        rows=rows,
        palette=PALETTE,
        nativeSurfaces=native_summary(rows),
        geometrySha256=sha256(geometry.read_bytes()).hexdigest(),
    )
    (output / (STEM + ".json")).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    subprocess.run(
        ["node", str(Path(__file__).with_name("display.mjs")), str(output.resolve())], check=True, cwd=ROOT
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    export(parser.parse_args().directory)
