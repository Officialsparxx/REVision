"""One CT1078 pilot study, separate from both the crank and the DXA input.

Pixel coordinates below are local to each crop. Only parallel differences
are used. They are not a calibration, a micrometer reading or a tolerance.
"""

import math

from . import component, transmission

# Nine consecutive visible centers in the Michigan Motorsports 1280 px views.
# Crop translations cancel. X in upright view 3, Y in oblique view 1.
ARCS = {"uprightX": (183, 190, 210, 243, 282, 325, 360, 388, 402),
        "inclinedY": (37, 53, 87, 130, 180, 231, 273, 302, 316)}


def needle_counts():
    """The chords about a common midpoint are in the ratio sin(4a)/sin(2a)."""
    estimates = {}
    for name, p in ARCS.items():
        ratio = (p[8] - p[0]) / (p[6] - p[2])
        estimates[name] = 4 * math.pi / math.acos(ratio / 2)
    return estimates


def reference():
    d = transmission.dimensions()
    if d["rollerClearance"] is not None:
        raise ValueError("Revisit the ideal roller envelope")
    r, half = d["needleD"] / 2, d["needleL"] / 2
    center = -1.3  # visual estimate toward open end, with room for the opposite seal
    pitch = d["pilotID"] / 2 + r
    n = d["needles"]
    spacing = 2 * pitch * math.sin(math.pi / n)
    if n < 3 or n % 1 or spacing <= d["needleD"]:
        raise ValueError("Check provisional needle indexing")
    return dict(
        radius=r, pitch=pitch, count=n, low=center - half, high=center + half,
        track=pitch + r, shoulder=d["openBore"] / 2, opening=d["pilotSealBore"] / 2,
        outside=d["pilotOD"] / 2, half=d["pilotWidth"] / 2, bore=d["pilotID"] / 2,
        alternativeLessGM_mm={k: d["alt" + k] - d["pilot" + k] for k in ("ID", "OD", "Width")},
        arcEstimates=needle_counts(), nominalSpacing_mm=spacing,
    )


def metadata(group="pilot"):
    if group != "pilot":
        raise ValueError("Unknown pilot reference")
    d = reference()

    def instance(key, name, material, xyz=(0, 0, 0)):
        return dict(part=key, name=name, finish=material, down=False, xyz_mm=list(xyz))

    layout = [
        instance("shell", "outerSleeve", "alloy"),
        instance("race", "drawnRace", "steel"),
        instance("seal", "lip", "seal"),
        instance("cage", "retainer", "cast"),
    ]
    for i in range(d["count"]):
        theta = 2 * math.pi * i / d["count"]
        center = (d["pitch"] * math.cos(theta), d["pitch"] * math.sin(theta), 0)
        layout.append(instance("needle", f"roller{i + 1:02}", "silver", center))
    return dict(
        group=group, vehicle=transmission.EVIDENCE["vehicle"], reference="14061685", revision="CT1078 guide",
        frame="Local mm, center between outer faces, +Z toward seal and gearbox. No installed position.",
        sourceSha256=component.sources("pilot.py", "pilot_cad.py", "transmission.py", "transmission.json"),
        assessment="Estimated sleeve, race, seal, cage and needle array. Disputed envelope. No press or running fit.",
        layout=layout, dimensions=d, hostTransform=None, shaftPose=None, installedClearance_mm=None,
        conversion="Native B-rep, STEP and full-precision exchange mm. GLB float32 m [X,Z,-Y].",
    )
