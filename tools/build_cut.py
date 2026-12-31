"""Build a local Stock and Cut review. The standard downloads stay stock-only."""
import argparse
from pathlib import Path

from build_app import ROOT, deliver, generate, model_pin, reviewed_cut
from build_stock import inspect
from package import archive

NOTES = """REVision  /  1997 Buick Riviera  /  Cut appearance study

Local review copy. Publication and redistribution terms remain open.
The separate ZIP supplies geometry for tools/build_cut.py. Use the standard
stock ZIP for Windows. The offline review HTML already contains both styles.

In Garage choose either US 1997 Riviera trim. Stock includes the front carrier,
Riviera script plate and screws. Clear Front display plate to hide them.
Select Cut for the short bumpers, associated trim, mirror signals and deck.
The study retains stock wheels. Use Body study for layer isolation and GLB.
Download full sized version continues to save the original stock ZIP.

Design reference
sqrivi's front and rear bumper project on Riviera Performance
https://rivperformance.editboard.com/t5729-write-up-front-rear-bumper-modification

REVision independently modeled the visible appearance from reference images.
No source photos, forum text or third-party model files are included.
The credit identifies the reference only. No endorsement is implied.
The geometry retains the original 642,312 modeled quads. Display lighting is
interpolated from earlier samples on the same panels. The 1997 host is a
reference. Dimensions, mounts, clearances and impact performance are unverified.
This study provides no instructions for changing a vehicle or its crash structure.
"""


def build(assets, output, modules, stock, cradle, cut):
    pair = ((cut / "cut.json").read_bytes(), (cut / "cut.gz").read_bytes())
    reviewed_cut(*pair)
    if output.exists():
        raise FileExistsError("Choose a fresh folder for the Cut review")
    raw, index = generate(assets, None, modules, offline_stock=(stock, cradle), cut_review=pair)
    inspect(raw, model_pin(), cut_review=pair)
    output.mkdir(parents=True, exist_ok=False)
    deliver(output / "REVision-Cut-Review.html", raw, index)
    notes = NOTES.encode("utf8")
    (output / "READ-ME.txt").write_bytes(notes)
    archive(output / "Riviera-1997-Cut-Review.zip", {
        "geometry/cut.json": pair[0],
        "geometry/cut.gz": pair[1],
        "READ-ME.txt": notes,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path, help="Folder with checked hardware/ inputs")
    parser.add_argument("output", type=Path, help="New folder for the local review")
    parser.add_argument("stock", type=Path, help="The original Riviera-1997-Full.zip")
    parser.add_argument("cradle", type=Path, help="Folder containing chassis.json and chassis.gz")
    parser.add_argument("cut", type=Path, help="Folder containing the standalone cut.json and cut.gz")
    parser.add_argument("--modules", type=Path, default=ROOT / "node_modules")
    args = parser.parse_args()
    build(args.assets, args.output, args.modules, args.stock, args.cradle, args.cut)
