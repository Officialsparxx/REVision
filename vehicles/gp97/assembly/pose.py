"""Static service alignment in X-left Y-aft Z-up. No suspension travel model.

Start on the unturned wheel centres of the saved sedan. Rotate outboard
hardware in the same frame as the bearing. Caster is the steering axis
in side view, not a third rotation applied to a straight-ahead spindle.
"""

from dataclasses import replace
from math import cos, radians, sin

import numpy as np

from tools.grand_prix_systems import ALIGNMENT

from ..datums import GROUND, TRACK, WB
from ..mesh import Mesh, unit
from ..review.source_check import require


def origin(axle, hand):
    require(hand in (1, -1) and axle in (0, 1), "Axle index and side")
    return np.array([hand * TRACK[axle] / 2, axle * WB, 0.0])


def rotation(axle, hand, fraction=1.0):
    """Act on a column vector. At the left wheel positive toe points towards −X."""
    camber = radians(hand * fraction * ALIGNMENT["camberDeg"][axle])
    yaw = radians(-hand * fraction * ALIGNMENT["totalToeDeg"][axle] / 2)
    c, s = cos(camber), sin(camber)
    a, b = cos(yaw), sin(yaw)
    return np.array([[a * c, -b, a * s], [b * c, a, b * s], [-s, 0.0, c]])


def installed(points, axle, hand, fraction=1.0):
    axis = origin(axle, hand)
    return (np.asarray(points) - axis) @ rotation(axle, hand, fraction).T + axis


def rigid(mesh, axle, hand, fraction=1.0):
    return Mesh(installed(mesh.p, axle, hand, fraction), mesh.n @ rotation(axle, hand, fraction).T, mesh.t)


def loaded(mesh, axle, hand, blend=55.0):
    """Retain each vertex of the original contact patch on its road plane.

    Keep the rigid horizontal motion and smoothly blend the vertical
    component over the lowest 55 mm of rubber. Apply the cofactor of
    that same map to the authored normals. No re-clipping or resampling.
    """
    rot = rotation(axle, hand)
    points = installed(mesh.p, axle, hand)
    z = mesh.p[:, 2]
    h = np.clip((z - GROUND) / blend, 0, 1)
    w = h * h * (3 - 2 * h)
    dz = points[:, 2] - z
    points[:, 2] = z + w * dz
    require(points[:, 2].min() >= GROUND - 1e-8, "Tire below road")
    require(np.array_equal(points[z == GROUND, 2], z[z == GROUND]), "Tire contact")
    # Before yaw, the (x,z) differential is [[c, s], [-w*s, d]].
    c, s = rot[2, 2], -rot[2, 0]
    d = 1 + w * (c - 1) + (6 / blend) * h * (1 - h) * dz
    det = c * d + w * s * s
    require(det.min() > 0.8, "Contact patch compression")
    nx, ny, nz = mesh.n.T
    a, b = rot[1, 1], -rot[0, 1]
    u, v = d * nx + w * s * nz, det * ny
    normals = unit(np.c_[a * u - b * v, b * u + a * v, -s * nx + c * nz])
    return Mesh(points, normals, mesh.t), float(det.min())


def apply(row):
    name = row.part
    if not name.startswith(("wheels.", "hub.")):
        return row, None
    axle = int(name.startswith(("wheels.rear.", "hub.rearStud.")))
    hand = 1 if name.endswith(".L") else -1
    require(name.endswith((".L", ".R")), "Unknown wheel side")
    proof = dict(part=name, material=row.material)
    if ".tire." in name:
        mesh, proof["minJacobian"] = loaded(row.mesh, axle, hand)
        if row.material == "tire":
            proof["inContact"] = int(np.count_nonzero(abs(mesh.p[:, 2] - GROUND) <= 1e-9))
            require(proof["inContact"] > 0, "Tire lost all road contact")
    else:
        mesh = rigid(row.mesh, axle, hand)
        center = origin(axle, hand)
        restore = (mesh.p - center) @ rotation(axle, hand) + center
        proof["residualMM"] = float(np.abs(restore - row.mesh.p).max())
        require(proof["residualMM"] < 1e-9, "Rigid corner changed")
    return replace(row, mesh=mesh), proof
