"""Re-measure both sides of the mounted native wheel and hub batches.

Compute the spindle from brake planes. Do not apply an inverse of the
placement matrix to recover the preferred angles.
"""

from dataclasses import replace

import numpy as np

from tools.grand_prix_systems import ALIGNMENT

from ..datums import GROUND
from ..mesh import Mesh
from ..review.source_check import require
from . import front
from .pose import origin
from .source import collect


def measured_basis(disc, hand):
    """Determine the outboard axis from concentric brake faces, independently of placement."""
    tri = disc.p[disc.t]
    a, b, c = tri.transpose(1, 0, 2)
    faces = np.cross(b - a, c - a)
    axis = faces[(hand * faces[:, 0] > 0) & (np.linalg.norm(faces[:, 1:], axis=1) < abs(faces[:, 0]) * 0.04)]
    require(len(axis) > 100, "Rotor faces")
    unit_axes = axis / np.linalg.norm(axis, axis=1, keepdims=True)
    normal = np.median(unit_axes, axis=0)
    normal /= np.linalg.norm(normal)
    outward = hand * normal
    yaw = np.arctan2(outward[1], outward[0])
    camber = np.degrees(np.arcsin(-normal[2]))
    toe = -2 * hand * np.degrees(yaw)
    along = np.array([-np.sin(yaw), np.cos(yaw), 0])
    basis = np.stack([outward, along, np.cross(outward, along)], axis=1)
    return basis, float(camber), float(toe)


def measure(rows, contacts):
    results = {}
    for i, axle in enumerate(("front", "rear")):
        for side, hand in (("L", 1), ("R", -1)):
            center = origin(i, hand)
            prefix = f"wheels.{axle}."
            selected = [
                r
                for r in rows
                if r.part.endswith("." + side)
                and (
                    r.part.startswith(prefix)
                    or (r.part.startswith("hub.") and i == int(r.part.startswith("hub.rearStud.")))
                )
            ]
            rotor = collect(selected, prefix + "brakes." + side)
            basis, camber, toe = measured_basis(rotor, hand)
            require(abs(ALIGNMENT["camberDeg"][i] - camber) < 1e-7, "Rotor camber")
            require(abs(ALIGNMENT["totalToeDeg"][i] - toe) < 1e-7, "Rotor toe")
            neutral = []
            for row in selected:
                m = row.mesh
                p = (m.p - center) @ basis + center
                neutral.append(replace(row, mesh=Mesh(p, m.n @ basis, m.t)))
            disc = collect(neutral, prefix + "brakes." + side)
            rel = disc.p - center
            radii = np.linalg.norm(rel[:, 1:], axis=1)
            require(abs(radii.max() - 139.0) < 1e-8, "Rotor radius")
            require(abs((rel[:, 0] * hand).max() - 52.0) < 1e-8, "Wheel seat")
            tire = collect(selected, prefix + "tire." + side, ("tire",))
            count = np.count_nonzero(abs(tire.p[:, 2] - GROUND) < 1e-8)
            require(count > 0 and abs(tire.p[:, 2].min() - GROUND) < 1e-8, "Road contact")
            report = dict(
                center=center.tolist(),
                outboard=(hand * basis[:, 0]).tolist(),
                toePerSideDeg=toe / 2,
                camberDeg=camber,
                rotorRadius=radii.max(),
                contactCount=int(count),
            )
            if i == 0:
                report["hub"] = front.measurements(
                    neutral, side, hand, contacts[side]["reprofiledCapVertices"]
                )
            results[axle + side] = report
    return results
