"""Check the stock or Core library offline, without loading WebGL or model binaries."""

import argparse
import json
import mmap
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright


def controls(viewer, output, core):
    # Preserve the built application's actual metadata, HTML, CSS and scripts.
    # No geometry, hardware or ZIP parts are passed to this test browser.
    with viewer.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as source:
        start = source.find(b'<script type="application/octet-stream"')
        script = source.rfind(b"<script>")
        if not 0 < start < script:
            raise ValueError("Expected a REVision browser viewer")
        if core:
            marker = b'<script type="application/json" id="content">'
            info = json.loads(source[:start].split(marker, 1)[1].split(b"</script>", 1)[0])
            allowed = {"hardware", *("step-" + part["id"] for part in info["hardware"]["parts"])}
            assets = re.findall(rb'id="data-([a-zA-Z0-9_.-]+)"', source)
            if (info["geometry"] or info["hasArchive"] or "desktopModel" in info
                    or len(assets) != len(allowed) or {k.decode("ascii") for k in assets} != allowed):
                raise ValueError("Expected Core with no vehicle or engine payloads")
        html = source[:start] + source[script:]
    if b'type="application/octet-stream" id="data-' in html or len(html) > 9 * 1024**2:
        raise ValueError("Expected a small UI-only document")
    output.write_bytes(html)


def button(scope, text):
    return scope.get_by_role("button", name=text, exact=True)


def inspect(page, shots):
    dialog = page.get_by_role("dialog")
    search = dialog.get_by_label("Search vehicles")
    tiles = dialog.locator(".carTile")
    card = dialog.locator(".libraryPackage")

    def snapshot(name):
        if shots:
            dialog.screenshot(path=shots / (name + ".png"), animations="disabled")
        if not dialog.evaluate("d => d.scrollWidth <= d.clientWidth"):
            raise ValueError("Horizontal overflow at " + name)

    expect(page.locator("#empty")).to_contain_text("3D needs WebGL 2")
    if not page.evaluate("document.createElement('canvas').getContext('webgl2') === null"):
        raise ValueError("WebGL should be disabled")
    button(page, "Model library").click()
    expect(button(dialog, "Downloads")).to_have_attribute("aria-pressed", "true")
    expect(card).to_have_count(1)
    expect(card.locator(".libraryStatus")).to_have_text("Included offline")
    expect(card.locator(".libraryTrim")).to_have_count(2)
    expect(card).to_contain_text("50.76 MB")
    expect(card.locator(".modelDownload a")).to_have_count(0)
    expect(button(card, "Download full sized version")).to_be_enabled()
    pin = json.loads((Path(__file__).resolve().parents[1] / "packs/desktop-model.json").read_text(encoding="utf8"))
    card.locator(".libraryFile summary").click()
    expect(card.locator(".libraryFile")).to_contain_text(pin["filename"])
    expect(card.locator(".libraryFile")).to_contain_text(pin["sha256"])
    card.locator(".libraryFile summary").click()
    if not page.evaluate("""() => [...document.querySelectorAll('.modelDownload [aria-describedby]')].every(
        e => document.querySelectorAll('#' + e.getAttribute('aria-describedby')).length === 1)"""):
        raise ValueError("Download caption IDs must be unique")
    snapshot("downloads-desktop")
    search.fill("L36")
    expect(card).to_have_count(1)
    expect(card.locator(".libraryTrim")).to_have_count(2)
    search.fill("95 Riviera")
    expect(card).to_have_count(0)
    expect(dialog).to_contain_text("No packages match")
    button(dialog, "3D studies").click()
    expect(tiles).to_have_count(1)
    expect(tiles).to_contain_text("1997 exterior reference")
    search.fill("")
    expect(tiles).to_have_count(3)
    expect(tiles.filter(has_text="Front cradle only")).to_have_count(2)
    expect(tiles.filter(has_text="Buick Riviera")).to_contain_text("2 trims · 7 references")
    snapshot("studies-desktop")
    button(dialog, "All vehicles").click()
    snapshot("all-desktop")
    more = dialog.get_by_role("button", name="Show more")
    if more.count():
        before = tiles.count()
        more.click()
        if tiles.count() <= before:
            raise ValueError("Show more did not add any vehicles")
    search.fill("97 Riviera Supercharged")
    expect(tiles).to_have_count(1)
    search.press("Enter")
    expect(dialog).to_contain_text("Stock reconstruction")
    expect(dialog).to_contain_text("L67")
    snapshot("selection-desktop")
    button(dialog, "Back to results").click()
    expect(search).to_have_value("97 Riviera Supercharged")
    search.fill("")
    button(dialog, "Downloads").click()
    for width in (375, 320):
        page.set_viewport_size({"width": width, "height": 720})
        snapshot("downloads-" + str(width))
        button(dialog, "3D studies").click()
        snapshot("studies-" + str(width))
        button(dialog, "Downloads").click()
    page.set_viewport_size({"width": 1440, "height": 900})
    card.locator(".libraryTrim").filter(has_text="L36").get_by_role("button").click()
    expect(dialog).not_to_be_visible()
    expect(page.locator("#subtitle")).to_contain_text("L36")
    button(page, "Find a car").click()
    expect(button(dialog, "All vehicles")).to_have_attribute("aria-pressed", "true")
    search.fill("97 Riviera")
    tiles.click()
    expect(dialog.get_by_label("Year and trim").locator("option:checked")).to_contain_text("Base")
    button(dialog, "Close").click()
    button(page, "Find a car").click()
    search.fill("99 Silver Arrow")
    expect(tiles).to_have_count(1)
    search.press("Enter")
    expect(dialog.get_by_label("Year and trim").locator("option:checked")).to_contain_text("Silver Arrow")
    button(dialog, "Open car").click()
    expect(page.locator("#subtitle")).to_contain_text("Silver Arrow")
    expect(page.get_by_label("Interior finish", exact=True)).to_have_value("arrowGray")


def inspect_core(page, shots):
    dialog = page.get_by_role("dialog")
    button(page, "Find a car").click()
    button(dialog, "3D studies").click()
    tiles = dialog.locator(".carTile")
    expect(tiles).to_have_count(1)
    expect(tiles).to_contain_text("Riviera")
    expect(tiles).to_contain_text("Download ZIP")
    button(dialog, "Downloads").click()
    pack = dialog.locator(".libraryPackage")
    expect(pack).to_have_count(1)
    expect(pack.locator(".libraryTrim")).to_have_count(2)
    root = Path(__file__).resolve().parents[1]
    pin = json.loads((root / "packs/desktop-model.json").read_text(encoding="utf8"))
    catalog = json.loads((root / "packs/model-downloads.json").read_text(encoding="utf8"))
    link = pack.get_by_role("link", name="Download full sized version")
    expect(link).to_have_attribute("href", catalog[pin["id"]]["url"])
    expect(link).to_have_attribute("rel", "noopener noreferrer")
    if shots:
        dialog.screenshot(path=shots / "core-desktop.png", animations="disabled")
    pack.locator(".libraryTrim").filter(has_text="L36").get_by_role("button").click()
    button(dialog, "Open dimensions").click()
    expect(dialog).not_to_be_visible()
    expect(page.locator("#subject")).to_contain_text("Riviera")
    expect(page.locator(".installedModel")).to_have_count(0)
    expect(page.locator("[data-page=engine]")).to_have_count(0)


def check(viewer, shots, core):
    if shots:
        shots.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory() as folder, sync_playwright() as client:
        local = Path(folder) / "library.html"
        controls(viewer, local, core)
        browser = client.chromium.launch(headless=True, args=[
            "--disable-gpu", "--disable-gpu-compositing", "--disable-webgl", "--disable-webgl2",
            "--disable-software-rasterizer", "--disable-accelerated-2d-canvas", "--disable-background-networking",
            "--disable-extensions", "--no-first-run", "--renderer-process-limit=1",
        ])
        try:
            errors = []
            page = browser.new_page(offline=True, viewport={"width": 1440, "height": 900})
            page.set_default_timeout(5000)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda r: errors.append("Network attempt") if r.url.startswith(("http:", "https:")) else None)
            page.goto(local.as_uri())
            if core:
                inspect_core(page, shots)
            else:
                inspect(page, shots)
            if errors:
                raise ValueError(errors)
            if core:
                print("No vehicle payloads or online requests. Core discovery, direct ZIP link and dimensions passed.")
            else:
                print("Library search, shared ZIP, references, cradle, trim selection, keyboard and narrow displays passed.")
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("viewer", type=Path)
    parser.add_argument("--core", action="store_true", help="Check a standalone Core HTML instead of the stock bundle")
    parser.add_argument("--shots", type=Path, help="Optional new folder for dialog screenshots")
    args = parser.parse_args()
    check(args.viewer, args.shots, args.core)
