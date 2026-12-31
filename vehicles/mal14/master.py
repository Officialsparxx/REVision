"""Single source of geometry for the native surfaces, Garage and Blender."""

from .body import sheet
from .cluster import cluster
from .cockpit import cockpit
from .console import console
from .door_cards import door_cards
from .fascia import fascia
from .footwell import footwell
from .geometry import Model
from .glass import greenhouse
from .headunit import headunit
from .overhead import overhead
from .rear import tail
from .seating import seating
from .steering import steering
from .trim import trim
from .wheels import wheels

EXTERIOR = (sheet, greenhouse, wheels, fascia, tail, trim)
CABIN = (seating, door_cards, footwell, console, cockpit, headunit, steering, cluster, overhead)

PREMIUM = {
    "cloth": "premium",
    "bolster": "vinyl",
    "sideTrim": "piping",
    "thread": "titanium",
    "titanium": "vinyl",
}
LEATHER = {
    "cloth": "leather",
    "bolster": "vinyl",
    "sideTrim": "softEdge",
    "thread": "weave",
    "titanium": "leather",
}


def assign_finishes(rows):
    # Share identical control nets and topology. Only the selected finish
    # changes on the pulls, mirror cap and ten-spoke wheel. The signal
    # lens is additional geometry on the body-color mirror.
    for item, _, _ in rows:
        key = item["slot"]
        mat = item["material"]
        if key == "rimCover" and item["choice"] == "molded":
            item["finishes"] = {"molded": mat, "wrapped": "leather"}
        # Every material row of the part shares the same selection.
        if key == "shell" and item["layer"] in {
            "headrests",
            "frontSeats",
            "backSeat",
            "console",
            "carpet",
            "parcel",
            "frontCards",
            "rearCards",
            "pillars",
        }:
            item.update(
                slot="upholstery",
                choice="cloth",
                finishes={"cloth": mat, "premium": PREMIUM.get(mat, mat), "leather": LEATHER.get(mat, mat)},
            )
            if item["part"] == "tunnel.top":
                item["finishes"].update(premium="brushed", leather="accent")
        if key == "handles":
            item["finishes"] = {"paint": mat, "chrome": "polish"}
        if key == "mirrors" and item["choice"] == "black":
            item["finishes"] = {"black": mat, "indicator": "pearl"}
        if key == "wheels" and item["choice"] == "Q48":
            finish = mat
            if ".face." in item["part"] or ".spokeFillets." in item["part"] or ".lip." in item["part"]:
                finish = "milled"
            if ".spokeReturns." in item["part"] or ".lugRim." in item["part"]:
                finish = "pocket"
            item["finishes"] = {"Q48": mat, "PZJ": finish}
    return rows


def build():
    model = Model()
    for component in EXTERIOR + CABIN:
        component(model)
    return assign_finishes(list(model.rows()))


def active(item, application):
    selected = application.equipment.get(item["slot"], "common")
    return item["choice"] == selected or selected in item.get("finishes", {})
