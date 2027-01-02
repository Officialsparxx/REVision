"""Common bowtie outline. Local proportions and stroke weight estimated."""

import shapely as sh


def bowtie():
    outside = sh.Polygon([
        (-41, -9), (-34, 9), (-15, 9), (-15, 15), (15, 15), (15, 9),
        (41, 9), (34, -9), (15, -9), (15, -15), (-15, -15), (-15, -9),
    ])
    return outside.difference(outside.buffer(-4, join_style="mitre"))
