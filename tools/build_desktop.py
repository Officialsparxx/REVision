"""Build the portable Windows x64 viewer from Core and an explicit model pin."""
import argparse
import base64
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

from build_app import ROOT, deliver, generate, model_pin
from package import archive


SDK_VERSION = "1.0.4370.26"
# NuGet catalog packageHash, checked before extracting the compiler references.
SDK_SHA512 = "6y+vmgBDP/1YeSZiQt9JRSj3w5ffdiL/uu/SwIQ3hSgyvqcnRGunhOvwGGG5WOrDp150G6MP8JjRG8AtW5FZ5w=="
DEFAULT_SDK = Path.home() / ".nuget/packages/microsoft.web.webview2" / SDK_VERSION / (
    "microsoft.web.webview2." + SDK_VERSION + ".nupkg"
)
MANAGED = ("Microsoft.Web.WebView2.Core.dll", "Microsoft.Web.WebView2.WinForms.dll")
APP_NAME = "REVision-Windows-x64"


def pin_bytes(pin):
    return ("\n".join(str(pin.get(k, "")) for k in ("filename", "bytes", "sha256", "url")) + "\n").encode("ascii")


def compiler():
    return Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"


def sdk_files(package, folder):
    contents = package.read_bytes()
    if hashlib.sha512(contents).digest() != base64.b64decode(SDK_SHA512):
        raise ValueError("Unexpected WebView2 SDK. Use the pinned NuGet package in docs/desktop.md.")
    paths = {"lib/net462/" + name: name for name in MANAGED}
    paths.update({
        "runtimes/win-x64/native/WebView2Loader.dll": "WebView2Loader.dll",
        "LICENSE.txt": "WebView2-LICENSE.txt",
        "NOTICE.txt": "WebView2-NOTICE.txt",
    })
    with zipfile.ZipFile(io.BytesIO(contents)) as sdk:
        for member, name in paths.items():
            (folder / name).write_bytes(sdk.read(member))


def build(assets, destination, modules, sdk):
    pin = model_pin()
    target = destination / APP_NAME
    target.mkdir(parents=True, exist_ok=False)
    sdk_files(sdk, target)
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        viewer, record = temp / "viewer.html", temp / "model.pin"
        raw, index = generate(assets, None, modules, desktop=pin)
        if set(key for key in index if not key.startswith("step-")) != {"hardware"}:
            raise ValueError("Only Core assets belong in the desktop shell")
        deliver(viewer, raw, index)
        record.write_bytes(pin_bytes(pin))
        exe = target / "REVision.exe"
        source = ROOT / "desktop"
        subprocess.run([
            str(compiler()), "/nologo", "/platform:x64", "/target:winexe", "/optimize+", "/warnaserror+",
            "/reference:System.Net.Http.dll", "/reference:System.IO.Compression.dll",
            *("/reference:" + str(target / name) for name in MANAGED),
            "/win32manifest:" + str(source / "REVision.manifest"),
            "/resource:" + str(viewer) + ",viewer.html", "/resource:" + str(record) + ",model.pin",
            "/out:" + str(exe), str(source / "Program.cs"), str(source / "ModelStore.cs"),
        ], check=True)
        image = exe.read_bytes()
        if not image.startswith(b"MZ") or image.count(raw) != 1 or image.count(pin_bytes(pin)) != 1:
            raise ValueError("Embedded app or model pin changed during compilation")
        for path in (os.environ.get("USERPROFILE"), str(assets), str(ROOT), str(temp)):
            if path and any(path.encode(enc) in image for enc in ("utf8", "utf-16-le")):
                raise ValueError("Unexpected local build path in executable")
    (target / "Three-LICENSE.txt").write_bytes((modules / "three/LICENSE").read_bytes())
    notices = ("CREDITS.md", "LICENSE", "NOTICE")
    for name in notices:
        (target / name).write_bytes((ROOT / name).read_bytes())
    instructions = (
        "Extract all files together and open REVision.exe. Windows x64 with WebView2 is required.\n"
        "Browse vehicles, compare dimensions and design parts without downloading a car.\n"
        "For optional 3D, open Garage > Model library > Downloads and find the 1997 Buick Riviera. "
        + ("Select Download full sized version to install the verified model.\n" if pin.get("url") else
           "For offline installation put " + pin["filename"] + " beside REVision.exe and use the model button.\n")
        + "Both engine choices share one stock package. Installed models stay in %LOCALAPPDATA%\\REVision\\Models.\n"
        "No sign-in is needed. The model and its estimated geometry are for study, not a guarantee of fit.\n"
        "For questions and discussion, open About and choose REVision and WRAITH Facebook group.\n"
        "Project and checks at https://github.com/Officialsparxx/REVision\n"
    )
    (target / "START-HERE.txt").write_text(instructions, encoding="utf8")
    names = (*MANAGED, "WebView2Loader.dll", "WebView2-LICENSE.txt", "WebView2-NOTICE.txt",
             "Three-LICENSE.txt", *notices, "START-HERE.txt", "REVision.exe")
    # A ZIP beside the executable can serve as an offline source, never a release input.
    archive(destination / (APP_NAME + ".zip"), {APP_NAME + "/" + name: target / name for name in names})
    print("Desktop mode", "GitHub and offline" if pin.get("url") else "offline ZIP", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("assets", type=Path, help="Folder containing the checked hardware/ inputs")
    parser.add_argument("output", type=Path, help="Fresh staging directory")
    parser.add_argument("--modules", type=Path, default=ROOT / "node_modules")
    parser.add_argument("--sdk", type=Path, default=DEFAULT_SDK)
    args = parser.parse_args()
    build(args.assets.resolve(), args.output.resolve(), args.modules.resolve(), args.sdk.resolve())
