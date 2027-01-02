"""Cabin reference frames and a bridge to existing REVision trim tooling.

W / L / H codes refer to the earlier GM sheet, not to an observed 2002 car.
The vehicle X axis points left. A field named station on the old sheet is a
longitudinal coordinate. Never treat one as a direct coordinate on the other.
"""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from vehicles.common.mesh import Mesh, shaded
from vehicles.gp97.assembly.craft import Piece, X, Y, Z

from .canopy import sections
from .design import HERE, INCH, read

C = {item["id"]: item["value"] for item in read(HERE / "cabin.json")["dimensions"]}
# The four material codes originate in the shared Grand Prix sewing routine.
FINISH = {"gpWelt": "welt", "gpThread": "thread", "gpInsert": "insert", "gpStitch": "stitch"}


def references():
    """Earlier reference marks for comparison only. No inferred screw, side or bolt circle."""
    zero = C["axle99"] - C["wb99"]
    return {
        "frontHubGrid": zero,
        "metricSeat": C["sg99"] - zero,
        "inchSeat": C["sg99In"] * INCH - zero,
        "frontBoltStation": C["seatStation"] - zero,
        "rearRailStation": C["panStation"] - zero,
        "earlierSpacing": C["panStation"] - C["seatStation"],
        "gridRise": C["panLevel"] - C["seatLevel"],
        "curbRise": C["panCurb"] - C["seatCurb"],
        "loadedRise": C["panLoaded"] - C["seatLoaded"],
        "hostTransform": None,
    }


@lru_cache(maxsize=1)
def crown():
    return sections()[0]


def lining(x, y):
    """Estimate the inner roof at this lateral offset and station."""
    top = crown()
    if abs(x) >= top[:, -1, 0].min():
        raise ValueError("Interior lining comparison is outside the crown")
    profile = np.array([[np.interp(abs(x), p[:, 0], p[:, j]) for j in (1, 2)] for p in top])
    if np.any(np.diff(profile[:, 0]) <= 0) or not profile[0, 0] <= y <= profile[-1, 0]:
        raise ValueError("Check the roof station")
    return np.interp(y, *profile.T) - C["headSkin"]


@lru_cache(maxsize=2)
def seating(rear=False):
    """Estimate one seating reference from the actual roof and the headroom definition.

    The line intersects a *provisional* liner, not an observed interior. This
    construction must not subsequently be scored as independent evidence.
    """
    x = C["seatX"] - (21 if rear else 0)
    y = C["seatStart"] + (C["couple99"] if rear else 0)
    angle = np.deg2rad(C["headAngle"])
    reach = C["rearHead" if rear else "frontHead"] - C["headExtra"]
    z = lining(x, y + reach * np.sin(angle)) - reach * np.cos(angle)
    return np.array([x, y, z])


def steering():
    """Provisional height and grip. L11 references a tangent plane, not the torus center."""
    angle = np.deg2rad(C["tilt99"])
    normal = np.cos(angle) * Y + np.sin(angle) * Z
    up = np.cross(normal, -X)
    grip = C["gripIn"] * INCH / (2 * np.pi)
    x, y, _ = seating()
    reach = y - C["heel99"] + C["reach99"] - grip * normal[1]
    return np.array([x, reach, C["wheelZ"]]), -X, up, normal, C["steer99"] / 2 - grip, grip


@dataclass
class TrimMesh(Mesh):
    """Keep authored triangle or quad arrays and patch labels before GLB conversion."""

    faces: np.ndarray
    labels: list

    def mirrored(self):
        # Keep corner zero so reflections retain the selected diagonal of every quad.
        reverse = [0, 3, 2, 1] if self.faces.shape[1] == 4 else [0, 2, 1]
        return trim_mesh(self.p * [-1, 1, 1], self.faces[:, reverse], self.labels)


def triangles(faces):
    if faces.shape[1] == 3:
        return faces
    if faces.shape[1] != 4:
        raise ValueError("Expected triangles or quads")
    return faces[:, [[0, 1, 2], [0, 2, 3]]].reshape(-1, 3)


def trim_mesh(p, faces, labels):
    t = triangles(faces)
    mesh = shaded(Mesh(p, None, t))
    return TrimMesh(p, mesh.n, t, faces, labels)


def piece(label):
    """Use the Grand Prix loft and the Riviera control face at their native resolution."""
    return Piece(label, "cabin", "2002 Camaro visual estimate", (0, 0, 0), ("vehicles/fbody/cabin.json",))


def emit(part, key):
    """One output per finish and original face type. Preserve patch order inside each."""
    result = {}
    for batch, labels in part.batches(key):
        p, faces = batch.mesh.p, batch.mesh.t
        arity = "quads" if faces.shape[1] == 4 else "triangles"
        name = ".".join([key, arity, FINISH.get(batch.material, batch.material)])
        if name in result:
            raise ValueError(f"Repeated surface {name}")
        result[name] = trim_mesh(p, faces, labels)
    return result
