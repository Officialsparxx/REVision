"""Independent source-to-package comparison. No regeneration of the body or side maps."""

import argparse
import gzip
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

import numpy as np

from tools.grand_prix import PAIRED, verify_table

from ..datums import TRACK, WB
from ..mesh import Mesh
from ..pack import sections
from .pack import revision
from .reference import matches_revision, saved_source


def require(ok, label):
    if not ok:
        raise ValueError("Grand Prix source check failed: " + label)


def same(a, b, label):
    # Include the sign bit of zero in comparisons of stored doubles.
    require(a.shape == b.shape and a.dtype == b.dtype and a.tobytes() == b.tobytes(), label)


def decode(geometry, normals, row):
    """Decode one native row without using the side runs or proof digests."""
    n, t = row["n"], row["t"]
    data = np.frombuffer(geometry.read(n * 24), "u1").reshape(24, n).T.copy().view("<u4")
    xyz = np.cumsum(data, axis=0, dtype="<u4").view("<f8")
    delta = np.frombuffer(geometry.read(t * 12), "<u4").reshape(t, 3)
    triangles = np.cumsum(delta, axis=0, dtype="<u4").astype(np.int64)
    light = np.frombuffer(geometry.read(n), "u1")
    require(geometry.read(-n % 4) == bytes(-n % 4), "visibility padding")
    axes = np.frombuffer(normals.read(n * 24), "<f8").reshape(n, 3)
    require(triangles.max() < n and np.all(np.isfinite(xyz)), "surface data")

    def undo(points):
        return np.c_[points[:, 0], -points[:, 2], points[:, 1]]

    return undo(xyz), undo(axes), triangles, light


def cad_check(cad, name, p, n, t):
    """Independently place the checked local-frame tessellations on each side."""
    _, axle, part, side = name.split(".")
    key = axle if part == "brakes" else "cover"
    raw = (cad / (key + ".bin")).read_bytes()
    check = json.loads((cad / (key + ".json")).read_text())
    require(sha256(raw).hexdigest() == check["meshSha256"], "CAD surface")
    require(sha256((cad / check["step"]).read_bytes()).hexdigest() == check["stepSha256"], "CAD solid")
    size = check["vertices"]
    points, axes = np.frombuffer(raw, "<f8", 6 * size).reshape(2, -1, 3)
    faces = np.frombuffer(raw, "<u4", offset=48 * size).reshape(-1, 3).astype(np.int64)
    i = int(axle == "rear")
    sign = 1 if side == "L" else -1
    offsets = [[52, 0, 0]]
    if part == "covers":
        offsets = [[59, 57.5 * np.sin(a), 57.5 * np.cos(a)] for a in np.arange(5) * 2 * np.pi / 5]
        require(np.isclose(np.ptp(points[:, 2]), 29, atol=1e-7, rtol=0), "Cover depth")
        flats = points[(points[:, 2] > 17.1) & (points[:, 2] < 28.9), 1]
        require(np.isclose(np.ptp(flats), 19, atol=1e-7, rtol=0), "Cover hex")
    require(len(p) == len(offsets) * size and len(t) == len(offsets) * len(faces), name + " instances")
    for j, delta in enumerate(offsets):
        global_points = points[:, [2, 0, 1]] + delta + [TRACK[i] / 2, WB * i, 0]
        same(p[j * size : (j + 1) * size], global_points * [sign, 1, 1], name + " points")
        same(n[j * size : (j + 1) * size], axes[:, [2, 0, 1]] * [sign, 1, 1], name + " axes")
        same(t[j * len(faces) : (j + 1) * len(faces)], faces[:, ::sign] + j * size, name + " faces")


def keep_mirrors(mesh, seen, counts):
    """Compare against the source ordering independently of the component search."""
    mount_ids, pods = [], {}
    for sign, side in [(1, "L"), (-1, "R")]:
        vertex = np.flatnonzero(mesh.p[:, 0] * sign > 0)
        # Original section 1 ends each side with the 9,600 vertex implicit housing.
        require(len(vertex) == 12014, "original mirror layout")
        mount_ids.extend(vertex[:-9600])
        shell = vertex[-9600:]
        keep = shell[mesh.p[shell, 1] < 846]
        lookup = np.full(len(mesh.p), -1, dtype=np.int64)
        lookup[keep] = np.arange(len(keep))
        t = lookup[mesh.t]
        t = t[np.all(t >= 0, axis=1)]
        if sign < 0:
            # The clipped cup is built once on the left. The right side
            # reverses the corner order again when positioned.
            require(len(t) == len(pods["mirror.L"].t), "mirrored front")
        pods["mirror." + side] = Mesh(mesh.p[keep], mesh.n[keep], t)
        counts["retainedVertices"] += len(keep)
        counts["retainedTriangles"] += len(t)
        counts["supersededVertices"] += len(shell) - len(keep)
        counts["supersededTriangles"] += 19228 - len(t)
    ids = np.sort(mount_ids)
    lookup = np.full(len(mesh.p), -1, dtype=np.int64)
    lookup[ids] = np.arange(len(ids))
    t = lookup[mesh.t]
    t = t[np.all(t >= 0, axis=1)]
    require(len(t) + 2 * 19228 == len(mesh.t), "outside mirror mount faces")
    return (Mesh(mesh.p[ids], mesh.n[ids], t), seen[ids]), pods


def check_mirror(original, piece, mat, p, n, t):
    if mat == "paint":
        front = original.pop(piece)
        same(p[: len(front.p)], front.p, piece + " pod")
        same(n[: len(front.n)], front.n, piece + " shading")
        same(t[: len(front.t)], front.t, piece + " topology")
        edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        ids = edges[:, 0] * len(p) + edges[:, 1]
        reverse = edges[:, 1] * len(p) + edges[:, 0]
        require(len(np.unique(ids)) == len(ids) and np.all(np.isin(ids, reverse)), piece + " rim edges")
    if mat == "mirrorGlass":
        right = piece.endswith(".R")
        require(
            np.allclose(
                np.ptp(p[:, [0, 2]], axis=0), [184.15 if right else 171.45, 123.825], rtol=0, atol=1e-8
            ),
            piece + " replacement span",
        )
        if right:
            radii = p - [-952, 879.5 - 1270, 679.5]
            require(np.allclose(radii, 1270 * n, rtol=0, atol=1e-8), "passenger spherical surface")
        else:
            require(np.ptp(p[:, 1]) < 1e-8 and np.all(n[:, 1] == 1), "driver plane")


def original_check(source, piece, mat, p, n, t, light, counts):
    mesh, seen = source
    name = piece[:-2] if piece.endswith((".L", ".R")) else piece
    if name in PAIRED:
        sign = 1 if piece.endswith(".L") else -1
        mask = mesh.p[:, 0] * sign > 0
        vertices = np.flatnonzero(mask)
        faces = mesh.t[mask[mesh.t[:, 0]]]
    else:
        vertices = np.arange(len(mesh.p))
        faces = mesh.t
    if name.endswith(".wheel") and mat == "gloss":
        # Retain 18 of 33 profile rings per pocket, through the original 14.5 mm inner radius.
        keep = vertices.reshape(5, 33, 31)[:, :18].ravel()
        old = len(faces)
        faces = faces[np.isin(faces, keep).all(1)]
        counts["supersededVertices"] += len(vertices) - len(keep)
        counts["supersededTriangles"] += old - len(faces)
        vertices = keep
    expected_p = mesh.p[vertices]
    expected_n = mesh.n[vertices]
    if name.endswith(".wheel"):
        same(p[:, 1:], expected_p[:, 1:], piece + " wheel profile")
        moved = p[:, 0] != expected_p[:, 0]
        require(np.all(np.abs(p[moved, 0]) > np.abs(expected_p[moved, 0])), piece + " returns")
        same(n[~moved], expected_n[~moved], piece + " retained normals")
        counts["wheelReturnVertices"] += int(moved.sum())
    else:
        if name.endswith(".tire"):
            expected_n = -expected_n
            faces = faces[:, ::-1]
            counts["tireVerticesReoriented"] += len(p)
        else:
            counts["unchangedBatches"] += 1
        same(p, expected_p, piece + " coordinates")
        same(n, expected_n, piece + " normals")
        same(light, np.rint(np.clip(seen[vertices], 0, 1) * 255).astype("u1"), piece + " shading")
    same(vertices[t], faces, piece + " topology")
    counts["retainedVertices"] += len(p)
    counts["retainedTriangles"] += len(t)


def check(folder, package, cad, covers):
    tables, source, step = sections(folder)
    table = json.loads((package / "gp97.json").read_text(encoding="utf8"))
    verify_table(table)
    proof = json.loads((package / "proof.json").read_text(encoding="utf8"))
    require(step == 9 and source == table["source"] and saved_source(folder, source), "reference revision")
    require(table["revision"] == proof["revision"] and matches_revision(table, revision(source)), "detail revision")
    counts = Counter()
    pending, pods = {}, {}
    for k, saved in enumerate(tables):
        raw = (folder / f"section{k}.npz").read_bytes()
        require(proof["sections"][k] == sha256(raw).hexdigest(), f"original section {k}")
        for (name, mat), (mesh, seen) in saved.items():
            counts["originalVertices"] += len(mesh.p)
            counts["originalTriangles"] += len(mesh.t)
            if name == "wipers" or name.endswith(".brakes") or (name, mat) == ("mirror", "chrome"):
                counts["supersededVertices"] += len(mesh.p)
                counts["supersededTriangles"] += len(mesh.t)
                continue
            if (name, mat) == ("mirror", "paint"):
                (mesh, seen), pods = keep_mirrors(mesh, seen, counts)
            parts = [name]
            if name in PAIRED:
                parts = [
                    name + suffix
                    for sign, suffix in ((1, ".L"), (-1, ".R"))
                    if (mesh.p[:, 0] * sign > 0).any()
                ]
            for piece in parts:
                pending[k, piece, mat] = mesh, seen

    with gzip.open(package / "gp97.gz") as g, gzip.open(package / "gp97Normals.gz") as normals:
        for row in table["entries"]:
            piece = row["group"].split("|")[-1]
            p, n, t, light = decode(g, normals, row)
            a, b, c = p[t].transpose(1, 0, 2)
            area = np.cross(b - a, c - a)
            require(np.all(np.einsum("ij,ij->i", area, n[t].sum(1)) > 0), piece + " triangle orientation")
            if row["section"] == "detail":
                counts["detailBatches"] += 1
                if piece in {"mirror.L", "mirror.R"}:
                    check_mirror(pods, piece, row["mat"], p, n, t)
                if ".brakes." in piece:
                    cad_check(cad, piece, p, n, t)
                    counts["rotors"] += 1
                if ".covers." in piece:
                    cad_check(covers, piece, p, n, t)
                    counts["wheelNutCovers"] += 5
                continue
            mat = row["mat"]
            if piece.startswith("taillamp."):
                require(mat not in {"citrine", "signal"}, "amber rear marker")
                if mat in {"carmine", "markerRed"}:
                    mat = {"carmine": "citrine", "markerRed": "signal"}[mat]
                    counts["rearMarkerFinishChanges"] += 1
            original_check(pending.pop((row["section"], piece, mat)), piece, mat, p, n, t, light, counts)
        require(not g.read(1) and not normals.read(1), "unaccounted bytes")
    require(not pending and not pods and counts["rotors"] == 4, "unaccounted components")
    require(counts["rearMarkerFinishChanges"] == 4, "rear marker finishes")
    require(counts["wheelNutCovers"] == 20, "wheel-nut covers")
    for key in ("Vertices", "Triangles"):
        require(counts["original" + key] == counts["retained" + key] + counts["superseded" + key], key)
    print(json.dumps(counts, indent=2))
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sections", type=Path)
    parser.add_argument("package", type=Path)
    parser.add_argument("cad", type=Path)
    parser.add_argument("--covers", type=Path, required=True)
    args = parser.parse_args()
    check(args.sections, args.package, args.cad, args.covers)
