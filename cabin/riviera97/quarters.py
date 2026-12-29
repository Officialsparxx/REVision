"""Rear quarter trim around the lidded inserts, estimated from two 1997 cars."""

import numpy as np

from .surfaces import Face, rounded, unit
from .trim import ease


# Corresponding positions on the shoulder of the panel before and after
# shaping the ledge. Keep the existing upper and lower terminations in place.
SECTION = np.array([
    # Original height, lateral distance, new height
    (453, 669.3, 453), (540, 669.3, 540), (610, 670.2, 609),
    (633, 670.5, 646), (649, 671.0, 674), (655, 672.7, 683.1),
    (661, 676.3, 688.8), (668, 682.1, 692.24), (675, 689.2, 693.55),
    (689, 705, 694.0), (710, 728.7, 694.69), (715, 734.3, 695.21),
    (720, 737.5, 697.0), (724, 738.4, 700), (730, 738.6, 710.5),
    (738, 739.8, 730), (750, 738.3, 750)
]).T


def shape(vertices, original, side, wall):
    """Roll the ledge into the existing quarter and the forward return."""
    x, y, z = vertices.T
    w = original(y, z, True)
    ramp = ease((y-469.)/56.) * ease((1122.-y)/113.)
    strength = ease((z-453.)/93.) * ease((750.-z)/18.) * ramp
    # On the end returns blend only the innermost seam into the skin.
    fx = ease((51. - np.abs(x-side*w))/50.) if wall else 1.
    x1 = np.interp(z, SECTION[0], SECTION[1])
    z1 = np.interp(z, SECTION[0], SECTION[2])
    z1 += .042*(y-662.)*ease((z-523.)/151.)
    return np.column_stack([x+side*(x1-w)*strength*fx, y, z+(z1-z)*strength*fx])


def ashtray(side):
    """The two lids are closed. Only the visible rim, pull and panel are modeled."""
    normal = unit(np.array([-side*.029, -.042, 1.]))
    tangent = unit(np.array([1., 0., side*.029]))
    p = Face(np.array([side*706., 662., 694.03]), tangent, np.cross(normal, tangent), normal)
    recess = rounded(0, 0, 40.3, 75.8, 2.45)
    p.key("Ashtray socket", "welt", 0, 0, 46.7, 82.2, 3.8, -8.0, 1.02, .81)
    p.key("Ashtray rim", "leather", 0, 0, 45.5, 81.5, 3.3, .71, 2.75, .82, [recess])
    p.loft("Ashtray reveal", "seam", [(2.75,recess), (1.01,recess)])
    p.key("Rear ashtray lid", "insert", 0, 0, 38.3, 73.7, 1.85, 1., 2.37, .44)
    p.key("Lid pull", "welt", -side*14.34, 0, 4.31, 39.5, 1.89, 2.24, 4.44, 1.09)
    p.key("Lid pull edge", "leather", -side*14.62, 0, 2.7, 38.16, 1.29, 3.56, 5.12, .58)
    return p.surfaces



def edge_return(vertices, side, rear):
    """Bridge the edge moulding and the existing sill seal in the doors-off view.

    Keep the edge of the padded panel fixed. Within the opening the two trim
    returns are on opposite sides of the 772 mm seal centre. Resume the original
    termination above it. This does not model the door flange or its attachment.
    """
    grid = vertices.reshape(-1, 8, 3)
    x, y, z = grid[:, 0].T
    width = np.abs(x)
    stop = 775.4 if rear else 760.2
    turn = [0.,0.,.09,.41,1.94,5.4,12.8,28.75] if rear else [0.,0.,.27,.88,2.8,6.2,11.3,19.9]
    u = np.array([0.,.39,.65,.83,.938,.98,.997,1.0])
    depth = np.maximum(.1,stop-width)
    path = np.stack([
        side*(width[:,None] + u*depth[:,None]), y[:,None]-turn,
        np.broadcast_to(z[:,None],grid.shape[:2])], axis=-1)
    change = ease((930.-z)/20.)*ease((depth-.32)/3.27)
    shaped = grid + (path-grid)*change[:,None,None]
    assert np.array_equal(shaped[:,0],grid[:,0])
    return shaped.reshape(-1,3)
