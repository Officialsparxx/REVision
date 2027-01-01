"""Verify shipped bytes, corrupted-input controls and the edition boundary."""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build_app import (
    COMMUNITY_MODELS,
    ROOT,
    check_community_model,
    check_private,
    deliver,
    generate,
    listed_sources,
    support_options,
)
from package import archive
from model_catalog import check_guide
from release import check_edition


def require(test, message):
    if not test:
        raise ValueError(message)


def fails(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("Unexpected success for " + fn.__name__)


def check_support_options():
    require(not support_options({}), "Missing settings should hide support")
    require(
        not support_options({"paypalMe": " ", "paypalQrUrl": "", "venmo": ""}),
        "Blank handles should hide support",
    )
    require(
        support_options({"cashApp": "Example1"}) == support_options({"cashApp": "$Example1"}),
        "Cashtag prefix changed the recipient",
    )
    settings = dict(
        stripePaymentLink="https://buy.stripe.com/OfflineExampleOnly",
        paypalMe="Example2",
        cashApp="$Example1",
        venmo="@Example-3",
    )
    require(
        [(item["account"], item["url"]) for item in support_options(settings)]
        == [
            ("Stripe Checkout", settings["stripePaymentLink"]),
            ("Example2", "https://paypal.me/Example2"),
            ("$Example1", "https://cash.app/$Example1"),
            ("@Example-3", "https://venmo.com/u/Example-3"),
        ],
        "Support link differs from displayed recipient",
    )
    qr = "https://www.paypal.com/qrcodes/p2pqrc/EXAMPLE000001"
    require(
        support_options({"paypalQrUrl": qr, "paypalMe": "", "cashApp": "$Example1"})
        == [
            dict(label="PayPal", account="PayPal app", url=qr),
            dict(label="Cash App", account="$Example1", url="https://cash.app/$Example1"),
        ],
        "PayPal QR or Cash App destination changed",
    )
    for invalid in [
        {"paypalQrUrl": qr, "paypalMe": "OtherProfile"},
        {"paypalQrUrl": qr.replace("paypal.com", "paypal.com.example.org")},
        {"paypalQrUrl": qr.replace("https:", "http:")},
        {"paypalQrUrl": qr + "?amount=10"},
        {"paypalQrUrl": qr + "/other"},
        {"paypalQrUrl": "https://www.paypal.com/qrcodes/p2pqrc/"},
        {"cashApp": "$1234"},
        {"cashApp": "Example1/10"},
        {"paypalMe": "user@example.org"},
        {"venmo": "@Example-3?amount=10"},
        {"venmo": 12345},
        {"stripePaymentLink": "https://buy.stripe.com.example.org/link"},
        {"stripePaymentLink": "https://buy.stripe.com/test_Example"},
        {"stripePaymentLink": "https://buy.stripe.com/link?prefilled_email=private"},
        {"stripeSecretKey": "invalid"},
    ]:
        fails(support_options, invalid)


def inspect_zip(path, html=None):
    with ZipFile(path) as z:
        names = z.namelist()
        require(len(names) == len(set(n.casefold() for n in names)), "Duplicate filename")
        require(
            all(
                ".." not in n.split("/") and "\\" not in n and ":" not in n and not n.startswith("/")
                for n in names
            ),
            "Unsafe path",
        )
        listed = z.read("SHA256SUMS.txt").decode("ascii").splitlines()
        expected = {n: digest for digest, n in (line.split("  ", 1) for line in listed)}
        require(set(expected) == set(names) - {"SHA256SUMS.txt"}, "Missing packaged file")
        for n, value in expected.items():
            require(sha256(z.read(n)).hexdigest() == value, "Unexpected hash for " + n)
        require(sum(n.endswith(".step") for n in names) == 64, "STEP count")
        for name in ("LICENSE", "NOTICE"):
            require(z.read(name) == (ROOT / name).read_bytes(), "Incorrect software notice: " + name)
        if html:
            require(z.read(html.name) == html.read_bytes(), "Stale built app")
            credits = z.read("Software credits.txt").decode("utf8")
            for name in ("LICENSE", "NOTICE"):
                require((ROOT / name).read_text("utf8") in credits, "Missing software credit: " + name)
            require("Three.js " in credits, "Missing Three.js credit")
            for name in names:
                if not name.endswith(".md"):
                    continue
                for link in re.findall(r"\]\((?!https?://)([^)]+)\)", z.read(name).decode("utf8")):
                    target = posixpath.normpath(posixpath.join(posixpath.dirname(name), link.split("#")[0]))
                    require(target in names, "Broken manual link " + name + " -> " + link)
        print(path.name, len(names), "archive records verified")


def check_community(folder, core):
    page = folder / "REVision-Community.html"
    info = check_edition(page, False, True)
    fails(check_edition, page, False)
    fails(check_edition, page, True)
    require(info["hardware"] == core["hardware"], "Community hardware differs from Core")
    models = {f"Source/models/{key}.{ext}" for key in COMMUNITY_MODELS for ext in ("json", "gz")}
    path = folder / "REVision-Community-Review.zip"
    inspect_zip(path, page)
    with ZipFile(path) as z:
        require({n for n in z.namelist() if n.startswith("Source/models/")} == models, "Unexpected model")
        listed = z.read("Source/tools/community-files.txt").decode("utf8").splitlines()
        profiles = {Path(n).stem for n in listed if n.startswith("packs/profiles/")}
        require(set(info["profiles"]) == set(core["profiles"]) == profiles, "Unlisted viewer profile")
        require(
            {n for n in z.namelist() if n.startswith("Profiles/")}
            == {f"Profiles/{p}.json" for p in profiles},
            "Unlisted packed profile",
        )
        expected = {"Source/" + n for n in listed} | models
        require({n for n in z.namelist() if n.startswith("Source/")} == expected, "Unexpected source")
        for key in COMMUNITY_MODELS:
            base = "Source/models/" + key
            table = json.loads(z.read(base + ".json"))
            blob = z.read(base + ".gz")
            check_community_model(key, table, blob)
            fails(check_community_model, key, {**table, "extra": "personal"}, blob)
            fails(check_community_model, key, table, blob + b"extra")
            fails(check_community_model, "mod", table, blob)


def verify(folder, private, community=False):
    check_support_options()
    check_guide()
    first = folder / "REVision-Core.html"
    core = check_edition(first, False)
    brand = core["brand"]
    require(
        brand["maintainer"] + "/" + brand["projectSlug"] == "Officialsparxx/REVision",
        "Unexpected project path",
    )
    require(brand["name"] == brand["projectSlug"], "Product and repository names differ")
    fails(check_edition, first, True)
    fails(check_edition, first, False, True)
    fails(generate, folder, None, None, folder / "archive.json", folder / "models")
    inspect_zip(folder / "REVision-Contributor-Kit.zip", first)
    inspect_zip(folder / "Metric-Hardware-01.zip")
    if community:
        check_community(folder, core)
    if private:
        full = folder / "REVision.html"
        local = check_edition(full, True)
        fails(check_edition, full, False)
        fails(check_edition, full, False, True)
        require(core["hardware"] == local["hardware"], "Hardware differs by edition")
        inspect_zip(folder / "REVision-Private-Preview.zip", full)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        (root / "tools").mkdir()
        (root / "tools/community-files.txt").write_text("packs/profiles/stock.json\n", encoding="utf8")
        profiles = root / "packs/profiles"
        profiles.mkdir(parents=True)
        for name in ("stock.json", "personal.json"):
            (profiles / name).write_text("{}", encoding="utf8")
        require(
            [p.name for _, p in listed_sources(root, profiles_only=True)] == ["stock.json"],
            "Personal profile collected",
        )
        for term in [
            r"B:\projects\draft",
            "/Users/example/work",
            "/home/example/desktop",
            "file:///tmp/sample",
            "data:image/jpeg;base64,abc",
            "http://localhost:2345",
            '<img src="https://example.org/example.jpg">',
        ]:
            fails(check_private, term)
        altered = Path(tmp) / "extra.html"
        altered.write_bytes(
            first.read_bytes().replace(
                b"</body>", b'<script type="application/octet-stream" id="data-extra">YQ==</script></body>'
            )
        )
        fails(check_edition, altered, False)
        dest = Path(tmp) / "hold.zip"
        dest.write_bytes(b"old")
        for name in ["/a", "../x", "A:/x", "C:\\x", "a/../../b", ".credentials", "x/.private", "nested//x"]:
            fails(archive, dest, {name: b"bad"})
        fails(archive, dest, {"case": b"one", "Case": b"two"})
        fails(deliver, dest, b'id="data-part">YQ==</script>', {"part": sha256(b"wrong").hexdigest()})
        require(dest.read_bytes() == b"old", "Rejected release overwrote previous build")
    print("Packaging and isolation rejection controls passed.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--private", action="store_true")
    p.add_argument("--community", action="store_true")
    args = p.parse_args()
    verify(args.folder, args.private, args.community)
