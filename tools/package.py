"""Assemble only named assets and read every file back before delivery."""

import hashlib
import json
import tempfile
import zipfile
from pathlib import Path


def archive(destination, files):
    """Map POSIX names to Path or bytes. Deny absolute, parent and hidden paths."""
    data = {}
    for name, value in sorted(files.items()):
        if (
            not name
            or "\\" in name
            or ":" in name
            or any(not p or p.startswith(".") for p in name.split("/"))
        ):
            raise ValueError(f"Bad package path {name}")
        data[name] = value.read_bytes() if isinstance(value, Path) else value
    if len({s.lower() for s in data}) != len(data):
        raise ValueError("Conflicting paths on Windows")
    checksum = "".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n, b in data.items())
    data["SHA256SUMS.txt"] = checksum.encode("ascii")
    destination.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(delete=False, dir=destination.parent) as file:
        temp = Path(file.name)
    try:
        with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED, compresslevel=7) as z:
            for name, b in data.items():
                info = zipfile.ZipInfo(name, date_time=(2026, 12, 28, 12, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                z.writestr(info, b)
        with zipfile.ZipFile(temp) as z:
            if set(z.namelist()) != set(data) or any(z.read(n) != v for n, v in data.items()):
                raise ValueError("Package readback failed")
        temp.replace(destination)
    finally:
        temp.unlink(missing_ok=True)
    print(destination.name, len(data), destination.stat().st_size)


def hardware_files(bundle, folder):
    source = Path(__file__).resolve().parents[1] / "hardware"
    records = json.loads((folder / "parts.json").read_text("utf8"))
    checks = json.loads((folder / "CAD-checks.json").read_text("utf8"))
    if not records["parts"] or set(checks) != {r["id"] for r in records["parts"]}:
        raise ValueError("Mismatched verification report")
    bundle["Hardware/README.md"] = source / "README.md"
    for name in ["parts.py", "catalog.json", "solid.py", "build.py", "verify.py", "plate.py", "requirements.txt"]:
        bundle["Hardware/Source/" + name] = source / name
    for name in ["parts.json", "parts.csv", "CAD-checks.json"]:
        bundle["Hardware/" + name] = folder / name
    for row in records["parts"]:
        if row["file"] != "STEP/" + row["id"] + ".step":
            raise ValueError(row["id"])
        path = folder / row["file"]
        blob = path.read_bytes()
        result = checks[row["id"]]
        if hashlib.sha256(blob).hexdigest() != row["sha256"] or not result["valid"] or result["solids"] != 1:
            raise ValueError(f"Invalid or stale solid {path.name}")
        if b"ISO-10303-21;" not in blob or b"MANIFOLD_SOLID_BREP" not in blob:
            raise ValueError(f"Missing analytic STEP solid {path.name}")
        bundle["Hardware/" + row["file"]] = blob
    return bundle


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("generated_folder", type=Path)
    parser.add_argument("output_folder", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    notices = {name: root / name for name in ("LICENSE", "NOTICE")}
    archive(args.output_folder / "Metric-Hardware-01.zip", hardware_files(notices, args.generated_folder))
