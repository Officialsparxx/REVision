"""Check a trusted, locally built Windows preview ZIP in a fresh WebView2 profile."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_app import model_pin
from build_desktop import APP_NAME, MANAGED, compiler, pin_bytes


def check(package, source):
    pin = model_pin()
    names = sorted((*MANAGED, "WebView2Loader.dll", "WebView2-LICENSE.txt", "WebView2-NOTICE.txt",
                    "Three-LICENSE.txt", "CREDITS.md", "START-HERE.txt", "REVision.exe"))
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        with zipfile.ZipFile(package) as archive:
            expected = [APP_NAME + "/" + name for name in names]
            if archive.namelist() != expected + ["SHA256SUMS.txt"]:
                raise ValueError("Unexpected Windows package contents")
            hashes = []
            for name, key in zip(names, expected):
                payload = archive.read(key)
                if name == "REVision.exe" and payload.count(pin_bytes(pin)) != 1:
                    raise ValueError("The Windows build does not contain the reviewed model pin")
                (folder / name).write_bytes(payload)
                hashes.append(hashlib.sha256(payload).hexdigest() + "  " + key + "\n")
            if archive.read("SHA256SUMS.txt") != "".join(hashes).encode("ascii"):
                raise ValueError("Windows package checksums do not match")
        if source:
            shutil.copyfile(source, folder / pin["filename"])
        exe = folder / "window-check.exe"
        subprocess.run([
            str(compiler()), "/nologo", "/platform:x64", "/target:exe", "/warnaserror+",
            *("/reference:" + str(folder / name) for name in MANAGED),
            "/out:" + str(exe), str(ROOT / "tests/desktop_window.cs")
        ], check=True)
        env = os.environ.copy()
        env["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = (
            "--disable-gpu --disable-gpu-compositing --disable-webgl --disable-webgl2 "
            "--disable-software-rasterizer --disable-accelerated-2d-canvas "
            "--disable-background-networking --disable-extensions --no-first-run --renderer-process-limit=1"
        )
        result = subprocess.run([str(exe)], cwd=folder, env=env)
        # Give WebView2 time to close its transient profile handles.
        time.sleep(2)
        result.check_returncode()
        files = list((folder / "test-profile/Models").rglob("*.*"))
        expected_path = folder / "test-profile/Models" / pin["sha256"] / pin["filename"]
        if files != [expected_path]:
            raise ValueError("Unexpected installed files")
        with expected_path.open("rb") as model:
            if hashlib.file_digest(model, "sha256").hexdigest() != pin["sha256"]:
                raise ValueError("Installed file did not match the published model")
        print("Verified Windows bundle, installed ZIP and per-profile storage.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("windows_zip", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--stock", type=Path, help="Use this stock ZIP beside the executable")
    group.add_argument("--live", action="store_true", help="Use the real GitHub transfer")
    args = parser.parse_args()
    check(args.windows_zip, args.stock)
