"""Read the shared native Series II and MN7 source without baking a new position.

The edited item here is the application list. A Riviera installation,
GT blower kit, alternate gearset or host connection isn't a W-car datum.
Keep the recorded source axes and relative placements as one rigid group.
"""

import json
from collections import defaultdict
from dataclasses import dataclass

import numpy as np

from tools.grand_prix_systems import POWER_LAYERS
from tools.grand_prix_systems import SERIES as NATIVE
from tools.grand_prix_systems import SERIES_TABLE as TABLE

from ..mesh import Mesh
from ..review.source_check import require
from .source import Surface, digest

META = "4a6d88cdaa9fe57743cb4c9bb28d67aa03b3410bb4d92ef93989a7f737d58479"
STOCK_DRIVE = {"pulley38", "belt38"}
# Author axes X left, Y aft, Z up. The source pavement, case output axis
# and GTP hub frame give a first registration. No scaling or deforming.
# Shared case drawing, engine-02, MN7 extension occurrence. Start from
# axle alignment. The rigid installation offsets below are estimates for
# cowl, pan and half-shaft comparison. They are not GM mounting datums.
CASE_YZ = (-1458.2921136829902, 325.4266327817983)
INSTALLATION = (-10.0, 0.0, -21.0)
TRANSLATION = (INSTALLATION[0], INSTALLATION[1] - CASE_YZ[0], INSTALLATION[2] - CASE_YZ[1])


def approved(info):
    # Keep the release-side catalog and authoring selection identical.
    keys = set(POWER_LAYERS)
    for key in keys:
        part = info[key]
        case = POWER_LAYERS[key] == "mn7"
        require(part["engine"] in {"both", "L67"}, key)
        require(part["use"] == ("transmission" if case else "engine"), key)
        require(
            part["layer"] == ("transmission" if case else "cover" if key == "coverL67" else "engine"), key
        )
    return keys


def material(key, base, label):
    if key == "coverL67" and label == "L67 cover • seven flutes":
        return "gpSignal"
    return "s2" + base


@dataclass
class Master:
    table: dict
    model: dict
    data: np.ndarray
    keys: set

    @classmethod
    def open(cls, native, geometry):
        buf, index, metadata = (
            native / "series-native.bin",
            native / "series-native.json",
            geometry / "series.json",
        )
        for path, expected in ((index, TABLE), (buf, NATIVE), (metadata, META)):
            require(digest(path) == expected, f"unexpected Series II file {path.name}")
        table, model = (json.loads(f.read_bytes()) for f in (index, metadata))
        require(table["edition"] == "engine-02" and table["sha256"] == NATIVE, "Series II edition")
        require(table["source"]["series"] == [model["geometrySha256"], META], "Series II metadata")
        require(table["frame"] == "[X,Z,-Y] mm in viewer axes, static vehicle origin", "Series II frame")
        require(buf.stat().st_size == table["bytes"], "Series II buffer length")
        keys = approved(model["components"])
        require(
            {"coverL67", "mainCase", "extensionL67", "block", "m90", *STOCK_DRIVE} <= keys,
            "expected stock supercharger drive, block and HD extension",
        )
        found = {row["group"].split("|")[-1] for row in table["entries"]}
        require(keys <= found, f"missing shared sources {keys - found}")
        return cls(table, model, np.memmap(buf, mode="r", dtype="u1"), keys)

    def pieces(self, names):
        for row_index, entry in enumerate(self.table["entries"]):
            application, use, key = entry["group"].split("|")
            if key not in names:
                continue
            info = self.model["components"][key]
            require((application, use) == ("s2." + info["engine"], info["use"]), key)
            for idx, piece in enumerate(entry["pieces"]):
                nv, nf, corners = (piece[k] for k in ("n", "f", "arity"))
                x, t, ao = (piece[k] for k in ("xyzOffset", "faceOffset", "aoOffset"))
                require(t == x + 24 * nv and ao == t + 4 * nf * corners, "Series II piece offsets")
                xyz = np.frombuffer(self.data, "<f8", nv * 3, x).reshape(-1, 3)
                faces = np.frombuffer(self.data, "<u4", nf * corners, t).reshape(-1, corners)
                light = np.frombuffer(self.data, "u1", nv, ao)
                yield key, entry["mat"], (row_index, idx), piece, xyz, faces, light

    def surfaces(self):
        """Consolidate draw calls with a reversible index shift. Keep every corner."""
        grouped = defaultdict(list)
        for key, mat, ref, piece, xyz, f, light in self.pieces(self.keys):
            code = material(key, mat, piece["name"])
            grouped[key, code, piece["arity"]].append((ref, piece, xyz, f, light))
        for (key, mat, _), group in sorted(grouped.items()):
            shift = 0
            p, indices, illumination, pieces = [], [], [], []
            for ref, piece, xyz, f, light in group:
                p.append(xyz[:, (0, 2, 1)] * [1, -1, 1])
                indices.append(f + shift)
                illumination.append(light)
                pieces.append([piece["name"], len(xyz), len(f), *ref, piece["dtype"]])
                shift += len(xyz)
            mesh = Mesh(np.vstack(p), None, np.vstack(indices))
            yield Surface("power." + key, mat, mesh, np.concatenate(illumination)), pieces

    def palette(self):
        return {"s2" + name: values[:3] for name, values in self.model["palette"].items()}

    def parts(self, studio):
        for key in sorted(self.keys):
            item = self.model["components"][key]
            group = POWER_LAYERS[key]
            sources = ["series", "mn7" if item["use"] == "transmission" else "l67"]
            note = item["summary"] + " Shared study. Grand Prix placement is estimated."
            if group == "wireGuide":
                note = (
                    "Comparison only. The master references 12171295. W L67 uses 12161306. "
                    "Circuit, grouping, clips and routing unverified."
                )
                sources.append("wiring")
            if key == "coverL67":
                note += " Red flute finish follows the 1997 sedan road test."
                sources.append("roadTest")
            studio.part("power." + key, item["name"], group, note, item["offset"], *sources)

    def port(self, key):
        port = self.model["ports"][key]
        require(port["part"] in self.keys, f"{key} is not an included powertrain port")
        return np.array(port["xyz"]) + TRANSLATION

    def feature(self, part, name):
        """Collect one source feature in the installed frame for an attachment check."""
        require(part in self.keys, part)
        batches = [xyz for _, _, _, piece, xyz, _, _ in self.pieces({part}) if piece["name"] == name]
        require(bool(batches), f"No feature {part}, {name}")
        return np.vstack(batches)[:, (0, 2, 1)] * [1, -1, 1] + TRANSLATION

    def limits(self, names, individual=False):
        merged = defaultdict(list)
        for part, _, _, piece, xyz, _, _ in self.pieces(names):
            name = part + (" " + piece["name"] if individual else "")
            merged[name].append(xyz[:, (0, 2, 1)] * [1, -1, 1] + TRANSLATION)
        for name, pieces in sorted(merged.items()):
            p = np.vstack(pieces)
            yield name, np.array([p.min(axis=0), p.max(axis=0)])
