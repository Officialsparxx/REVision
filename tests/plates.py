"""Round-trip local plate designs using the hardware CAD environment."""

import sys
from math import isclose, pi
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware"))
from plate import export_plate, profile, verify_plate
from verify import load_step, require

example = dict(
    kind="plate",
    format="revision-plate/1",
    units="mm",
    shape="round",
    width=112,
    depth=112,
    thickness=10,
    bore=44,
    holes=5,
    pcd=82,
    holeDiameter=9,
    phase=18,
)


def rejects(action, *args):
    try:
        action(*args)
    except (ValueError, FileExistsError):
        return
    raise AssertionError("Invalid design accepted")


def check(folder):
    for invalid in [
        {"shape": "unknown"},
        {"width": 0},
        {"phase": True},
        {"bore": -1},
        {"pcd": 107},
        {"holes": 4.5},
        {"units": "in"},
        {"holes": 32},
        {"bore": 80},
        {"note": "user"},
        {"shape": "rectangle", "depth": 25},
        {"holeDiameter": float("nan")},
    ]:
        rejects(profile, {**example, **invalid})
    no_pattern = {**example, "holes": 0, "pcd": 0, "holeDiameter": 0, "phase": 0}
    for i, part in enumerate(
        [
            example,
            {**example, "shape": "rectangle", "depth": 100, "phase": -75},
            no_pattern,
            {**no_pattern, "shape": "rectangle", "bore": 0},
        ]
    ):
        path = folder / f"private-example-{i}.step"
        measured = export_plate(part, path)
        base = pi * 56**2 if part["shape"] == "round" else 112 * part["depth"]
        expected = 10 * (base - pi * (part["bore"] ** 2 + part["holes"] * part["holeDiameter"] ** 2) / 4)
        require(isclose(measured, expected, rel_tol=1e-10), "Nominal volume changed")
        saved = path.read_bytes()
        require(b"private-example" not in saved and b"Local design" in saved, "Unexpected STEP header")
        if i == 0:
            # Rotation leaves extents and volume unchanged. Independently check centers.
            rejects(verify_plate, load_step(path), {**part, "phase": 19})
            rejects(export_plate, no_pattern, path)
            require(saved == path.read_bytes(), "Overwrote an existing design")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        check(Path(tmp))
    print("Four local CAD profiles, units, bores, pattern coordinates and rejection controls passed.")
