"""Assembly references and construction curves for one US F4 configuration."""

import json
from pathlib import Path
from xml.etree import ElementTree

from . import rear_disc, rotor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LS1 = ROOT / "engines/ls1"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


RECORD = read(HERE / "camaro.json")
D = {item["id"]: item["value"] for item in RECORD["dimensions"]}
INCH = 25.4


def casting(vehicle):
    """Resolve one application and the actual source records. No engine pose in vehicle space."""
    index = read(LS1 / "applications.json")
    match = [
        row for row in index["applications"]
        if row["make"] == vehicle["make"]
        and row["model"] == vehicle["model"]
        and row["generation"] == "F4"
        and row["trim"] == "Z28" and row["body"] == "Coupe"
        and row["years"][0] <= vehicle["year"] <= row["years"][1]
        and "6-speed manual" in row["transmissions"]
    ]
    if len(match) != 1 or index["market"] != vehicle["market"] or index["engine"] != vehicle["engine"]:
        raise ValueError("No unique manual F4 Z28 coupe in the LS1 index")
    master = LS1 / "casting/layout.py"
    if not master.is_file():
        raise FileNotFoundError("The independent LS1 master is missing")
    references = {}
    for key in ("core", "interfaces", "casting/block", "casting/mount", "casting/housing", "casting/sump"):
        path = LS1 / (key + ".json")
        record = read(path)
        if record["vehicle"] != vehicle:
            raise ValueError(f"Review the exact LS1 application for {key}")
        references[path.relative_to(ROOT).as_posix()] = record["part"]["number"]
    return dict(
        master=master.relative_to(ROOT).as_posix(),
        references=references,
        hostTransform=None,
        status="Unplaced casting study with unloaded mounts and replacement pan. No gearbox.",
    )


def wheel_centers():
    """Hub-frame drawing coordinates, with zero steer, camber and toe."""
    return {
        axle + side: [sign * D[axle + "Track"] / 2, station, 0]
        for axle, station in (("front", 0), ("rear", D["wheelbase"]))
        for side, sign in (("L", 1), ("R", -1))
    }


def assembly():
    vehicle = RECORD["vehicle"]
    if vehicle != dict(
        year=2002, make="Chevrolet", model="Camaro", market="US",
        trim="Z28 coupe", engine="LS1", transmission="MM6 T56",
    ):
        raise ValueError("Unreviewed body or powertrain")
    if D["wheelbase"] + D["frontOverhang"] + D["rearOverhang"] != D["length"]:
        raise ValueError("Recheck the transferred overhangs")
    def disc(module):
        comparison = module.recipe()
        return dict(
            master=Path(module.__file__).relative_to(ROOT).as_posix(),
            part=comparison["replacement"]["kit"],
            scope=comparison["scope"],
            hostTransform=comparison["hostTransform"],
        )

    return dict(
        vehicle=vehicle,
        configuration=RECORD["part"]["revision"],
        datum=RECORD["datum"],
        engine=casting(vehicle),
        frontDisc=disc(rotor),
        rearDisc=disc(rear_disc),
        wheel=dict(master="vehicles/fbody/wheel.py", option="N96", centers_mm=wheel_centers(),
                   tire="P245/50ZR16 Eagle RS-A all-season study, nominal free size. QFZ inferred."),
        evidence="vehicles/fbody/camaro.json",
    )


def curves():
    """Read the untransformed cubic sketches from the dimension sheet.

    Return each as a sequence of cubic control polygons in (Y, Z) mm.
    Only absolute M followed by explicit absolute C commands are supported.
    """
    drawing = ElementTree.parse(HERE / "camaro.svg")
    result = {}
    for key in ("crown", "rail", "belt", "wide", "narrow", "frontArch", "rearArch"):
        (path,) = drawing.findall(f"./{{*}}defs/{{*}}path[@id='{key}']")
        tokens = path.attrib["d"].split()
        if "transform" in path.attrib or tokens[0] != "M" or (len(tokens) - 3) % 7:
            raise ValueError(f"Unsupported construction curve {key}")

        def point(i):
            return float(tokens[i]), -float(tokens[i + 1])

        start, polygons = point(1), []
        for i in range(3, len(tokens), 7):
            if tokens[i] != "C":
                raise ValueError(f"Expected absolute cubic in {key}")
            polygons.append([start, point(i + 1), point(i + 3), point(i + 5)])
            start = polygons[-1][-1]
        result[key] = polygons
    return result


def sample(polygons, s):
    """Parameter s advances by one per cubic, including the final endpoint."""
    import numpy as np

    if np.any((s < 0) | (s > len(polygons))):
        raise ValueError("Curve parameter out of range")
    i = np.minimum(s.astype(int), len(polygons) - 1)
    t = (s - i)[:, None]
    a, b, c, d = np.asarray(polygons)[i].transpose(1, 0, 2)
    return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t**2 * (1 - t) * c + t**3 * d
