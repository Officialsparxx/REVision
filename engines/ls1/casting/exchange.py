"""Staged, independent CAD exports. A directory is reusable only after all checks."""

import json
import math
import re
from dataclasses import asdict
from hashlib import sha256
from itertools import combinations
from pathlib import Path

from cad import EPS_MM, elements, require, round_trip
from OCP.BRep import BRep_Builder
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepTools import BRepTools
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.STEPCAFControl import STEPCAFControl_Reader, STEPCAFControl_Writer
from OCP.TCollection import TCollection_ExtendedString as Text
from OCP.TDataStd import TDataStd_Name as Name
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopoDS import TopoDS, TopoDS_Shape
from OCP.XCAFDoc import XCAFDoc_DocumentTool

from .kernel import bounds, common
from .layout import INSTANCES, MASTERS, RECIPES, location
from .measure import inspect

ROOT = Path(__file__).resolve().parent
NAME = "LS1-F-body-study"
WARNING = "Estimated reconstruction. Stock placement and physical fit unresolved."
LIMIT = 0.0001  # Common volume numerical threshold in cubic millimetres.


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    payload = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(payload + "\n")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fingerprint(group):
    """Guard against stale staged geometry after a shared edit."""
    paths = [ROOT.parent / k for k in ("study.py", "cad.py", "core.json")]
    paths.extend(ROOT / k for k in ("layout.py", "datums.py", "kernel.py", "measure.py"))
    paths.append(ROOT / ({"sump": "pan", "housing": "bell"}.get(group, group) + ".py"))
    return {p.name: digest(p) for p in paths}


def check_recipes(folder):
    """Reject mismatches before mixing current datums with a staged STEP."""
    for group in RECIPES:
        saved = read_json(folder / group / "verified.json")
        require(saved["inputs"] == fingerprint(group), f"Changed {group} geometry source")


def read_native(path):
    shape = TopoDS_Shape()
    ok = BRepTools.Read_s(shape, str(path), BRep_Builder())
    require(ok and not shape.IsNull(), f"Could not reopen {path.name}")
    return shape


def single(shape):
    items = list(elements(shape, TopAbs_SOLID))
    require(len(items) == 1 and BRepCheck_Analyzer(shape).IsValid(), "Invalid part")
    return TopoDS.Solid_s(items[0])


def compare(label, expected, actual):
    delta = max(abs(a - b) for a, b in zip(expected["boundsMM"], actual["boundsMM"], strict=True))
    require(delta < EPS_MM, f"{label} bounds changed by {delta} mm")
    change = abs(actual["volumeMM3"] / expected["volumeMM3"] - 1)
    require(change < 1e-6, f"{label} relative volume change {change}")
    return {"maxBoundsErrorMM": delta, "relativeVolumeError": change}


def build_group(base, group):
    folder = base / group
    folder.mkdir(parents=True, exist_ok=False)
    data = {"warning": WARNING, "inputs": fingerprint(group), "masters": {}, "instances": {}}
    for key, make in RECIPES[group].items():
        print(f"Building {key}", flush=True)
        model = single(make())
        native, product = folder / (key + ".brep"), folder / (key + ".step")
        require(BRepTools.Write_s(model, str(native)), "Failed saving native shape")
        restored = single(read_native(native))
        instances = [r for r in INSTANCES if r.master == key]

        def check(shape):
            return {r.key: inspect(r.key, r.placed(shape)) for r in instances}

        original = check(model)
        result = round_trip(product, restored, check, description="LS1 " + WARNING)
        data["masters"][key] = {"brep": digest(native), "step": digest(product)}
        for inst in instances:
            k = inst.key
            delta_b = compare(k, original[k], result["native"][k])
            delta_s = compare(k, original[k], result["reopened"][k])
            data["instances"][k] = {
                **asdict(inst),
                "native": original[k],
                "brepCheck": delta_b,
                "stepCheck": delta_s,
            }
            print(f"{k}   {original[k]['faces']} faces, {original[k]['bores']} cylinder checks", flush=True)
    require(data["inputs"] == fingerprint(group), "Recipe changed during export")
    write_json(folder / "verified.json", data)


def load_parts(base, groups=tuple(RECIPES)):
    parts, rows = {}, {}
    for group in groups:
        folder = base / group
        data = read_json(folder / "verified.json")
        require(data["inputs"] == fingerprint(group), f"Stale {group} checkpoint")
        for name in RECIPES[group]:
            sources = data["masters"][name]
            for ext in ("step", "brep"):
                path = folder / (name + "." + ext)
                require(digest(path) == sources[ext], f"Changed component {path.name}")
            parts[name] = single(read_native(folder / (name + ".brep")))
        rows.update(data["instances"])
    return parts, rows


def carry_unchanged(base, previous, skip=None):
    """Seed a new revision from fully verified, byte-matching part groups."""
    import shutil

    previous = previous.resolve(strict=True)
    require(not base.exists(), "Destination already exists")
    require(not base.resolve().is_relative_to(previous), "Use a sibling revision")
    base.mkdir(parents=True)
    for group, recipe in RECIPES.items():
        if group == skip:
            continue
        manifest = previous / group / "verified.json"
        if not manifest.is_file() or read_json(manifest)["inputs"] != fingerprint(group):
            print("Rebuild required:", group, flush=True)
            continue
        load_parts(previous, (group,))
        dest = base / group
        dest.mkdir()
        files = [name + suffix for name in recipe for suffix in (".brep", ".step")]
        for file in [*files, "verified.json"]:
            src = previous / group / file
            with src.open("rb") as stream, (dest / file).open("xb") as target:
                shutil.copyfileobj(stream, target)
            require(digest(src) == digest(dest / file), f"Copy failed for {file}")
        load_parts(base, (group,))
        print("Unchanged:", group, flush=True)


def document():
    doc = TDocStd_Document(Text("BinXCAF"))
    return doc, XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())


def label_of(node):
    attribute = Name()
    require(node.FindAttribute(Name.GetID_s(), attribute), "Missing part name")
    return attribute.Get().ToExtString()


def save_step(dest, parts):
    """Keep shared designs as assembly references with independent placements."""
    doc, tool = document()
    root = tool.NewShape()
    Name.Set_s(root, Text(NAME + " - estimated geometry and positions"))
    labels = {}
    for inst in INSTANCES:
        if inst.master not in labels:
            definition = tool.AddShape(parts[inst.master], False)
            Name.Set_s(definition, Text(inst.master))
            labels[inst.master] = definition
        child = tool.AddComponent(root, labels[inst.master], location(inst.matrix))
        Name.Set_s(child, Text(inst.key + " / " + inst.label))
    tool.UpdateAssemblies()
    writer = STEPCAFControl_Writer()
    writer.SetNameMode(True)
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    require(writer.Transfer(doc), "STEP assembly transfer failed")
    require(writer.Write(str(dest)) == IFSelect_RetDone, "STEP assembly write failed")
    header, split, data = dest.read_bytes().partition(b"DATA;")
    entry = (
        f"FILE_NAME('{dest.name}','2026-12-31T00:00:00',('REVision'),('REVision'),'OCCT','LS1 {WARNING}','');"
    )
    header, n = re.subn(rb"FILE_NAME\(.*?\);", entry.encode("ascii"), header, flags=re.S)
    require(n == 1 and split and data, "Unexpected STEP header")
    require(b"SI_UNIT(.MILLI.,.METRE.)" in data.replace(b" ", b""), "Expected millimetres")
    dest.write_bytes(header + split + data)


def reopen_step(path):
    doc, tool = document()
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    require(reader.ReadFile(str(path)) == IFSelect_RetDone and reader.Transfer(doc), "Assembly reader failed")
    roots, children = TDF_LabelSequence(), TDF_LabelSequence()
    tool.GetFreeShapes(roots)
    require(roots.Length() == 1, "Expected a single assembly")
    root = roots.Value(1)
    require(tool.GetComponents_s(root, children), "Missing assembly references")
    active = {inst.key: inst for inst in INSTANCES}
    placed = {}
    definitions = {}
    errors = []
    for i in range(1, children.Length() + 1):
        ref, part = children.Value(i), TDF_Label()
        require(tool.GetReferredShape_s(ref, part), "No referred part")
        name = label_of(ref)
        key, sep, desc = name.partition(" / ")
        require(key in active, f"Unknown or duplicated instance {name}")
        inst = active.pop(key)
        require(sep and desc == inst.label and label_of(part) == inst.master, f"Wrong name for {key}")
        if inst.master in definitions:
            require(definitions[inst.master].IsEqual(part), f"Duplicated design {inst.master}")
        definitions[inst.master] = part
        move = tool.GetLocation_s(ref).Transformation()
        error = max(abs(move.Value(i + 1, j + 1) - inst.matrix[i][j]) for i in range(3) for j in range(4))
        require(error < 1e-6, f"Assembly placement error {key}")
        errors.append(error)
        placed[key] = single(tool.GetShape_s(ref))
    require(not active and set(definitions) == set(MASTERS), "Missing CAD components")
    body = tool.GetShape_s(root)
    require(len(list(elements(body, TopAbs_SOLID))) == len(INSTANCES), "Unexpected solid count")
    return placed, {
        "instances": len(placed),
        "masters": len(definitions),
        "boundsMM": list(bounds(body)),
        "maxMatrixError": max(errors),
    }


def assembly(base):
    parts, rows = load_parts(base)
    step = base / (NAME + ".step")
    require(not step.exists(), "Assembly already exists")
    save_step(step, parts)
    imported, totals = reopen_step(step)
    for key, solid in imported.items():
        actual = inspect(key, solid)
        rows[key]["assemblyCheck"] = compare(key, rows[key]["native"], actual)
    totals.update({"warning": WARNING, "sha256": digest(step), "parts": rows, "hostTransform": None})
    write_json(base / "step-checks.json", totals)
    print(f"Reopened {len(imported)} solids, {len(parts)} definitions", flush=True)


def inspect_contacts(placed):
    """Reject positive common volume. Include enclosed and tangent cases."""
    from .measure import volume

    boxes = {k: bounds(s) for k, s in placed.items()}
    checked = {}
    for a, b in combinations(placed, 2):
        u, v = boxes[a], boxes[b]
        if any(u[i + 3] + EPS_MM < v[i] or v[i + 3] + EPS_MM < u[i] for i in range(3)):
            continue
        intersection = common(placed[a], placed[b])
        solids = list(elements(intersection, TopAbs_SOLID))
        require(BRepCheck_Analyzer(intersection).IsValid(), f"Invalid common {a}/{b}")
        mm3 = sum(abs(volume(s)) for s in solids)
        require(math.isfinite(mm3), f"Unexpected common volume {a}/{b}")
        checked[a + " / " + b] = mm3
        if mm3 > LIMIT:
            print(f"{a} / {b}   {mm3:.6g} mm^3", flush=True)
            for s in solids[:5]:
                print("   ", [round(v, 3) for v in bounds(s)], flush=True)
    return {
        "candidatePairs": len(placed) * (len(placed) - 1) // 2,
        "evaluated": len(checked),
        "thresholdMM3": LIMIT,
        "commonVolumeMM3": checked,
    }


def contacts(base):
    parts, rows = load_parts(base)
    step = base / (NAME + ".step")
    info = read_json(base / "step-checks.json")
    require(digest(step) == info["sha256"], "Changed STEP file")
    models = {inst.key: inst.placed(parts[inst.master]) for inst in INSTANCES}
    result = {"warning": WARNING, "sha256": info["sha256"]}
    for group in ("native", "reopened"):
        print(f"Checking {group} contacts", flush=True)
        if group == "reopened":
            models, _ = reopen_step(step)
        result[group] = inspect_contacts(models)
        observed = result[group]["commonVolumeMM3"]
        require(max(observed.values()) <= LIMIT, "Parts intersect")
        print(f"{group}   {len(observed)} direct pairs, max {max(observed.values())} mm^3", flush=True)
    write_json(base / "contacts.json", result)


def seats(base):
    from .seats import inspect as inspect_seats

    check_recipes(base)
    info = read_json(base / "step-checks.json")
    source = base / (NAME + ".step")
    require(info["sha256"] == digest(source), "STEP changed")
    placed, _ = reopen_step(source)
    checks = inspect_seats(placed)
    for row in checks["joints"]:
        require(row["landSamples"] > 0, f"No sampled contact on {row['parts']} at {row['centerMM']}")
        require(row["blocked"] == 0, f"Blocked {row['joint']} on {row['parts']} at {row['centerMM']}")
    checks.update({"sha256": info["sha256"], "warning": WARNING})
    print(f"Tested {len(checks['joints'])} interface locations")
    write_json(base / "seats.json", checks)
