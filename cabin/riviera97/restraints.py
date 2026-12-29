"""Visible belt trim. Dimensions are estimates for rendering only.

These are the visible surfaces around the original guide and stalk datums.
No anchors, locking mechanism, safety clearances or restraint paths are defined.
"""

import numpy as np

from .details import panel_grid
from .surfaces import Face, rounded, unit


def buckle(centre, right, up, normal):
    """Moulded case with a recessed release and separate plate opening."""
    face = Face(centre, right, up, normal)
    outer = rounded(0, 0, 34, 61, 7.6)
    inner = rounded(0, 0, 31.6, 58.6, 6.4)
    case = [
        (-44.5, rounded(0, 0, 26, 46, 10.0)),
        (-43.0, rounded(0, 0, 29, 52, 10.5)),
        (-39.5, rounded(0, 0, 31, 56, 9.5)),
        (-30.0, rounded(0, 0, 33, 59, 8.4)),
        (26.9, outer),
        (27.4, inner),
        (28.0, inner),
        (28.5, outer),
        (41.5, outer),
        (43.1, rounded(0, 0, 33.3, 60.3, 7.1)),
        (44.2, rounded(0, 0, 32.2, 59.2, 6.7)),
        (44.5, inner),
    ]
    face.loft("Buckle case", "welt", case)
    face.flat("Buckle base", "welt", case[0][1], -44.5, reverse=True)
    release = rounded(0, -6.4, 27.65, 39.9, 4.85)
    opening = rounded(0, 20.86, 26.2, 8.63, 2.37)
    face.flat("Buckle lip", "welt", inner, 44.5, holes=[release, opening])
    for ring, y, w, h, r, depth in (
        (release, -6.4, 26.5, 38.95, 4.25, 35.4),
        (opening, 20.86, 23.0, 5.1, 1.71, 29.9),
    ):
        throat = rounded(0, y, w, h, r)
        face.loft("Buckle reveal", "leather", [(44.5, ring), (42.9, throat)])
        face.loft("Buckle throat", "blackout", [(42.9, throat), (depth, throat)])
        face.flat("Buckle shadow", "blackout", throat, depth)
    face.key("Belt release", "red", 0, -6.4, 25.5, 38.1, 4.01, 35.20, 47.6, 2.39)
    # The top of the button rolls toward the palm.
    for s in face.surfaces:
        if s.name == "Belt release":
            xy = (s.points - centre) @ np.stack([right, up]).T
            crown = 1.03 * (1 - (xy[:, 0] / 13.0) ** 2) - 1.28 * ((xy[:, 1] + 5.9) / 19.1) ** 2
            s.points += crown[:, None] * normal
    return face.surfaces


def into_trim(points, faces, ring_size, drop=92.0):
    """Continue the last few exposed centimetres into the rear seat joint.

    Preserve the original ring order and face winding on each side. Both the
    edging and the panel follow the same gradual bend towards the rear cushion.
    """
    points = points.reshape(-1, ring_size, 3)
    if len(faces) != (len(points) - 1) * ring_size:
        raise ValueError("Expected uncapped webbing rings")
    side = np.sign(points[-1, 0, 0])
    # Follow the turned top of the bolster before entering the parcel shelf.
    # The same offsets apply to the webbing and both selvedges.
    index = np.arange(len(points))
    lift = np.interp(index, [0,1,2,3,5,7,9,11,13,16,18],
                     [-31.0,-11.0,-3.0,3.5,8.2,11.7,12.3,10.6,7.3,2.,0.])
    points = points + lift[:,None,None]*np.array([0.,-.562,.827])
    t = np.linspace(0, 1, 11)[1:, None]
    dz = drop * t
    path = np.hstack([side * dz * (0.129 - 0.069 * t), dz * (-0.344 + 0.107 * t), -dz])
    extension = points[-1] + path[:, None]
    quads = faces[-ring_size:] + np.arange(1, len(t)+1)[:, None, None] * ring_size
    return np.vstack([points, extension]).reshape(-1, 3), np.vstack([faces, *quads])


def _pierced(face, name, material, outline, aperture, half_depth):
    """A stamped strip or guide, including the inside of the opening."""
    face.loft(name, material, [(-half_depth, outline), (half_depth, outline)])
    face.loft(name, material, [(half_depth, aperture), (-half_depth, aperture)])
    for s in [-1, 1]:
        face.flat(name, material, outline, s * half_depth, [aperture], reverse=s < 0)


def slide(webbing, rear=False):
    """Place an unlatched plate through a section of the actual ribbon."""
    rings = webbing.reshape(-1, 16, 3)
    centres = rings.mean(1)
    i = np.argmin(np.abs(centres[:, 2] - (814 if rear else 427)))
    centre = centres[i]
    side = np.sign(centre[0])
    right = unit(rings[i, 0] - rings[i, 8])
    if rear:
        # Local +z through the opening follows the belt. The darker guide
        # sits on the exposed side of the rear quarter webbing.
        if right[0] < 0:
            right = -right
    elif side * right[1] < 0:
        right = -right
    outward = unit(np.cross(right, centres[i-1] - centres[i+1]))
    up = np.cross(outward, right)
    guide = Face(centre, right, -outward, up)
    material = "rimDark" if rear else "plate"
    _pierced(guide, "Belt slide", material, rounded(0, 0, 58, 13.6, 5.81),
             rounded(0, 0, 49.8, 5.5, 2.59), 5.64)
    face = Face(centre, right, up, outward, guide.surfaces)
    if rear:
        start = centre + right*side*25.7 - outward*4.35
        face.surfaces.extend(cord(start, side))
        face.key("Rear comfort guide", "rimDark", 0, -0.36, 59, 22.33, 6.8, 4.55, 10.4, 2.61)
        face.key("Comfort guide ridge", "graphite", 0, -0.8, 52, 14.42, 6.81, 10.0, 11.1, 0.48)
    else:
        face.key("Plate heel", "plate", 0, -4.1, 53.9, 11.77, 4.47, 4.6, 8.1, 1.22)
        # Mirror the tongue about the lateral datum. The end points forward.
        tip = face.offset(-side * 18.1, -7.7, 6.68, -side * 24.0)
        _pierced(tip, "Latch plate", "chrome", rounded(0, -18.9, 24.75, 44.9, 3.7),
                 rounded(0, -26.05, 11.8, 13.4, 1.19), 1.29)
    return face.surfaces



def cord(start, side):
    """Visible elastic at the outer rear shoulder. Hidden end remains unspecified."""
    t = np.linspace(0., 1., 52)[:, None]
    end = np.array([side*652., 1156., 839.])
    control = start + [side*71., -12.8, -9.4]
    path = start*(1.-t)**2 + control*2.*t*(1.-t) + end*t*t
    axis = np.gradient(path, axis=0)
    axis /= np.linalg.norm(axis, axis=1, keepdims=True)
    u = np.cross([0.,0.,1.], axis)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(axis, u)
    theta = np.arange(10)[:,None,None]*np.pi/5.
    yield panel_grid("Comfort guide elastic", "rimDark",
                     path + 1.17*(u*np.cos(theta)+v*np.sin(theta)), True)


def rear_plate(webbing):
    """Guide at the shelf plus the parked latch plate outside the seat top."""
    rings=webbing.reshape(-1,16,3)
    spine=rings.mean(1)
    side=np.sign(spine[0,0])
    p=Face(np.array([572.*side,1265.,1002.1]),*np.eye(3))
    p.key("Belt guide plinth","welt",0,0,74.,29.4,7.5,-12.,2.11,1.47)
    p.key("Shelf guide hood","leather",0,5.3,70.,23.,6.4,1.3,9.,3.26)
    p.key("Guide lip","seam",0,-7.38,54.,6.,2.8,.93,3.32,1.15)
    station=10
    r=unit(rings[station,0]-rings[station,8])*side
    normal=unit(np.cross(r,spine[station-1]-spine[station+1]))
    up=np.cross(normal,r)
    guide=Face(spine[station], r,-normal,up)
    _pierced(guide, "Rear latch loop", "welt",
             rounded(0,0,59.,14.,6.), rounded(0,0,50.,5.6,2.4), 6.3)
    face=Face(guide.origin,r,up,normal,guide.surfaces)
    face.key("Rear latch grip","leather",0,0,61.,17.,5.9,4.,9.53,2.4)
    tip=face.offset(0,-7.3,7.31)
    _pierced(tip, "Rear latch plate", "chrome", rounded(0,-16.,25.,37.,3.2),
             rounded(0,-19.8,12.,13.6,1.29), 1.17)
    return p.surfaces + guide.surfaces
