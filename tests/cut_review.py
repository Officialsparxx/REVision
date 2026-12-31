"""Compare a Cut review to its stock-only control without launching either viewer."""
import argparse
import json
import sys
import zipfile
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_app import generate, model_pin, reviewed_cut
from build_cut import NOTES
from build_stock import inspect
from release import embedded


def rejected(function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("Accepted an incompatible edition or changed model")


def archive_pair(folder):
    filename = folder / "Riviera-1997-Cut-Review.zip"
    names = ["READ-ME.txt", "geometry/cut.gz", "geometry/cut.json"]
    with zipfile.ZipFile(filename) as archive:
        if archive.namelist() != names + ["SHA256SUMS.txt"]:
            raise AssertionError("The add-on must include only its geometry, credit and checksums")
        files = {name: archive.read(name) for name in names}
        checks = "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in files.items())
        if archive.read("SHA256SUMS.txt") != checks.encode("ascii"):
            raise AssertionError("Unexpected ZIP checksums")
    if files["READ-ME.txt"] != NOTES.encode("utf8") or (folder / "READ-ME.txt").read_bytes() != files["READ-ME.txt"]:
        raise AssertionError("The reference and limitations are missing or changed")
    return files["geometry/cut.json"], files["geometry/cut.gz"]


def manifest(raw):
    start = raw.index(b'id="content">') + len(b'id="content">')
    return json.loads(raw[start:raw.index(b"</script>", start)])


def check(stock, folder):
    table, blob = pair = archive_pair(folder)
    meta, _ = reviewed_cut(*pair)
    rejected(reviewed_cut, table + b" ", blob)
    rejected(reviewed_cut, table, blob + b"extra")
    rejected(generate, None, None, None, cut_review=pair)
    rejected(generate, None, True, None, offline_stock=(None, None), cut_review=pair)
    pin = model_pin()
    control = stock.read_bytes()
    inspect(control, pin)
    raw = (folder / "REVision-Cut-Review.html").read_bytes()
    rejected(inspect, raw, pin)
    inspect(raw, pin, cut_review=pair)
    before, after = manifest(control), manifest(raw)
    if after["geometry"].pop("cut") != meta or after != before:
        raise AssertionError("Unexpected catalog, application or stock model changes")
    # Remove only the approved differences. This also checks the browser code,
    # every other resource, the page permissions and the absence of extra files.
    def without_manifest(page):
        start = page.index(b'id="content">')
        return page[:start] + page[page.index(b"</script>", start):]

    if embedded(raw, "cut") != blob:
        raise AssertionError("Unexpected embedded add-on")
    start = raw.index(b'<script type="application/octet-stream" id="data-cut">')
    end = raw.index(b"</script>\n", start) + len(b"</script>\n")
    stock_title = " · Stock · ".encode()
    cut_title = " · Stock and Cut review · ".encode()
    restored = (raw[:start] + raw[end:]).replace(cut_title, stock_title, 1)
    if without_manifest(restored) != without_manifest(control):
        raise AssertionError("Unexpected changes outside the add-on, metadata and title")
    print("Cut only. Stock resources, UI, ZIP, credit, mode isolation and tamper checks passed.")
    print("Cut ZIP SHA-256", sha256((folder / "Riviera-1997-Cut-Review.zip").read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path, help="Matching stock-only HTML")
    parser.add_argument("folder", type=Path, help="Cut review output directory")
    args = parser.parse_args()
    check(args.stock, args.folder)
