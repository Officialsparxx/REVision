"""Front plate appearance from two views of the same DXA assembly.

Use the existing LS1 bell's estimated boss coordinates, the nominal shaft tip
and the projected seal center for scale. Estimate a pose for each image. Keep
two bell pin locations out of both solves. The shape is unregistered to a car.
"""

from functools import lru_cache

import numpy as np
from scipy.optimize import least_squares

from vehicles.common.cameras import Views, aimed

from . import transmission

# eBay item 366074227794, original 1600 x 1063 images. Only manual point
# readings within the stated crops. No source pixels imported or redistributed.
PHOTOS = {
    "front3": dict(
        crop=[566, 165], eye=[337, -635, 218], aim=[-35, 130, -21],
        anchors=[[491, 135], [135, 90], [590, 310], [40, 215], [42, 402], [149, 420], [315, 312]],
        check=[[580, 340], [48, 250]],
        bolts=[[229, 54], [457, 86], [543, 210], [538, 345], [517, 473], [466, 566],
               [342, 585], [174, 503], [124, 367], [119, 270], [140, 152]],
        stays=[[89, 198], [502, 157], [62, 317], [491, 581]],
        pads=[[255, 235], [358, 402], [169, 327], [317, 155], [259, 449]],
        ring=[[208, 302], [307, 203], [418, 320], [314, 422]],
    ),
    "front5": dict(
        crop=[395, 136], eye=[-430, -500, 260], aim=[42, 103, -18],
        anchors=[[532, 132], [165, 143], [608, 267], [46, 323], [63, 558], [535, 485], [318, 347]],
        check=[[593, 297], [43, 368]],
        bolts=[None, [430, 84], [505, 192], [493, 318], None, [455, 541],
               [347, 612], [159, 616], [86, 481], [61, 369], None],
        stays=[[65, 289], [506, 149], [49, 444], [512, 525]],
        pads=[[269, 282], None, [165, 415], [335, 182], [266, 511]],
        ring=[[212, 353], [324, 232], [429, 349], [321, 463]],
    ),
}


def fit(name, layout, cameras):
    row = PHOTOS[name]
    ref = layout["bell"]
    face = ref["depth_mm"]

    d = transmission.dimensions()

    def boss(xz):
        # The inner end of a tapped lug is 23 mm forward of the plate in
        # engines/ls1/casting/bell.py. Small offsets here include lip depth.
        return [xz[0], face - d["lugBack"], xz[1]]

    anchors = np.array([*map(boss, ref["lugs_xz_mm"][:5]), layout["tip_mm"], [0, face, 0]])
    pixels = np.asarray(row["anchors"]) + row["crop"]
    start = aimed(row["eye"], row["aim"], 1810)

    def miss(q):
        cam = np.r_[q, 0, 0, 0, 0]
        diff = cameras.photo(cam, anchors, name) - pixels
        # Provisional priors, in px and log focal length. The inner ends
        # may stand proud of one another. No manufacturer's tolerance.
        return np.r_[(diff / np.array([8, 8, 8, 9, 9, 3, 3])[:, None]).ravel(), (q[0] - start[0]) / 0.4]

    solved = least_squares(miss, start[:7], loss="soft_l1", x_scale="jac", max_nfev=400)
    cam = np.r_[solved.x, 0, 0, 0, 0]
    if not solved.success or not np.isfinite(cam).all() or cam[5] >= 0:
        raise ValueError(f"Invalid front cover estimate for {name}")
    pins = np.array([boss(p) for p in ref["pins_xz_mm"]])
    delta = cameras.photo(cam, pins, name) - row["crop"] - row["check"]
    return cam, dict(
        camera=cam.tolist(), pinErrors_px=delta.tolist(),
        registration_px=(cameras.photo(cam, anchors, name) - pixels).tolist(),
    )


def projected(cameras, name, cam, pixels, y):
    """Backproject observed centers onto one explicit Y-plane in the study."""
    eye, direction = cameras.ray(cam, np.asarray(pixels) + PHOTOS[name]["crop"], name)
    if (direction[:, 1] <= 0).any() or y <= eye[1]:
        raise ValueError("A cover reading falls behind the camera")
    distance = (y - eye[1]) / direction[:, 1]
    return (eye + distance[:, None] * direction)[:, [0, 2]]


@lru_cache(maxsize=1)
def reference():
    cameras = Views(dict(views={
        k: dict(kind="photo", size=[1600, 1063]) for k in PHOTOS
    }))
    layout = transmission.comparisons()
    face = layout["bell"]["depth_mm"]
    d = transmission.dimensions()
    views, records, solved = {}, {}, {}
    for name in PHOTOS:
        cam, views[name] = fit(name, layout, cameras)
        solved[name] = cam

    # View 3 is the design guide. View 5 tests that shape independently of
    # the bolt centers and webs. Neither can establish a verified machined face.
    for key, plane in (
        ("bolts", face + d["boltBack"]), ("stays", face + d["webBack"]),
        ("pads", face), ("ring", face),
    ):
        xz = projected(cameras, "front3", solved["front3"], PHOTOS["front3"][key], plane)
        seen = PHOTOS["front5"][key]
        valid = [i for i, uv in enumerate(seen) if uv is not None]
        # Cardinal silhouette points on an oblique image are not corresponding
        # physical points on the ring. Compare diameters instead.
        p = projected(cameras, "front5", solved["front5"], [seen[i] for i in valid], plane)
        row = dict(xz_mm=xz.tolist(), assumedY_mm=plane, comparisonIDs=valid)
        if key == "ring":
            row.update(radii_mm=np.linalg.norm(xz, axis=1).tolist(),
                       secondRadii_mm=np.linalg.norm(p, axis=1).tolist())
        else:
            row["secondLessFirst_mm"] = (p - xz[valid]).tolist()
        records[key] = row
    return dict(views=views, planes=records, warning="Estimated design frame. No bolt, pin or clearance dimensions.")
