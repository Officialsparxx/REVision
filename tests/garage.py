"""Exercise a built Community or private app offline using Playwright Chromium."""

import argparse
import json
import struct
from hashlib import sha256
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def button(page, name):
    return page.get_by_role("button", name=name, exact=True)


def field(page, name):
    return page.get_by_label(name, exact=True)


def ready(page, mode):
    expect(page.locator("#display")).to_have_attribute("data-mode", mode, timeout=60000)
    expect(page.locator("#saveView")).to_be_enabled(timeout=60000)
    rating = page.locator("#accuracy")
    expect(rating).to_be_visible()
    expect(rating).to_contain_text("Confidence")
    labels = {"grand-prix": "Low", "diagram": "Diagram", "exterior": "Rough", "layout": "Unrated"}
    if mode in labels:
        expect(rating).to_contain_text(labels[mode])


def slide(page, name, value):
    control = page.get_by_role("slider", name=name, exact=True)
    control.evaluate("(el,n)=>{el.value=n; el.dispatchEvent(new Event('input',{bubbles:true}))}", value)
    expect(control).to_have_attribute("aria-valuetext", f"{value}%")


def drawn_scale(page):
    # The scale is written by the renderer on its next animation frame.
    return page.evaluate(
        "() => new Promise(resolve => requestAnimationFrame(() => "
        "resolve(document.getElementById('scale').textContent)))"
    )


def result(page, name):
    with page.expect_download() as save:
        button(page, name).click()
    return save.value.path().read_bytes()


def select_file(page, button_name, data):
    with page.expect_file_chooser() as picker:
        button(page, button_name).click()
    picker.value.set_files({"name": "local.json", "mimeType": "application/json", "buffer": data})


def private_part(page):
    button(page, "Parts layout").click()
    ready(page, "layout")
    button(page, "Create a part").click()
    for name, value in [
        ("Outside Ø", "105"),
        ("Thickness", "14"),
        ("Center bore Ø", "48"),
        ("Pattern holes", "6"),
        ("Pitch circle Ø", "82"),
        ("Hole Ø", "35"),
        ("Start angle °", "18"),
        ("Layer name", "Unshared name"),
    ]:
        field(page, name).fill(value)
    button(page, "Add to layout").click()
    expect(page.locator("#dialog [role=alert]")).to_be_visible()
    field(page, "Hole Ø").fill("8")
    expect(page.locator(".platePreview svg")).to_be_visible()
    button(page, "Add to layout").click()
    ready(page, "layout")
    expect(button(page, "Isolate layer")).to_have_attribute("aria-pressed", "true")
    source = result(page, "Save part JSON")
    recipe = json.loads(source)
    assert recipe["format"] == "revision-plate/1" and recipe["holes"] == 6
    assert b"Unshared" not in source and b"Riviera" not in source
    stl = result(page, "Export STL")
    assert b"Unshared" not in stl and len(stl) == 84 + 50 * struct.unpack_from("<I", stl, 80)[0]
    button(page, "Edit layer").click()
    field(page, "X (mm)").fill("12")
    field(page, "Evidence or assumptions").fill("Local note")
    button(page, "Apply changes").click()
    button(page, "Visible layers").click()
    slide(page, "Separate parts", 100)
    assert result(page, "Export STL") == stl and result(page, "Save part JSON") == source
    layout = result(page, "Save layout")
    record = json.loads(layout)
    assert record["format"] == "revision-parts/2" and len(record["layers"]) == 2
    assert record["layers"][1]["position"] == [12, 0, 0] and record["layers"][1]["source"] == recipe
    button(page, "Edit design").click()
    button(page, "Rectangular").click()
    field(page, "Depth").fill("110")
    button(page, "Apply design").click()
    assert json.loads(result(page, "Save part JSON"))["shape"] == "rectangle"
    button(page, "Undo").click()
    assert result(page, "Save part JSON") == source
    button(page, "Remove").click()
    select_file(page, "Open layout", layout)
    expect(field(page, "Active layer").locator("option")).to_have_count(2)
    field(page, "Active layer").select_option("1")
    assert result(page, "Save part JSON") == source
    button(page, "Create a part").click()
    select_file(page, "Open part JSON", source)
    expect(field(page, "Outside Ø")).to_have_value("105")
    button(page, "Add to layout").click()
    expect(field(page, "Active layer").locator("option")).to_have_count(3)
    expect(page.locator("#subject")).to_have_text("Round plate")
    print("Private designs, isolation, edits, undo and local files passed.", flush=True)


def detailed_car(page, private):
    ready(page, "riviera")
    rating = page.locator("#accuracy")
    expect(rating).to_contain_text("Moderate")
    if page.locator("#content").evaluate("e => !!JSON.parse(e.textContent).geometry.stock.nativeSurfaces"):
        expect(rating).to_contain_text("Scale checked")
        rating.click()
        for value in ("113.8 in", "62.5 in", "62.6 in", "55.2 in", "54.6 in"):
            expect(page.locator("#dialogContent")).to_contain_text(value)
        page.keyboard.press("Escape")
    expect(button(page, "Show emergency placeholder")).to_have_count(0)
    expect(button(page, "GT Wide")).to_have_count(int(private))
    expect(button(page, "Swap Bench")).to_have_count(int(private))
    ruler = page.locator("#ruler")
    for name, view in (("Open hood", "hoodDetail"), ("Open trunk", "trunkDetail")):
        page.locator("#view").select_option(view)
        start = drawn_scale(page)
        slide(page, name, 100)
        assert drawn_scale(page) == start
        slide(page, name, 0)
    page.locator("#view").select_option("aft")
    ruler.click()
    slide(page, "Open trunk", 50)
    expect(ruler).to_be_disabled()
    expect(ruler).to_have_attribute("aria-pressed", "false")
    slide(page, "Open hood", 75)
    before = drawn_scale(page)
    page.locator("#zoomIn").click()
    scale = drawn_scale(page)
    assert before != scale
    slide(page, "Open trunk", 100)
    assert drawn_scale(page) == scale
    button(page, "Body study").click()
    expect(page.locator("#view")).to_have_value("aft")
    expect(field(page, "Open trunk")).to_have_value("100")
    with page.expect_download() as png:
        page.locator("#saveView").click()
    name = png.value.suggested_filename
    assert "trunk-100" in name and "hood-75" in name and "placeholder" not in name
    field(page, "Isolate part").select_option("lid")
    ready(page, "riviera")
    expect(rating).to_contain_text("Estimated")
    expect(ruler).to_be_enabled()
    page.locator("summary").filter(has_text="Use in Blender").click()
    glb = result(page, "Export visible parts · GLB")
    meta = json.loads(glb[20 : 20 + struct.unpack_from("<I", glb, 12)[0]])
    assert meta["asset"]["extras"]["layers"] == ["Trunk lid"]
    assert meta["asset"]["extras"]["assessment"]["scope"] == "Trunk lid"
    assert meta["asset"]["extras"]["pose"] == "Assembled"
    slide(page, "Open trunk", 81)
    slide(page, "Separate exterior parts", 63)
    assert sha256(glb).digest() == sha256(result(page, "Export visible parts · GLB")).digest()
    button(page, "Car").click()
    ready(page, "riviera")
    if private:
        for style in ("Cut", "GT Wide", "Stock"):
            button(page, style).click()
            ready(page, "riviera")
            slide(page, "Open trunk", 36)
            slide(page, "Open hood", 87)
            expect(ruler).to_be_disabled()
    page.set_viewport_size({"width": 390, "height": 844})
    for name in ("Open hood", "Open trunk"):
        expect(field(page, name)).to_be_in_viewport(ratio=1)
        field(page, name).press("End")
    button(page, "Reassemble").click()
    for name in ("Open hood", "Open trunk", "Separate exterior parts"):
        expect(field(page, name)).to_have_value("0")
    expect(ruler).to_be_enabled()
    page.set_viewport_size({"width": 1280, "height": 800})
    field(page, "Year").select_option("1995")
    ready(page, "riviera")
    expect(page.locator("#subtitle")).to_contain_text("Powertrain omitted")
    expect(rating).to_contain_text("Reference")
    expect(rating).to_contain_text("Low")
    expect(button(page, "Swap Bench")).to_have_count(0)
    print("Detailed controls, captions, camera, isolation and assembled GLB passed.", flush=True)


def selection(page):
    button(page, "Find a car").click()
    button(page, "3D studies").click()
    expect(page.locator(".carTile")).to_have_count(3)
    page.locator(".carTile").filter(has_text="Pontiac Grand Prix").first.click()
    button(page, "Open car").click()
    ready(page, "grand-prix")
    expect(field(page, "Open hood")).to_have_count(0)
    button(page, "Dimensions").click()
    ready(page, "diagram")
    button(page, "Show emergency placeholder").click()
    ready(page, "exterior")
    expect(page.locator("#eyebrow")).to_contain_text("Emergency placeholder")
    button(page, "Sedan").click()
    ready(page, "grand-prix")
    field(page, "Year").select_option("1999")
    ready(page, "diagram")
    button(page, "Show emergency placeholder").click()
    ready(page, "exterior")
    field(page, "Year").select_option("2000")
    ready(page, "diagram")
    button(page, "Find a car").click()
    field(page, "Search vehicles").fill("97 Riviera Supercharged")
    page.locator(".carTile").click()
    button(page, "Open car").click()
    ready(page, "riviera")
    print("Selection changes clear placeholder use and restore the best available geometry.", flush=True)


def missing_stock(page):
    # Hide the stock resource as soon as the parser inserts it. The first
    # model read can run before DOMContentLoaded in a self-contained app.
    page.add_init_script(
        """const watch = new MutationObserver(() => {
          const stock = document.getElementById('data-stock');
          if (stock) {
            watch.disconnect();
            stock.id = 'omitted-stock';
          }
        });
        watch.observe(document, {childList: true, subtree: true});"""
    )
    page.reload()
    expect(page.locator("#empty")).to_contain_text("3D preview unavailable", timeout=60000)
    expect(page.locator("#empty")).to_contain_text("does not include stock")
    expect(page.locator("#saveView")).to_be_disabled()
    expect(page.locator("#surface")).to_be_hidden()
    expect(page.locator("#accuracy")).to_be_hidden()
    expect(page.locator("#accuracy")).to_have_text("")
    expect(button(page, "Show emergency placeholder")).to_have_count(0)
    button(page, "Dimensions").click()
    ready(page, "diagram")
    page.evaluate("document.getElementById('omitted-stock').id = 'data-stock'")
    button(page, "Car").click()
    ready(page, "riviera")
    print("Missing stock is reported. Dimensions and a detailed retry both work.", flush=True)


def check(path, private):
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(offline=True, viewport={"width": 1280, "height": 800})
        page.set_default_timeout(60000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(path.resolve(strict=True).as_uri())
        detailed_car(page, private)
        selection(page)
        private_part(page)
        missing_stock(page)
        browser.close()
    if errors:
        raise AssertionError("\n".join(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--private", action="store_true")
    args = parser.parse_args()
    check(args.html, args.private)
