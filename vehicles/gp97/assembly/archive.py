"""Second set of independent sight lines, not the original Canadian tracing.

Aaron Kiley, Car and Driver 1997 Pontiac Grand Prix GTP sedan archive,
photos 110, 111, 112. Manual readings at a 1080 x 720 viewing size from
the 2250 x 1500 frames. Image left is u=0. No licensed pixels are stored.
Body marks stay out of the rim-only camera fit. Unknown crops, ride height,
steering angle and print distortion preclude an absolute accuracy claim.
"""

import numpy as np
from scipy.optimize import least_squares

from ..review.measure import crossings
from ..review.source_check import require
from .pose import installed, origin
from .source import collect

# Caps, lip widths and heights have a few pixels of reading uncertainty.
# Use the distant broadside first. More oblique views are sensitivity checks.
VIEWS = {
    "111": dict(
        hubs=[[259.5, 581.5], [772.0, 581]],
        rims=[82, 82, 80, 81],
        start=[0, -4, 0, 16000],
        roof=[
            [343, 453],
            [376, 435],
            [410, 419],
            [440, 407],
            [470, 397],
            [500, 393],
            [530, 391],
            [560, 389.5],
            [590, 390],
            [620, 391],
            [650, 393],
            [680, 398],
            [710, 409],
            [740, 420],
            [770, 432],
            [800, 445],
            [820, 453],
        ],
        panes={
            "front": [
                [430, 430, 469],
                [450, 419, 469],
                [470, 411, 469],
                [490, 406, 469],
                [510, 403, 469],
                [530, 402, 468],
            ],
            "rear": [[580, 401, 467], [600, 402, 467], [620, 404, 466], [640, 406, 465], [660, 411, 463]],
            "quarter": [[685, 420, 461], [700, 428, 459], [711, 434, 455]],
        },
    ),
    "110": dict(
        hubs=[[652, 430], [924, 416]],
        rims=[83, 127, 36, 105],
        start=[64, -1, 0, 12500],
        roof=[
            [388, 196],
            [420, 174],
            [454, 160],
            [495, 154],
            [545, 151],
            [600, 149],
            [645, 147],
            [688, 150],
            [735, 152],
            [765, 160],
        ],
        screen=[[185, 396, 700], [200, 374, 696], [215, 356, 693], [230, 341, 688]],
    ),
    "112": dict(
        hubs=[[489, 563], [915, 575]],
        rims=[88, 99, 63, 88],
        start=[31, 1, 0, 16000],
        roof=[
            [435, 397],
            [468, 378],
            [500, 367],
            [535, 360],
            [565, 357],
            [600, 355],
            [635, 354],
            [675, 354],
            [710, 356],
            [745, 362],
            [780, 370],
            [810, 381],
        ],
        panes={
            "front": [[642, 383, 439], [662, 373, 440], [686, 366, 440]],
            "rear": [[750, 367, 442], [769, 371, 442], [787, 376, 442], [805, 383, 441]],
        },
    ),
}


def centers():
    return np.array([installed(origin(i, 1) + [63.6, 0.0, 0.0], i, 1) for i in range(2)])


def rims():
    t = np.arange(144) * np.pi / 72
    offsets = np.c_[np.full_like(t, 85.55), 218 * np.cos(t), 218 * np.sin(t)]
    return np.stack([installed(origin(i, 1) + offsets, i, 1) for i in range(2)])


def projection(variables, front):
    yaw, pitch, roll = np.radians(variables[:3])
    distance, scale = variables[3:]
    a, b = np.sin(yaw), np.cos(yaw)
    horizontal = np.array([a, b, 0])
    forward = np.array([-b * np.cos(pitch), a * np.cos(pitch), -np.sin(pitch)])
    vertical = np.cross(horizontal, forward)
    c, s = np.cos(roll), np.sin(roll)
    uv = np.c_[horizontal * c - vertical * s, -horizontal * s - vertical * c]
    origin = np.array([540, 360])
    offset = front - origin

    def project(p):
        q = p - centers()[0]
        return origin + (q @ uv * scale + offset) / (1 + q @ forward / distance)[..., None]

    return project


def calibrate(data, prior=1):
    hub = np.asarray(data["hubs"])
    start = data["start"]
    # The two cap centers and two rim extrema pairs cannot recover full
    # lens metadata. Use a weak pose prior and vary the distance assumption.
    depth = prior * start[3]
    guess = [*start[:3], depth, data["rims"][1] / 436]

    def residual(x):
        project = projection(x, hub[0])
        rear = project(centers())[1]
        diameters = np.ptp(project(rims()), axis=1).ravel()
        return np.r_[
            rear - hub[1],
            (diameters - data["rims"]) / 2,
            x[2] / 0.6,
            (x[1] - start[1]) / 4,
            np.log(x[3] / depth) / 0.65,
        ]

    solution = least_squares(
        residual, guess, x_scale="jac", bounds=([-10, -15, -3, 4500, 0.1], [80, 15, 3, 80000, 0.5])
    )
    require(solution.success, "Archive rim camera fit")
    return projection(solution.x, hub[0]), dict(
        parameters=solution.x.tolist(), residual=residual(solution.x).tolist()
    )


def limits(mesh, project, stations, invert=False):
    uv = project(mesh.p)
    if invert:
        uv = uv[:, ::-1]
    edges = uv[mesh.t[:, [0, 1, 2, 0]]]
    edges = np.stack((edges[:, :-1], edges[:, 1:]), axis=2).reshape(-1, 2, 2)
    for station in stations:
        hit = crossings(edges, station)
        yield None if not len(hit) else [float(hit.min()), float(hit.max())]


def check(rows):
    results = {}
    crown = collect(rows, "quarterRoof", ("paint",))
    windshield = collect(rows, "windshield")
    backlight = collect(rows, "backlight")
    panes = {k: collect(rows, "glass." + k + ".L", ("solar",)) for k in ("front", "rear", "quarter")}
    for key, data in VIEWS.items():
        project, record = calibrate(data)
        hits = {}
        for name, marks in [
            ("roof", data["roof"]),
            *data.get("panes", {}).items(),
            ("screen", data.get("screen", [])),
        ]:
            if not marks:
                continue
            stations = np.array(marks)[:, 0]
            if name == "roof":
                curves = [list(limits(part, project, stations)) for part in (crown, windshield, backlight)]
                found = [
                    [min(c[0] for c in cut if c is not None)] if any(cut) else None for cut in zip(*curves)
                ]
            else:
                part = windshield if name == "screen" else panes[name]
                found = list(limits(part, project, stations, name == "screen"))
            values = [
                None if v is None else (np.asarray(v) - mark[1:]).tolist()
                for v, mark in zip(found, marks, strict=True)
            ]
            valid = [v for v in values if v is not None]
            hits[name] = dict(
                residuals=values,
                missing=len(values) - len(valid),
                meanAbsolute=float(np.mean(np.abs(valid))) if valid else None,
                mean=np.mean(valid, axis=0).tolist() if valid else None,
            )
        # Changing the unknown lens-distance prior exposes how strongly
        # the front three-quarter view depends on the original pose.
        trials = []
        for prior in (0.6, 1.6):
            other, info = calibrate(data, prior)
            anchors = np.array([[0.0, 1030.0, 975.0], [0.0, 1600.0, 1059.0], [0.0, 2260.0, 1035.0]])
            trials.append(
                dict(
                    relativePrior=prior,
                    parameters=info["parameters"],
                    changePixels=(other(anchors) - project(anchors)).tolist(),
                )
            )
        results[key] = dict(camera=record, observations=hits, sensitivity=trials)
    return results
