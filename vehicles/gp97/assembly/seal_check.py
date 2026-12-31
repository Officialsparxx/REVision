"""Explain the right output seal crossing without altering either shared part.

Use the mesh subcommand in the vehicle environment and the step subcommand
in the hardware environment. The second check measures the saved solid
against the *envelope* of the first check's journal stations, never treating
a faceted journal as measured hardware. All values are in mm.
"""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np

SEAL_STEP = "130c1f79751ed5ad62a3e8af2eafbdb3423327dda3c49f19116e32b3d7374841"


def ring(points):
    """Collapse duplicate CAD face boundaries, retaining distinct angular stations."""
    angle = np.arctan2(points[:, 1], points[:, 0])
    ordered = points[np.argsort(angle)]
    keep = np.linalg.norm(np.roll(ordered, 1, axis=0) - ordered, axis=1) > 1e-5
    return ordered[keep]


def clearance(seal, journal):
    """Signed margin of a set of vertices against a convex bore polygon."""
    along = np.roll(seal, -1, axis=0) - seal
    n = np.c_[along[:, 1], -along[:, 0]] / np.linalg.norm(along, axis=1)[:, None]
    reach = np.sum(seal * n, axis=1)
    if (reach - (n @ seal.T).max(axis=1)).min() < -1e-7:
        raise ValueError("Lip is not convex")
    gap = reach - (n @ journal.T).max(axis=1)
    return dict(
        stations=len(seal),
        apothemMinMM=reach.min(),
        minSignedMarginMM=gap.min(),
        crossedChordPlanes=int(np.count_nonzero(gap < 0)),
    )


def mesh(manifest):
    from .audit import coordinates, cross, read_groups
    from .power import INSTALLATION
    from .source import digest, require

    body, axle = "power.shaftSealL67", "axle.R"
    parts = read_groups(manifest, ["power", "shafts"], [body, axle])
    crossing = cross(parts[body], parts[axle])
    label = "Shared joint 192/1 · seal journal"
    require(crossing["labels"] == [["24202835 • output seal", label, 192]], "Unexpected seal contact")
    s = coordinates(parts[body], "24202835 • output seal").copy()
    j = coordinates(parts[axle], label).copy()
    for p in (s, j):
        p[:, 1:] -= np.array(INSTALLATION[1:])
    # The two shaft circles surrounding the entire seal must be adjacent.
    steps = np.unique(j[:, 0].round(4))
    start = max(steps[steps < s[:, 0].min()])
    end = min(steps[steps > s[:, 0].max()])
    require(not np.any((steps > start) & (steps < end)), "Additional shaft station under seal")
    section = j[(j[:, 0] > start - 0.0001) & (j[:, 0] < end + 0.0001)]
    rings = [ring(section[np.abs(section[:, 0] - x) < 0.0001, 1:]) for x in (start, end)]
    require(all(len(p) == 68 for p in rings), "Journal sampling")
    barrel = np.vstack(rings)
    require(abs(rings[0] - rings[1]).max() < 1e-5, "Journal taper")
    shaft = np.linalg.norm(barrel, axis=1)
    radii = np.linalg.norm(s[:, 1:], axis=1)
    lips = s[radii < radii.min() + 1e-5]
    cuts = []
    for x in np.unique(lips[:, 0].round(4)):
        loop = ring(lips[np.abs(lips[:, 0] - x) < 0.0001, 1:])
        cuts.append(dict(xMM=x, **clearance(loop, barrel)))
    require(
        len(cuts) == 3 and all(c["stations"] == 90 and -0.001 < c["minSignedMarginMM"] < 0 for c in cuts),
        "Expected a sub-micron chord crossing at each lip station",
    )
    return dict(
        schema=1,
        manifestSha256=digest(manifest),
        meshPairs=crossing,
        centerYZMM=list(INSTALLATION[1:]),
        sealXMM=[s[:, 0].min(), s[:, 0].max()],
        sealRMinMM=radii.min(),
        journalXMM=[start, end],
        journalRadiusRangeMM=[shaft.min(), shaft.max()],
        journalCentreErrorMM=max(np.linalg.norm(p.mean(axis=0)) for p in rings),
        cuts=cuts,
    )


def step(path, proof):
    from math import hypot

    from OCP.GeomAbs import GeomAbs_Cone, GeomAbs_Cylinder, GeomAbs_Plane

    from . import front_cad as cad

    cad.require(sha256(path.read_bytes()).hexdigest() == SEAL_STEP, "Verify seal source")
    inputs = json.loads(proof.read_bytes())
    seal = cad.one_solid(cad.load_step(path))
    profile = []
    for face in cad.elements(seal, cad.TopAbs_FACE):
        surface = cad.BRepAdaptor_Surface(cad.TopoDS.Face_s(face))
        kind = surface.GetType()
        if kind == GeomAbs_Plane:
            cad.require(abs(surface.Plane().Axis().Direction().Z()) > 0.999999, "Inclined plane")
            continue
        cad.require(kind in (GeomAbs_Cone, GeomAbs_Cylinder), "Nonlinear meridian")
        axis = (surface.Cone() if kind == GeomAbs_Cone else surface.Cylinder()).Axis()
        center = axis.Location()
        cad.require(
            abs(axis.Direction().Z()) > 0.999999 and hypot(center.X(), center.Y()) < 1e-7, "Eccentric seal"
        )
        for v in [surface.FirstVParameter(), surface.LastVParameter()]:
            q = surface.Value(surface.FirstUParameter(), v)
            profile.append((q.Z(), hypot(q.X(), q.Y())))
    lip = min(r for _, r in profile)
    height = max(z for z, _ in profile)
    x0, x1 = inputs["sealXMM"]
    cad.require(
        abs(x1 - x0 - height) < 1e-5 and abs(inputs["sealRMinMM"] - lip) < 1e-5, "STEP or occurrence differs"
    )
    stations = sorted({round(x1 - z, 4) for z, r in profile if abs(r - lip) < 1e-6})
    cad.require(stations == [c["xMM"] for c in inputs["cuts"]], "Installed lip positions")
    bound = max(inputs["journalRadiusRangeMM"])
    cad.require(0 < lip - bound < 0.011, "Recheck journal envelope")

    def common(r):
        overlap = cad.BRepAlgoAPI_Common(seal, cad.cylinder(0, 0, r, -1, height + 1))
        cad.require(overlap.IsDone(), "Failed common-volume check")
        return abs(cad.volume(overlap.Shape()))

    volume, control = common(bound), common(lip + 0.02)
    cad.require(volume < 1e-9 and control > 0.1, "Journal or positive control differs")
    return dict(
        schema=1,
        meshProofSha256=sha256(proof.read_bytes()).hexdigest(),
        stepSha256=SEAL_STEP,
        solidVolumeMM3=cad.volume(seal),
        lipXMM=stations,
        innerRadiusMM=lip,
        journalLimitRadiusMM=bound,
        radialLowerBoundMM=lip - bound,
        envelopeCommonMM3=volume,
        controlRadiusMM=lip + 0.02,
        controlCommonMM3=control,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(required=True, dest="kind")
    vehicle = modes.add_parser("mesh")
    vehicle.add_argument("manifest", type=Path)
    solid = modes.add_parser("step")
    solid.add_argument("seal", type=Path)
    solid.add_argument("proof", type=Path)
    for p in (vehicle, solid):
        p.add_argument("output", type=Path)
    args = parser.parse_args()
    result = mesh(args.manifest) if args.kind == "mesh" else step(args.seal, args.proof)
    data = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
    with args.output.open("x", encoding="utf8", newline="\n") as f:
        f.write(data + "\n")
    print(result)


if __name__ == "__main__":
    main()
