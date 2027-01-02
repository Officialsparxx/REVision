"""Build one off-car BR55034 visual reference in a fresh folder. See rotor.json."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PACKS = HERE.parents[1] / "packs"
STEP = "BR55034-front-visual-reference.step"


def recipe():
    """Read the shared replacement dimensions without loading a CAD kernel."""
    evidence = json.loads((HERE / "rotor.json").read_text(encoding="utf8"))
    ring = json.loads((PACKS / "brakes.json").read_text(encoding="utf8"))["BR55034"]
    fleet = json.loads((PACKS / "gm-3800.json").read_text(encoding="utf8"))
    gm = fleet["rotors"]["19202731"]
    links = {row["id"]: row["url"] for row in evidence["evidence"]}
    if (
        ring["axle"] != "front"
        or ring["type"] != "vented"
        or gm["axle"] != "front"
        or "18060640" not in gm["replaces"]
        or fleet["sources"][gm["source"]][1] != links["gm"]
        or fleet["sources"][ring["source"]][1] != links["catalog"]
    ):
        raise ValueError("Recheck the BR55034 and GM 19202731 cross-reference")
    dims = {row["id"]: row for row in evidence["dimensions"]}
    for key in ("outside", "inside", "height", "thickness", "centerBore", "boltDiameter", "holes"):
        expected_unit = "count" if key == "holes" else "mm"
        if dims[key]["unit"] != expected_unit or dims[key]["value"] != ring[key]:
            raise ValueError(f"BR55034 {key} differs from the evidence")
    if "boltCircle" in ring:
        raise ValueError("Reconcile the new catalog hole circle with the estimate")
    if dims["circle"]["status"] != "estimated" or dims["circle"]["unit"] != "mm":
        raise ValueError("Reassess the proposed rotor circle before changing its status or units")
    if dims["stockNew"]["unit"] != "in":
        raise ValueError("Expected the service manual's inch column")

    # The shared CAD routine calls its two friction-ring dimensions 'service'.
    # Both come from the replacement here. No as-built GM dimensions are implied.
    estimates = {k: dims[k]["value"] for k in ("wall", "web", "vanes", "vaneWidth", "edgeBreak")}
    return dict(
        axle="front",
        units="mm",
        datum=evidence["datum"],
        status=evidence["limitations"],
        scope=evidence["scope"],
        hostTransform=None,
        stockComparison=dict(
            newThickness_in=dims["stockNew"]["value"],
            difference_mm=round(ring["thickness"] - dims["stockNew"]["value"] * 25.4, 3),
            note="Nominal difference only. No factory casting or fit determination.",
        ),
        service=dict(diameter=ring["outside"], thickness=ring["thickness"]),
        replacement=dict(
            kit="BR55034",
            height=ring["height"],
            bore=ring["centerBore"],
            circle=dims["circle"]["value"],
            circleStatus=dims["circle"]["status"],
            hole=ring["boltDiameter"],
            count=ring["holes"],
        ),
        estimates=dict(neck=ring["inside"] / 2, plateRatio=0.32, **estimates),
    )


def design_id():
    digest = sha256(json.dumps(recipe(), sort_keys=True).encode())
    for path in (HERE / "rotor.py", HERE / "rotor.json", HERE.parent / "gp97/review/rotors.py"):
        digest.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


def write_reference(out, record, revision, step, construct, measure):
    """Keep the same independent STEP readback and full mesh path on either axle."""
    if out.exists():
        raise FileExistsError("Choose a fresh output directory")
    from vehicles.gp97.review import rotors as cad

    source = revision()
    axle = record["axle"]
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "rotor"
        stage.mkdir()
        solid = construct(cad, record)
        native = measure(cad, solid, record)
        path = stage / step
        cad.write_step(solid, path, personal=True)
        imported = cad.load_step(path)
        restored = measure(cad, imported, record)
        cad.require(abs(native["volume_mm3"] / restored["volume_mm3"] - 1) < 1e-8, "STEP volume changed")
        mesh = cad.tessellate(imported, stage / (axle + ".bin"))
        cad.require(source == revision(), "Brake sources changed during export")
        report = dict(
            recipe=record,
            source=source,
            step=step,
            stepSha256=sha256(path.read_bytes()).hexdigest(),
            native=native,
            imported=restored,
            **mesh,
        )
        (stage / (axle + ".json")).write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
        stage.rename(out)
    print(record["replacement"]["kit"], mesh, restored["maxNumericError_mm"])


def build(out):
    write_reference(out, recipe(), design_id, STEP,
                    lambda cad, spec: cad.make_rotor(spec),
                    lambda cad, solid, spec: cad.verify(solid, spec))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
