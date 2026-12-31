"""The shared MY14 sedan and its US equipment differences. Numbers in mm.

Use the LS as the first reference. No geometry, fit or engine permissions are
inherited from GM's other sedans. See evidence.json for locators and conflicts.
"""

import json
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RECORD = json.loads((HERE / "evidence.json").read_text(encoding="utf-8"))
DIM = {d["id"]: d for d in RECORD["dimensions"]}
SOURCES = {s["id"]: s for s in RECORD["evidence"]}
REVISION = "mal14-us-visual-2.0"
MM = 25.4


def value(key, unit, status="documented"):
    row = DIM[key]
    if row["unit"] != unit or row["status"] != status or row["value"] is None:
        raise ValueError(f"Review {key} before using this datum")
    return row["value"]


INCHES = {k: value(k, "in") for k in ("length", "width", "height", "wheelbase", "frontTrack", "rearTrack")}
NOMINAL = {k: round(v * MM, 6) for k, v in INCHES.items()}
LENGTH, WIDTH, HEIGHT, WB, TF, TR = NOMINAL.values()
CVS = dict(OL=487, OW=185, OH=146, WB=274, TWF=158, TWR=157, **{k: value(k, "cm") for k in "ABCDEFG"})
RESIDUAL = LENGTH - WB - 10 * (CVS["F"] + CVS["G"])
NOSE = -(10 * CVS["F"] + RESIDUAL / 2)
TAIL = NOSE + LENGTH
if abs(RESIDUAL) > 30 or abs(CVS["OL"] - CVS["WB"] - CVS["F"] - CVS["G"]) > 3:
    raise ValueError("Inspect axle stations against the selected table")
for k, d in (("frontOverhang", -NOSE), ("rearOverhang", TAIL - WB)):
    if abs(value(k, "mm", "derived") - d) > 1e-6:
        raise ValueError(f"Reconcile {k}")
HUB = value("hubHeight", "mm", "estimated")
CAP = value("capFace", "mm", "estimated")
LUGS = value("wheelCount", "count")
PCD = value("boltCircle", "mm")
COWL = NOSE + CVS["A"] * 10
BACK = TAIL - CVS["B"] * 10
RAIL = CVS["E"] * 5


@dataclass(frozen=True)
class Wheel:
    inches: int
    width: float
    section: int
    aspect: int
    spokes: str
    finish: str
    candidate: str

    @property
    def tire(self):
        return f"{self.section}/{self.aspect}R{self.inches}"

    @property
    def radius(self):
        return self.inches * MM / 2 + self.section * self.aspect / 100

    @property
    def label(self):
        return f"{self.inches}″ {self.spokes} · {self.finish}"


# Wheel diameters, tire sizes and finishes from book pp. 14, 16–17, press,
# faces and rims. These are visual families, not certified part substitutions.
WHEELS = {
    "R1H": Wheel(
        value("rim", "in"),
        value("rimWidth", "in"),
        value("tire", "mm"),
        60,
        "five-spoke",
        "painted",
        "9598666",
    ),
    "R1U": Wheel(17, 8, 225, 55, "split five-spoke", "painted", "9598668"),
    "Q48": Wheel(18, 8, 235, 50, "ten-spoke", "painted", "23123754"),
    "PZJ": Wheel(18, 8, 235, 50, "ten-spoke", "machined", "23123760"),
    "Q68": Wheel(19, 8.5, 245, 45, "five-spoke", "machined", "9598210"),
}

DRIVE = {
    "LKW": ("2.5L", "6T40 MNH"),
    "LTG": ("2.0L Turbo", "6T70 M7W"),
    "LUK": ("2.4L eAssist", "6-speed MHH"),
}
SERIES = {
    "1FL": "1A",
    "1LS": "1B",
    "1LT": "1C",
    "2LT": "1E",
    "2SA": "1F",
    "3LT": "1G",
    "1LZ": "1H",
    "2LZ": "1J",
}


@dataclass(frozen=True)
class Application:
    code: str
    trim: str
    wheel: str
    engine: str
    fog: bool = False
    luxury: bool = False
    sunroof: bool = False
    package: str = ""

    @property
    def series(self):
        return SERIES[self.code.split("-")[0]]

    @property
    def cabin(self):
        ls = self.code in ("1LS", "1FL")
        manual = ls or self.code.startswith("1LT")
        return {
            "upholstery": "cloth" if ls else "leather" if self.luxury else "premium",
            "media": "cd" if ls else "touch",
            "climate": "single" if manual else "dual",
            "driverSeat": "vertical" if self.code in ("1LS", "1FL", "1LT") else "power",
            "passengerSeat": "power" if self.luxury else "vertical",
            "accessory": "outlet" if self.code == "2LZ-EE" else "bare",
            "rimCover": "molded" if manual else "wrapped",
            "meters": {"LKW": "stopStart", "LTG": "turbo", "LUK": "assist"}[self.engine],
        }

    @property
    def equipment(self):
        # Only one alternative is allowed per named slot. The package choices
        # are explicit and don't change the default equipment of any trim.
        ls = self.code in ("1LS", "1FL")
        return {
            "wheels": self.wheel,
            "tires": str(WHEELS[self.wheel].inches),
            "lamps": "reflector" if self.code == "1LS" else "projector",
            "mirrors": "black" if ls else "indicator",
            "inserts": "roundFog" if self.fog else "blank",
            "handles": "chrome" if self.luxury else "paint",
            "rearLights": "led" if self.luxury else "bulb",
            "valance": "brightTips" if self.luxury else "plain",
            "roof": "sunroof" if self.sunroof else "steel",
            "legend": "LS" if ls else "LTZ" if self.luxury else "ECO" if self.engine == "LUK" else "LT",
            "badge": {"LTG": "turbo", "LKW": "ecoLeft", "LUK": "ecoRight"}[self.engine],
            "camera": "camera" if self.package else "standard",
            "molding": "molding" if self.code == "1LT-PC" else "bare",
            **self.cabin,
        }

    @property
    def summary(self):
        features = [WHEELS[self.wheel].label]
        if self.code == "1LS":
            features.extend(("black mirrors", "reflector headlamps"))
        elif self.code == "1FL":
            features.extend(
                (
                    "fleet guide projector lamps",
                    "black mirror estimate",
                    "16″ LS face reference, QW0 identity open",
                )
            )
        else:
            features.extend(("body-color signal mirrors", "projector headlamps"))
        features.append("fog lamps" if self.fog else "blank corner inserts")
        if self.luxury:
            features.extend(("bright pulls", "LED tail lamps", "bright outlets"))
        if self.sunroof:
            features.append("closed sunroof")
        if self.package:
            features.append(self.package)
        if self.engine == "LUK":
            features.append("limited-run reference with unconfirmed wheel face and equipment")
        features.extend(
            (
                {"cloth": "cloth", "premium": "premium cloth", "leather": "leather-appointed seats"}[
                    self.cabin["upholstery"]
                ],
                "CD radio" if self.cabin["media"] == "cd" else "7″ MyLink",
                "single-zone" if self.cabin["climate"] == "single" else "dual-zone",
            )
        )
        return ", ".join(features)


# US retail LS first. All eight US series in the MY14 VIN card plus two
# explicitly selected packages. Fleet and eAssist have distinct caveats.
APPLICATIONS = (
    Application("1LS", "LS · 1LS", "R1H", "LKW"),
    Application("1FL", "LS · 1FL Fleet", "R1H", "LKW"),
    Application("1LT", "LT · 1LT", "R1H", "LKW"),
    Application("2LT", "LT · 2LT", "Q48", "LKW", fog=True),
    Application("3LT", "LT · 3LT Turbo", "Q48", "LTG", fog=True),
    Application("1LZ", "LTZ · 1LZ", "PZJ", "LKW", fog=True, luxury=True),
    Application("2LZ", "LTZ · 2LZ Turbo", "PZJ", "LTG", fog=True, luxury=True, sunroof=True),
    Application("2SA", "ECO · 2SA eAssist", "R1U", "LUK", fog=True),
    Application("1LT-PC", "LT · 1LT Power Convenience", "R1U", "LKW", package="Power Convenience"),
    Application(
        "2LZ-EE",
        "LTZ · 2LZ Electronics",
        "Q68",
        "LTG",
        fog=True,
        luxury=True,
        sunroof=True,
        package="Electronics and Entertainment",
    ),
)
