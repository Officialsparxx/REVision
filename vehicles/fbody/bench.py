"""Prepare one independent, uninstalled reference for the offline inspector.

Use a new folder. A CAD reference needs its original, separately checked
export as --cad. The review includes its source files by name and hash.
"""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from . import component
from .design import HERE, ROOT, read
from .export import write
from .join import read_pair, require

LABELS = {
    "gearbox": "DXA T56 with Hurst selector",
    "pilot": "Pilot bearing · 14061685",
    "joint": "3R service universal joint",
    "clip": "Loose retaining ring",
    "frontDisc": "BR55034 front disc",
    "rearDisc": "BR55050 rear disc",
    "frontBrake": "Right front caliper and linings",
    "rearBrake": "Right rear caliper and linings",
    "jounce": "Rear jounce bumper",
    "link": "Stabilizer link",
}


def disc(key, cad):
    from vehicles.gp97.review.running_gear import cad_reference

    from . import rear_disc, rotor

    front = key == "frontDisc"
    axle = "front" if front else "rear"
    master = rotor if front else rear_disc
    source = cad / (axle + ".json")
    digest = component.digest(source)
    spec = master.recipe()
    m, report = cad_reference(cad, axle, master.STEP, spec, master.design_id())
    require(digest == component.digest(source), "Disc export changed during readback")
    files = [HERE / "rotor.py", HERE / "rotor.json", HERE / "export.py", HERE / "bench.py"]
    if not front:
        files += [HERE / "rear_disc.py", HERE / "rear-disc.json"]
    files += [ROOT / name for name in (
        "packs/brakes.json", "packs/gm-3800.json", "vehicles/gp97/review/rotors.py",
        "vehicles/gp97/review/running_gear.py", "vehicles/common/mesh.py",
    )]
    meta = dict(
        group=key, frame="Millimetres. Origin at wheel face center, +X outboard, first clearance hole on +Z.",
        assessment=spec["status"], reference=spec, hostTransform=None, reportSha256=digest,
        relativeMeshVolumeChange=report["relativeMeshVolumeChange"],
        conversion="STEP axes [u,v,outboard] become [outboard,u,v] in NPZ. GLB float32 m [X,Z,-Y].",
        sourceSha256={f.relative_to(ROOT).as_posix(): sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                      for f in files},
    )
    return {key + ".steel": m}, meta, {source.name: digest, master.STEP: report["stepSha256"]}


def solid(key, cad):
    if key in ("frontDisc", "rearDisc"):
        return disc(key, cad)

    from . import driveline, pilot, suspension

    group = {
        "jounce": suspension, "link": suspension, "joint": driveline, "clip": driveline, "pilot": pilot,
    }[key]
    parts, meta = component.assemble(cad, group.metadata(key))
    report = cad / "components.json"
    originals = {report.name: meta["reportSha256"]}
    for name, entry in read(report)["masters"].items():
        require(name.isalpha() and name.isascii(), "Unexpected CAD master name")
        originals[name + ".brep"] = entry["brepSha256"]
        originals[name + ".step"] = entry["stepSha256"]
    return parts, meta, originals


def build(key, cad=None):
    if key in ("gearbox", "frontBrake", "rearBrake"):
        require(cad is None, "This mesh does not take a CAD input")
        if key == "gearbox":
            from . import gearbox

            parts, record = gearbox.build()
            return parts, record, {}
        from . import caliper

        axle = "front" if key == "frontBrake" else "rear"
        meta = caliper.review(axle)
        meshes = caliper.build(axle)
        require(meta == caliper.review(axle), "Brake source changed during inspection")
        return meshes, meta, {}
    require(cad is not None, "Supply the original CAD export using --cad")
    return solid(key, cad)


def save(key, out, cad=None):
    if out.exists():
        raise FileExistsError("Use a fresh inspection folder")
    parts, record, originals = build(key, cad)
    require(record["hostTransform"] is None and "placements" not in record, "Unexpected vehicle placement")
    # Match the JSON representation read back from both containers.
    record = json.loads(json.dumps(record, allow_nan=False))
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "checked"
        count = write(stage, parts, record)
        _, _, pair = read_pair(stage, key, record, record["assessment"], retain_faces=key == "gearbox")
        require(all(count[k] == pair[k] for k in count), "Mesh counts changed")
        for name, digest in originals.items():
            require(component.digest(cad / name) == digest, "Changed CAD input " + name)
        manifest = dict(
            kind="part", key=key, title=LABELS[key], frame=record["frame"], file="study.glb",
            sha256=pair["glbSha256"], sceneTriangles=count["triangles"], originals=originals, **pair,
        )
        (stage / "reference.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf8")
        stage.rename(out)
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=LABELS)
    parser.add_argument("out", type=Path)
    parser.add_argument("--cad", type=Path)
    args = parser.parse_args()
    print(save(args.group, args.out, args.cad))
