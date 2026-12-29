"""Non-rendering installation test. Only --live contacts the pinned GitHub asset."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_app import model_pin, reviewed_stock
from build_desktop import compiler, pin_bytes


def review(path, folder):
    models, blobs, tables, result = reviewed_stock(path)
    if any(not e["group"].startswith("s2.") for e in models["series"]["entries"]):
        raise ValueError("Unexpected powertrain input")
    for name in ("stock", "series"):
        (folder / (name + ".json")).write_bytes(tables[name])
        (folder / (name + ".gz")).write_bytes(blobs[name])
    print("Stock ZIP verified", result["bytes"], result["sha256"], flush=True)


def test(path, live):
    pin = model_pin()
    if live and not pin.get("url"):
        raise ValueError("No published URL in this catalog")
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        review(path, folder)
        record = folder / "model.pin"
        record.write_bytes(pin_bytes(pin))
        subprocess.run(["node", str(ROOT / "tests/desktop_library.mjs"), str(folder)], check=True)
        exe = folder / "verify.exe"
        subprocess.run([
            str(compiler()), "/nologo", "/target:exe", "/platform:x64", "/warnaserror+",
            "/reference:System.IO.Compression.dll", "/reference:System.Net.Http.dll", "/out:" + str(exe),
            str(ROOT / "desktop/ModelStore.cs"), str(ROOT / "tests/desktop_store.cs"),
        ], check=True)
        args = [str(exe), str(record), str(path), str(folder), str(folder)]
        subprocess.run(args + (["--live"] if live else []), check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("zip", type=Path)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    test(args.zip.resolve(), args.live)
