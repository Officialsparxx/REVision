"""High-mounted stop lamp and optional, schematic heated glass traces.

1997 rear lamp catalog entry 5978326. See the dim red region in the
1998 four-door rear photograph and the backlight check in docs/grand-prix.md.
The silhouette is estimated. There is no electrical or mounting definition.
"""

import numpy as np
import shapely as sh

from ..mesh import Mesh, grid, join, oriented
from ..outline import lift
from ..parts import backlight
from ..shape import body, normals
from .details import sweep


def stop_lamp():
    def across(x0, x1, section):
        path = np.c_[np.linspace(x0, x1, 24), np.zeros((24, 2))]
        return sweep(path, [0.0, 0.0, 1.0], [(-y, z) for y, z in section])

    def surface(x, z, depth):
        # Rear-facing lens tilted forward at the top to clear the sloping glass.
        y = 3035 - (z - 746) * 77 / 45
        return np.stack([x, y + depth, z], axis=-1)

    # Sit just above the linear deck of the existing visual backing (trim.cabin).
    # A 120 mm window projects across the ~35 px red patch in the oblique scan.
    def deck(y):
        return y, 612 + (y - 2600) * (668 - 612) / (3090 - 2600) + 0.2

    housing = across(-82, 82, [deck(2780), deck(3050), (3035, 746), (2958, 791), (2824, 791), (2780, 750)])
    bezel = across(-68, 68, [(3019, 755), (3022, 755), (2969, 786), (2965, 786)])
    reflectors = []
    for mid in (-30.0, 30.0):
        x, z = np.meshgrid(np.linspace(mid - 29, mid + 29, 117), np.linspace(758, 782, 10))
        # Two estimated optical chambers. Molded flutes and relief are illustrative.
        depth = 3.6 + 0.68 * np.cos((x - mid) * np.pi / 2)
        reflectors.append(grid(surface(x, z, depth)))
    x, z = np.meshgrid(np.linspace(-60, 60, 81), np.linspace(757, 783, 13))
    lens = grid(surface(x, z, 5.0 - 0.4 * (x / 60) ** 4))
    layers = {"trim": join([housing, bezel]), "lampred": join(reflectors), "candy": lens}
    for key, m in layers.items():
        if np.max(body(m.p)) > -6:
            raise ValueError("Check the high stop lamp against the rear glass")
        if key != "trim" and np.mean(m.n[:, 1]) < 0:
            layers[key] = m.flipped()
    return layers


def heater():
    """Estimated layout inside the backlight, with no antenna or terminal claim."""
    region = backlight().buffer(-30)
    x = np.linspace(-548, 548, 221)
    # Use a separate longitudinal interval at every station to follow the
    # actual tapered outline, leaving a margin at both edges of the clear pane.
    lo, hi = np.array(
        [region.intersection(sh.LineString([(abs(u), 1900), (abs(u), 3300)])).bounds[1::2] for u in x]
    ).T
    y = lo + np.linspace(0.09, 0.92, 18)[:, None] * (hi - lo)
    traces = [np.c_[x, row] for row in y]
    for side in (0, -1):
        traces.append(np.c_[np.full(161, x[side]), np.linspace(y[0, side] - 4, y[-1, side] + 4, 161)])
    strips = []
    for i, xy in enumerate(traces):
        pitch = [0.0, 0.39] if i < len(y) else [2.6, 0.0]
        samples = np.stack([xy - pitch, xy + pitch])
        if not np.all(
            sh.contains_xy(region, *np.c_[abs(samples[:, :, 0].ravel()), samples[:, :, 1].ravel()].T)
        ):
            raise ValueError("Rear heater outside the clear glass")
        surface = lift(samples.reshape(-1, 2), "top")
        n = normals(surface)
        depth = 3.95 if i < len(y) else 4.18
        points = surface - depth * n
        mesh = grid(points.reshape(samples.shape[0], -1, 3))
        strips.append(oriented(Mesh(points, n, mesh.t)))
    return join(strips)
