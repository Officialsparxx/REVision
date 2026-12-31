"""Apertures in the unfolded bumper maps. Letters are not templates."""

import numpy as np
import shapely as sh

from .form import F, R
from .geometry import bezier, rounded


def polygon(points):
    p = sh.Polygon(points)
    if not p.is_valid:
        raise ValueError(sh.is_valid_reason(p))
    return p


def across(half):
    return polygon(np.vstack((half, half[-2:0:-1] * [-1, 1])))


def unroll(region, aft=False):
    """Cut apertures on one half. The centre closures are shared."""
    return sh.transform(region, lambda uv: uv * ([-1, 1] if aft else [1, 1]) + [R if aft else F, 0])


UPPER = across(
    bezier(
        (0, 731), (187, 731, 411, 734, 527, 743), (511, 709, 480, 681, 433, 676), (319, 665, 144, 656, 0, 656)
    )
)
GRILLE = across(
    bezier(
        (0, 599),
        (192, 600, 330, 630, 427, 622),
        (478, 619, 509, 590, 482, 537),
        (425, 418),
        (409, 383, 388, 370, 344, 365),
        (217, 350, 117, 336, 0, 335),
    )
)
CHIN = across(
    bezier(
        (0, 306),
        (133, 306, 305, 308, 444, 314),
        (474, 316, 481, 311, 467, 289),
        (431, 230),
        (421, 210, 411, 207, 385, 206),
        (263, 204, 118, 202, 0, 202),
    )
)
POD = polygon(
    bezier(
        (580, 253),
        (594, 302, 609, 344, 640, 374),
        (654, 389, 665, 394, 693, 395),
        (882, 399),
        (923, 400, 958, 363, 973, 288),
        (980, 256, 975, 245, 953, 244),
        (603, 240),
        (579, 240, 577, 242, 580, 253),
    )
)
HEAD = polygon(
    bezier(
        (507, 606),
        (511, 650, 521, 702, 575, 730),
        (627, 756, 688, 760, 797, 778),
        (1037, 807, 1247, 833, 1360, 845),
        (1324, 787, 1225, 713, 1081, 681),
        (943, 650, 723, 621, 520, 599),
        (509, 598, 507, 599, 507, 606),
        n=32,
    )
)
# A pair of inset lenses in the lid and two separate quarter housings.
INNER = polygon(
    bezier(
        (425, 1011),
        (423, 1030, 442, 1040, 468, 1041),
        (535, 1045, 582, 1049, 653, 1053),
        (631, 878),
        (470, 873),
        (443, 873, 436, 890, 433, 914),
        (425, 1011),
    )
)
OUTER = polygon(
    bezier(
        (668, 1055),
        (816, 1061, 1018, 1064, 1184, 1068),
        (1124, 990, 1069, 925, 980, 899),
        (918, 881, 841, 877, 758, 877),
        (680, 877),
        (654, 879, 646, 894, 651, 919),
        (668, 1055),
    )
)
REFLECTOR = polygon(rounded([(665, 574), (892, 592), (907, 553), (672, 535)], 8))
STOP = polygon(rounded([(-197, 1096), (197, 1096), (190, 1064), (-190, 1064)], 15))
