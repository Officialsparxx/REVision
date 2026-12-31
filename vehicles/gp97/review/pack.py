"""Package the five saved sections without resampling. Work only in a new output folder."""

import argparse
import gzip
import json
import tempfile
from hashlib import sha256
from pathlib import Path

import numpy as np

from tools.grand_prix import (
    APPLICATION,
    CAMERA,
    FRAME,
    PACK_ID,
    PAIRED,
    RUNNING_GEAR,
    STATUS,
    table_digest,
    verify_table,
)
from tools.native_geometry import encode_surface, native_summary

from ..mesh import Mesh
from ..pack import fingerprint, sections
from ..parts import PALETTE
from .backlight import heater, stop_lamp
from .details import FINISHES, details
from .door_mirrors import install as door_mirrors
from .inside_mirror import LENGTH as MIRROR_LENGTH
from .inside_mirror import installed as inside_mirror
from .measure import inspection, rolling, seating, side_diagram, survey
from .reference import saved_source
from .registration import badge_location
from .running_gear import install


def digest(array):
    return sha256(np.ascontiguousarray(array)).hexdigest()


def scene_axes(array):
    """Right-handed, original front axle origin. Do not bake in road height or centering."""
    return np.column_stack((array[:, 0], array[:, 2], -array[:, 1]))


def runs(mask):
    """Signed run lengths are enough to restore the exact authored vertex and face order."""
    ends = np.flatnonzero(np.diff(mask)) + 1
    lengths = np.diff(np.r_[0, ends, len(mask)])
    return np.where(mask[np.r_[0, ends]], lengths, -lengths).tolist()


def partition(part, m, seen):
    if part not in PAIRED:
        return [(part, m, seen)], {}
    left = m.p[:, 0] > 0
    face_left = left[m.t[:, 0]]
    if (m.p[:, 0] == 0).any() or not (left[m.t] == face_left[:, None]).all():
        raise ValueError(f"Cannot separate sides of {part} without cutting triangles")
    output = []
    for side, points, triangles in (("L", left, face_left), ("R", ~left, ~face_left)):
        if not points.any():
            continue
        if not triangles.any():
            raise ValueError(f"Missing triangles on {part}.{side}")
        t = (np.cumsum(points, dtype=np.int64) - 1)[m.t[triangles]]
        output.append((f"{part}.{side}", Mesh(m.p[points], m.n[points], t), seen[points]))
    return output, {"vertexRuns": runs(left), "faceRuns": runs(face_left)}


def revision(source):
    result = sha256(source.encode())
    current = fingerprint()
    if source != current:
        result.update(current.encode())
    for path in sorted(Path(__file__).parent.glob("*.py")):
        if path.name in (
            "__init__.py",
            "backlight.py",
            "cover.py",
            "cover_specs.py",
            "details.py",
            "door_mirrors.py",
            "emblems.py",
            "inside_mirror.py",
            "measure.py",
            "pack.py",
            "registration.py",
            "rotor_specs.py",
            "rotors.py",
            "running_gear.py",
        ):
            result.update(path.name.encode() + path.read_bytes().replace(b"\r\n", b"\n"))
    return result.hexdigest()


def check_running_gear(tables, gear):
    readings = rolling(tables)
    for key, values in readings.items():
        axle = key[:-1]
        data = gear[axle]["rotor"]["recipe"]
        expected = dict(
            capOffset=CAMERA["cap"][0],
            section=225,
            loadedRadius=CAMERA["radius"],
            envelopeDiameter=676.4,
            discDiameter=RUNNING_GEAR["rotorDiameter"],
            discThickness=RUNNING_GEAR[axle + "Thickness"],
            hatOffset=RUNNING_GEAR["estimatedOffset"],
            lugCircle=RUNNING_GEAR["wheelCircle"],
        )
        if data["replacement"]["circle"] != RUNNING_GEAR["replacementCircle"] or any(
            not np.allclose(values[k], v, rtol=0, atol=1e-6) for k, v in expected.items()
        ):
            raise ValueError(f"Recheck rolling dimensions at {key}")
    return readings


def write(folder, out, rotors, covers):
    tables, source, step = sections(folder)
    if not saved_source(folder, source) or step != 9.0:
        raise ValueError("Use the five matching 9 mm sections from the current or archived source")
    extra, measurements = details()
    measurements["doorEmblem"] = badge_location(tables)
    measurements["doorMirrors"] = door_mirrors(tables, extra)
    for mat, mesh in stop_lamp().items():
        extra["highStop", mat] = mesh, np.full(len(mesh.p), 0.72)
    for mat, mesh in inside_mirror().items():
        extra["insideMirror", mat] = mesh, np.full(len(mesh.p), 0.79)
    measurements["insideMirror"] = dict(
        serviceReference="13524917", length_mm=MIRROR_LENGTH, pose="estimated"
    )
    traces = heater()
    extra["heater", "heaterTrace"] = traces, np.full(len(traces.p), 0.83)
    measurements["runningGear"] = install(tables, extra, rotors, covers)
    measurements["rolling"] = check_running_gear([*tables, extra], measurements["runningGear"])
    measurements["survey"] = survey(tables, extra)
    measurements["seating"] = seating(tables, extra)
    # The Canadian night photograph has a yellow highlight on the rear marker.
    # The US '97 daylight view and the red/clear 5978571/72 references agree.
    # Keep the original cut line and both materials independently recoverable.
    rear_marker = {"citrine": "carmine", "signal": "markerRed"}
    palette = (
        PALETTE
        | FINISHES
        | {
            "heaterTrace": [[0.16, 0.074, 0.043], 0.46, 0.55],
            "carmine": PALETTE["candy"],
            "markerRed": PALETTE["lampred"],
            "capBlack": [[0.012, 0.013, 0.015], 0.0, 0.35],
        }
    )
    measurements["rearMarkers"] = dict(left="5978571", right="5978572", sourceToDisplay=rear_marker)
    verification, entries, groups = [], [], []
    bounds = {}
    out = Path(out)
    out.parent.mkdir(exist_ok=True, parents=True)
    if out.exists():
        raise FileExistsError("Keep the previous pack. Choose a new destination.")
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "pack"
        stage.mkdir()
        geometry, normals = stage / "gp97.gz", stage / "gp97Normals.gz"
        with (
            gzip.GzipFile(str(geometry), "wb", compresslevel=5, mtime=0) as geo,
            gzip.GzipFile(str(normals), "wb", compresslevel=4, mtime=0) as norm,
        ):
            for k, table in [*enumerate(tables), ("detail", extra)]:
                for (part, mat), (m, seen) in sorted(table.items()):
                    if part == "wipers":
                        # Superseded by the two dimensioned blade alternatives. Keep the source in the NPZ.
                        continue
                    if (
                        m.p.dtype != "<f8"
                        or m.n.dtype != "<f8"
                        or m.n.shape != m.p.shape
                        or not np.isfinite(m.n).all()
                        or np.max(abs(np.linalg.norm(m.n, axis=1) - 1)) > 0.002
                        or not np.isfinite(seen).all()
                        or seen.shape != (len(m.p),)
                        or m.t.min() < 0
                        or m.t.max() >= len(m.p)
                    ):
                        raise ValueError(f"Invalid source for {k} / {part} / {mat}")
                    light = np.rint(np.clip(seen, 0, 1) * 255).astype("u1")
                    pieces, splits = partition(part, m, light)
                    finish = rear_marker.get(mat, mat) if part == "taillamp" else mat
                    groups.append(
                        dict(
                            section=k,
                            part=part,
                            mat=finish,
                            sourceMat=mat,
                            first=len(entries),
                            count=len(pieces),
                            p=digest(m.p),
                            n=digest(m.n),
                            t=digest(m.t.astype("<u4")),
                            ao=digest(light),
                            **splits,
                        )
                    )
                    for name, mesh, brightness in pieces:
                        # Merge every material and section in the authored hub frame.
                        # This small index is available before loading any binary data.
                        low, high = mesh.p.min(axis=0), mesh.p.max(axis=0)
                        if name in bounds:
                            low = np.minimum(low, bounds[name][:3])
                            high = np.maximum(high, bounds[name][3:])
                        bounds[name] = [*low.tolist(), *high.tolist()]
                        points, normal = scene_axes(mesh.p), scene_axes(mesh.n)
                        row, payload = encode_surface(points, mesh.t, brightness)
                        entries.append(dict(section=k, group=f"gp97|body|{name}", mat=finish, **row))
                        verification.append(
                            dict(
                                p=digest(points),
                                n=digest(normal),
                                t=digest(mesh.t.astype("<u4")),
                                ao=digest(brightness),
                            )
                        )
                        geo.write(payload)
                        norm.write(normal.tobytes())
            sizes = dict(bytes=geo.tell(), normalBytes=norm.tell())
        used = sorted({row["mat"] for row in entries})
        table = dict(
            schema=1,
            packId=PACK_ID,
            application=APPLICATION,
            status=STATUS,
            camera=CAMERA,
            referenceFrame=FRAME,
            source=source,
            revision=revision(source),
            step_mm=step,
            inspection=inspection(tables, extra, measurements["survey"]),
            diagram=side_diagram(tables),
            runningGear=RUNNING_GEAR,
            partBounds=bounds,
            entries=entries,
            palette={k: palette[k] for k in used},
            nativeSurfaces=native_summary(entries),
            **sizes,
            geometrySha256=sha256(geometry.read_bytes()).hexdigest(),
            normalSha256=sha256(normals.read_bytes()).hexdigest(),
        )
        table["tableSha256"] = table_digest(table)
        verify_table(table)
        proof = dict(
            revision=table["revision"],
            rows=verification,
            groups=groups,
            measurements=measurements,
            sections=[sha256((Path(folder) / f"section{k}.npz").read_bytes()).hexdigest() for k in range(5)],
        )
        for name, data in (("gp97.json", table), ("proof.json", proof)):
            (stage / name).write_text(json.dumps(data, allow_nan=False, indent=2) + "\n", encoding="utf8")
        stage.rename(out)
    print(table["revision"], table["nativeSurfaces"], "including the alternative service pair")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sections", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rotors", type=Path, required=True, help="Checked rotor study output")
    parser.add_argument("--covers", type=Path, required=True, help="Checked visual wheel-nut cover")
    args = parser.parse_args()
    write(args.sections, args.output, args.rotors, args.covers)
