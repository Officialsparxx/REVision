"""Offline checks of the LS1 schematic, independent of the installed REVision app."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright


def check_download(page, root, selector):
    link = page.locator(selector)
    name = link.get_attribute("download")
    assert Path(name).name == name
    with page.expect_download() as event:
        link.click()
    download = event.value
    assert download.suggested_filename == name
    assert download.path().read_bytes() == (root / name).read_bytes()


def check_controls(page, path, shots):
    # Deliberately give the viewer no access to sibling STEP or JSON files.
    with TemporaryDirectory() as tmp:
        standalone = Path(tmp) / "LS1.html"
        standalone.write_bytes(path.read_bytes())
        page.goto(standalone.as_uri())
    page.set_default_timeout(4500)
    diagram = page.locator("#drawing")
    original = diagram.inner_html()
    expect(page.locator("#order button")).to_have_count(8)
    assert page.evaluate("data") == json.loads(
        (path.parent / "LS1-reference.json").read_text(encoding="utf-8")
    )
    if shots:
        page.screenshot(path=shots / "layout.png", full_page=True)
    # Check every rod and shared throw across a full four-stroke cycle.
    page.evaluate("""() => {
        for (let angle = 0; angle <= 720; angle++) {
          let last;
          for (const c of data.cylinders) {
            const p = pose(c,angle);
            const delta = (a,b) => Math.hypot(...a.map((v,i) => v-b[i]));
            if (Math.abs(delta(p.pin,p.journal)-154.8892)>1e-8 ||
                Math.abs(delta(p.journal,p.center)-46)>1e-8 ||
                p.travel < -1e-9 || p.travel > 92.000001) throw Error('Bad mechanism');
            if (c.number%2 === 0 && Math.hypot(last[0]-p.journal[0],last[2]-p.journal[2])>1e-8)
              throw Error('Paired throws diverge');
            last = p.journal;
          }
        }
    }""")
    page.locator('[data-view="pair"]').click()
    for i, number in enumerate((1, 8, 7, 2, 6, 5, 4, 3)):
        page.locator("#order button").nth(i).click()
        expect(page.locator("#cylinder")).to_have_text(f"Cylinder {number}")
        expect(page.locator("#angle")).to_have_value(str(i * 90))
        expect(page.locator("#station")).to_contain_text("TDC0 mm")
        expect(diagram.locator("circle[r='14']")).to_have_count(2)
    page.locator("#angle").fill("90")
    expect(page.locator("#station")).to_contain_text("TDC92 mm")
    page.locator('[data-view="top"]').click()
    box = diagram.bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    before = diagram.inner_html()
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 74, y)
    page.mouse.up()
    assert before != diagram.inner_html()
    check_download(page, path.parent, "#links a:first-child")
    check_download(page, path.parent, "#links a:last-child")
    check_download(page, path.parent, ".title a")
    page.locator("#reset").click()
    assert diagram.inner_html() == original

    page.locator('[data-page="cars"]').click()
    expect(page.locator("#allCars tr")).to_have_count(9)
    options = page.locator("#car option").all_text_contents()
    total = 0
    for i, name in enumerate(options):
        page.locator("#car").select_option(index=i)
        for year in page.locator("#year option").all_text_contents():
            page.locator("#year").select_option(year)
            expect(page.locator("#choice")).to_contain_text(year)
            expect(page.locator("#choice")).to_contain_text(name)
            total += 1
    assert total == 43
    page.locator('[data-page="fit"]').click()
    expect(page.locator("#interfaceTable")).to_contain_text("Unknown")
    page.locator('[data-page="parts"]').click()
    for key in ("front-seal", "rear-seal", "clutch-facing"):
        page.locator("#part").select_option(key)
        check_download(page, path.parent, "#partInfo a")
    expect(page.locator("#partInfo")).to_contain_text("1999")
    for width in (375, 320):
        page.set_viewport_size({"width": width, "height": 800})
        for section in ("cars", "fit", "parts", "engine"):
            page.locator(f'[data-page="{section}"]').click()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (section, width)
        if shots and width == 375:
            page.screenshot(path=shots / "phone.png", full_page=True)


def run(path, shots):
    if shots:
        shots.mkdir(parents=True, exist_ok=False)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=[
            "--disable-gpu", "--disable-gpu-compositing", "--disable-webgl", "--disable-webgl2",
            "--disable-software-rasterizer", "--disable-accelerated-2d-canvas",
            "--disable-background-networking", "--disable-extensions", "--renderer-process-limit=1",
        ])
        try:
            page = browser.new_page(offline=True, viewport={"width": 1360, "height": 920})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda r: errors.append(r.url) if not r.url.startswith("file:") else None)
            check_controls(page, path, shots)
            assert not errors, errors
        finally:
            browser.close()
    print("LS1 offline controls passed at 1360, 375 and 320 px. 43 stock choices, 721 crank poses, six downloads.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--shots", type=Path)
    args = parser.parse_args()
    run(args.html.resolve(), args.shots)
