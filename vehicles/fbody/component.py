"""Lossless, path-free component exchange for isolated F-body references.

Use the LS1 kernel and its independent STEP checks, then the Grand Prix
double-precision tessellator. Keep OCP optional for loading reviewed meshes.
"""

import json
import math
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from .design import HERE, LS1, ROOT, read


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def sources(*local):
    """Bind a component, its evidence, the solid kernel and its mesh exchange to review."""
    paths = [HERE / name for name in (*local, "component.py", "design.py", "camaro.json", "export.py")]
    paths += [ROOT / name for name in (
        "hardware/verify.py", "hardware/build.py", "vehicles/common/mesh.py", "vehicles/common/kit.py",
        "vehicles/gp97/review/rotors.py", "engines/ls1/cad.py", "engines/ls1/casting/exchange.py",
        "engines/ls1/casting/kernel.py", "engines/ls1/casting/measure.py",
    )]
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for p in paths}


def kernel():
    """Only the separate CAD worker requires the pinned Open CASCADE binding."""
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools
    from OCP.gp import gp_Pnt
    from OCP.TopAbs import TopAbs_IN, TopAbs_OUT

    # The LS1 analysis modules also run as command-line scripts. Scope the
    # original script search path to their import and leave their files alone.
    search = sys.path[:]
    try:
        sys.path.insert(0, str(LS1))
        import cad
        from casting import exchange, kernel as k, measure

        from vehicles.gp97.review import rotors as gp
    finally:
        sys.path[:] = search
    if Path(cad.__file__).resolve() != LS1 / "cad.py" or Path(k.__file__).resolve() != LS1 / "casting/kernel.py":
        raise RuntimeError("Unexpected CAD module in the current process")
    return SimpleNamespace(
        cad=cad, k=k, exchange=exchange, measure=measure, gp=gp,
        point=gp_Pnt, inside=TopAbs_IN, outside=TopAbs_OUT, classify=BRepClass3d_SolidClassifier,
        native=BRepTools, triangulate=BRepMesh_IncrementalMesh,
    )


def inspect(api, shape, bounds, holes=(), lands=(), samples=()):
    """Measure the actual B-rep envelope and the cylinders defining each opening."""
    body = api.exchange.single(shape)
    volume = api.measure.volume(body)
    api.cad.require(math.isfinite(volume) and volume > 0, "Non-positive volume")
    measured = api.k.bounds(body)
    error = max(abs(a - b) for a, b in zip(measured, bounds, strict=True))
    api.cad.require(error < api.cad.EPS_MM, f"Envelope or unit drift by {error} mm")
    n, cylinders, _ = api.measure.surface_index(body)
    probe = api.classify(body)
    results = []
    for center, radius in holes:
        key = api.measure.Bore("Through bore", center, api.k.Z, radius)
        error = max(error, api.measure.check_opening(cylinders, key))
        for h in (bounds[2] + 0.0005, center[2], bounds[5] - 0.0005):
            probe.Perform(api.point(*center[:2], h), 1e-7)
            api.cad.require(probe.State() == api.outside, "Blocked centerline")
        results.append([*center[:2], radius * 2])
    surfaces = []
    for center, direction, radius in lands:
        key = api.measure.Bore("Cylindrical surface", center, direction, radius)
        error = max(error, api.measure.check_opening(cylinders, key))
        surfaces.append(dict(point=list(center), axis=list(direction), diameter=2 * radius))
    for point, material in samples:
        probe.Perform(api.point(*point), 1e-7)
        expected = api.inside if material else api.outside
        api.cad.require(probe.State() == expected, f"Unexpected solid at {point}, material expected {material}")
    return dict(boundsMM=measured, volumeMM3=volume, faces=n, holes=results, lands=surfaces,
                maxNumericErrorMM=error, sampled=len(samples))


def save_one(api, folder, key, solid, expected):
    """Verify the native file and a separate STEP import before producing display data."""
    model = api.exchange.single(solid)
    brep, step = (folder / (key + suffix) for suffix in (".brep", ".step"))
    api.cad.require(api.native.Write_s(model, str(brep)), "Failed to save " + key)
    same = api.exchange.read_native(brep)

    def check(item):
        return inspect(api, item, **expected)

    report = api.cad.round_trip(step, model, check, description="F-body estimated reference")
    report["nativeReadback"] = check(same)
    for version in ("nativeReadback", "reopened"):
        report[version + "Error"] = api.exchange.compare(key, report["native"], report[version])
    # Retain the STEP solid and every kernel vertex. Seed at a finer angular
    # tolerance than the disc routine for the small radii of bushings and eyes.
    restored = api.cad.load_step(step)
    triangulation = api.triangulate(restored, 0.009, False, 0.032, False)
    api.cad.require(triangulation.IsDone(), "Component triangulation failed")
    mesh = api.gp.tessellate(restored, folder / (key + ".bin"))
    return dict(**report, **mesh, brepSha256=digest(brep), stepSha256=digest(step))


def save(out, group, metadata, construct):
    """No completed master is replaced on failure, timeout or source change."""
    if out.exists():
        raise FileExistsError("Use a fresh component directory")
    meta = metadata(group)
    api = kernel()
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "components"
        stage.mkdir()
        masters = {}
        for name, solid, check in construct(api, group):
            if name in masters or not name.isalpha():
                raise ValueError("Check CAD master name")
            masters[name] = save_one(api, stage, name, solid, check)
        if set(masters) != {u["part"] for u in meta["layout"]}:
            raise ValueError("CAD master usage changed")
        if meta != metadata(group):
            raise ValueError("Sources changed during export")
        data = dict(metadata=meta, masters=masters)
        (stage / "components.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf8")
        stage.rename(out)
    return {name: info["triangles"] for name, info in masters.items()}


def mesh(folder, key, data):
    """Re-read the saved arrays in their native basis. Never smooth or weld them."""
    import numpy as np

    from vehicles.common.mesh import Mesh

    for ext, field in ((".brep", "brepSha256"), (".step", "stepSha256"), (".bin", "meshSha256")):
        if digest(folder / (key + ext)) != data[field]:
            raise ValueError(f"{key}{ext} changed")
    raw = (folder / (key + ".bin")).read_bytes()
    n, count = data["vertices"], data["triangles"]
    if n <= 0 or count <= 0 or len(raw) != 48 * n + 12 * count:
        raise ValueError(f"Invalid mesh lengths for {key}")
    p, normal = np.frombuffer(raw, "<f8", 6 * n).reshape(2, n, 3)
    t = np.frombuffer(raw, "<u4", 3 * count, 48 * n).reshape(-1, 3)
    if t.max() >= n:
        raise ValueError("Mesh index out of range")
    a, b, c = p[t].transpose(1, 0, 2)
    v = np.einsum("ij,ij->", a, np.cross(b - a, c - a)) / 6
    error = v / data["reopened"]["volumeMM3"] - 1
    if not np.isfinite(error) or abs(error) > 0.0002:
        raise ValueError(f"{key} relative mesh volume change {error}")
    return Mesh(p, normal, t), float(error)


def basis(pose):
    """Rows are the three native unit axes in the local drawing. No reflection or scale."""
    import numpy as np

    if "basis" in pose:
        if "down" in pose:
            raise ValueError("Ambiguous component pose")
        rot = np.asarray(pose["basis"], dtype=float)
        if (rot.shape != (3, 3) or not np.allclose(rot @ rot.T, np.eye(3), rtol=0, atol=1e-12)
                or np.linalg.det(rot) <= 0):
            raise ValueError("Expected a proper rigid rotation")
        return rot
    return np.diag([1., -1., -1.] if pose["down"] else [1., 1., 1.])


def assemble(folder, meta):
    """Place only the component's masters within their local uninstalled drawing."""
    import numpy as np

    from vehicles.common.mesh import Mesh

    file = folder / "components.json"
    source = digest(file)
    info = read(file)
    used = {u["part"] for u in meta["layout"]}
    if info["metadata"] != meta or set(info["masters"]) != used:
        raise ValueError("Recheck saved component source and master identities")
    masters, errors, parts = {}, {}, {}
    for k, v in info["masters"].items():
        masters[k], errors[k] = mesh(folder, k, v)
    for pose in meta["layout"]:
        m = masters[pose["part"]]
        rot = basis(pose)
        translation = np.asarray(pose["xyz_mm"], dtype=float)
        if translation.shape != (3,) or not np.isfinite(translation).all():
            raise ValueError("Invalid component offset")
        name = pose["name"] + "." + pose["finish"]
        if name in parts:
            raise ValueError("Duplicate component name")
        parts[name] = Mesh(m.p @ rot + translation, m.n @ rot, m.t)
    if source != digest(file):
        raise ValueError("Component report changed during inspection")
    return parts, dict(**meta, reportSha256=source, relativeMeshVolumeChange=errors)
