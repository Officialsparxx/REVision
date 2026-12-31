"""Offline check for the native Riviera viewer, with graphics and binaries disabled."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from garage import button, field, slide
from library_browser import controls
from playwright.sync_api import expect, sync_playwright


def exercise(page, shots):
    expect(page.locator("#empty")).to_contain_text("3D needs WebGL 2")
    assert page.evaluate("document.createElement('canvas').getContext('webgl2') === null")
    for name, value in [("Open hood", 30), ("Open trunk", 40), ("Open left door", 27), ("Open right door", 90)]:
        slide(page, name, value)
    if shots:
        page.locator(".panelMotion").screenshot(path=shots / "doors.png", animations="disabled")
    button(page, "Body study").click()
    expect(field(page, "Open left door")).to_have_value("27")
    expect(field(page, "Open right door")).to_have_value("90")
    button(page, "Reassemble").click()
    for name in ["Open hood", "Open trunk", "Open left door", "Open right door"]:
        expect(field(page, name)).to_have_value("0")

    panel = page.locator(".bodyControls")
    panel.locator("summary", has_text="Paint and interior").click()
    paint = field(page, "Exterior paint")
    trim = field(page, "Interior finish")
    expect(paint.locator("option")).to_have_count(17)
    expect(trim.locator("option")).to_have_count(7)
    paint.select_option("9")
    trim.select_option("304")
    expect(panel).to_contain_text("Custom pairing")
    button(panel, "564 · Taupe").click()
    expect(panel).to_contain_text("Buick listed this pairing")
    expect(trim).to_have_value("564")
    panel.locator("summary", has_text="Cabin parts").click()
    expect(panel).to_contain_text("stock column")
    button(panel, "View this part").click()
    expect(field(page, "Explore interior")).to_have_value("wheel")
    expect(trim).to_have_value("564")
    expect(panel).to_contain_text("on the wheel")
    mode = field(page, "Show cabin part")
    mode.select_option("empty")
    expect(panel).not_to_contain_text("on the wheel")
    part = field(page, "Cabin part")
    part.select_option("bucketR")
    field(page, "Cabin STL units").select_option("in")

    def choose(data):
        with page.expect_file_chooser() as selection:
            button(page, "Choose STL file").click()
        selection.value.set_files({"name": "fixture.stl", "mimeType": "model/stl", "buffer": data})

    choose(b"invalid")
    expect(panel).to_contain_text("binary STL")
    expect(mode).to_have_value("stock")
    sample = (b"solid preview\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\n"
              b"vertex 2 0 0\nvertex 0 1 0\nendloop\nendfacet\nendsolid preview\n")
    choose(sample)
    expect(panel).to_contain_text("50.8 mm")
    expect(panel).to_contain_text("ASCII STL · 1 triangle · Inches")
    button(page, "Use local STL").click()
    expect(mode).to_have_value("local")
    button(page, "View this part").click()
    expect(field(page, "Explore interior")).to_have_value("seats")
    field(page, "Move X").fill("44")
    field(page, "Turn Z").fill("-25")
    field(page, "Part color").fill("#ce4032")
    mode.select_option("stock")
    mode.select_option("local")
    expect(field(page, "Move X")).to_have_value("44")
    expect(field(page, "Turn Z")).to_have_value("-25")
    expect(field(page, "Part color")).to_have_value("#ce4032")
    button(page, "Reset offsets").click()
    expect(field(page, "Move X")).to_have_value("0")

    # A removable insert retains the original card and its controls.
    expect(part.locator("option")).to_have_count(10)
    for target, camera in [
        ("insertL", "doorL"), ("insertR", "doorR"), ("bezel", "stack"),
        ("dashTrim", "dash"), ("shifter", "grip"), ("console", "console"),
    ]:
        part.select_option(target)
        choose(sample)
        button(page, "Use local STL").click()
        expect(mode).to_have_value("local")
        button(page, "View this part").click()
        expect(field(page, "Explore interior")).to_have_value(camera)
        if target == "console":
            expect(field(page, "Explore interior").locator('option[value="bin"]')).to_have_count(0)
        mode.select_option("empty")
        button(page, "Remove STL and restore stock").click()
        expect(mode).to_have_value("stock")
    expect(field(page, "Explore interior").locator('option[value="bin"]')).to_have_count(1)

    panel.locator("summary", has_text="Upholstery and inlays").click()
    zone = field(page, "Material area")
    finish = field(page, "Surface material")
    for area, options in [("fascia", ["metal", "wood"]), ("inlays", ["metal", "wood", "satin"]),
                          ("inserts", ["leather", "vinyl"]), ("seats", ["cloth"])]:
        zone.select_option(area)
        expect(finish).to_have_value("stock")
        for option in options:
            finish.select_option(option)
            field(page, "Material color").fill("#993344")
            expect(finish).to_have_value(option)

    def upload(data, ext="png", replace=False):
        with page.expect_file_chooser() as selection:
            button(page, "Replace texture" if replace else "Choose texture").click()
        selection.value.set_files({"name": "local." + ext, "mimeType": "image/" + ext, "buffer": data})

    upload(b"invalid")
    expect(panel).to_contain_text("valid PNG or JPEG")
    upload(bytes.fromhex("89504e470d0a1a0a0000000d494844520000080100000400") + bytes(9))
    expect(panel).to_contain_text("up to 2048 pixels on each side")
    expect(finish).to_have_value("cloth")
    for ext in ("png", "jpeg"):
        pixels = page.evaluate("""type => {
          const canvas = document.createElement("canvas");
          canvas.width = type === "png" ? 5 : 9; canvas.height = 7;
          const pen = canvas.getContext("2d");
          pen.fillStyle = "#3f1856"; pen.fillRect(0,1,4,3);
          const data = canvas.toDataURL("image/"+type).split(",")[1];
          return Array.from(atob(data), c=>c.charCodeAt(0));
        }""", ext)
        upload(bytes(pixels), ext, replace=ext == "jpeg")
        expect(finish).to_have_value("tile")
        expect(panel).to_contain_text(f"Local texture · {5 if ext == 'png' else 9} × 7 px")
        preview = panel.get_by_alt_text("Local texture before tint")
        expect(preview).to_be_visible()
        assert preview.evaluate("async img => { await img.decode(); return Math.max(img.naturalWidth,img.naturalHeight) === 96 }")
        field(page, "Texture tint").fill("#ff3300")
        expect(field(page, "Texture tint")).to_have_value("#ff3300")
    if shots:
        panel.locator("details").filter(has=finish).screenshot(path=shots / "tile.png", animations="disabled")
    upload(b"bad jpg", "jpeg", True)
    expect(panel).to_contain_text("valid PNG or JPEG")
    expect(finish).to_have_value("tile")
    button(page, "Remove texture").click()
    expect(preview).to_have_count(0)
    expect(finish).to_have_value("stock")
    zone.select_option("inlays")
    expect(finish).to_have_value("satin")
    button(page, "Reset all materials").click()
    expect(finish).to_have_value("stock")
    zone.select_option("inserts")
    expect(finish).to_have_value("stock")
    finish.select_option("leather")
    part.select_option("bucketR")

    for width in (1440, 375, 320):
        page.set_viewport_size({"width": width, "height": 820})
        assert panel.evaluate("e => e.scrollWidth <= e.clientWidth"), width
        if shots:
            panel.locator(".finishSwatches").first.screenshot(path=shots / f"paint-{width}.png", animations="disabled")
            panel.locator(".grid3").first.screenshot(path=shots / f"offsets-{width}.png", animations="disabled")
    button(page, "Show all stock cabin parts").click()
    expect(mode).to_have_value("stock")
    mode.select_option("local")
    button(page, "Complete car").click()
    slide(page, "Open left door", 60)
    field(page, "Trim").select_option(index=1)
    expect(page.locator("#subtitle")).to_contain_text("L36")
    expect(field(page, "Open left door")).to_have_value("0")
    part.select_option("bucketR")
    expect(mode.locator("option")).to_have_count(2)
    expect(mode).to_have_value("stock")
    button(page, "Reset finishes").click()
    expect(paint).to_have_value("3")
    expect(trim).to_have_value("gray")
    expect(zone).to_have_value("seats")
    expect(finish).to_have_value("stock")
    zone.select_option("inserts")
    expect(finish).to_have_value("stock")
    year = field(page, "Year")
    catalog_trim = field(page, "Trim")
    plate = field(page, "Front display plate")
    expect(plate).to_be_checked()
    plate.uncheck()
    expect(plate).not_to_be_checked()
    for date, total in [("1996", 17), ("1998", 18), ("1995", 17)]:
        year.select_option(date)
        expect(plate).to_be_checked()
        expect(paint.locator("option")).to_have_count(total)
        expect(trim.locator("option")).to_have_count(7)
    catalog_trim.select_option(label="Supercharged")
    field(page, "Center stack").select_option("tape")
    field(page, "Explore interior").select_option("media")
    part.select_option("console")
    mode.select_option("empty")
    expect(field(page, "Explore interior")).to_have_value("console")
    expect(panel).to_contain_text("Restore the stock console")
    expect(panel.get_by_text("Reset console", exact=True)).to_have_count(0)
    mode.select_option("stock")
    expect(panel.get_by_text("Reset console", exact=True)).to_have_count(1)
    button(page, "Complete car").click()
    year.select_option("1999")
    expect(catalog_trim.locator("option:checked")).to_have_text("Silver Arrow")
    expect(panel).to_contain_text("unnumbered dash plaque")
    expect(plate).to_be_checked()
    expect(trim).to_have_value("arrowGray")
    expect(paint.locator("option:checked")).to_have_text("12 · Sterling Silver Metallic")
    expect(panel).to_contain_text("Silver Arrow reference colors")
    paint.select_option("3")
    expect(panel).to_contain_text("Custom colors")
    button(page, "Reset finishes").click()
    expect(paint).to_have_value("5")
    expect(panel).to_contain_text("Silver Arrow reference colors")
    assert panel.evaluate("e => e.scrollWidth <= e.clientWidth")
    if shots:
        panel.locator("details").filter(has=paint).screenshot(path=shots / "silver.png", animations="disabled")
    field(page, "Explore interior").select_option("headrest")
    expect(field(page, "Explore interior")).to_have_value("headrest")
    button(page, "Complete car").click()
    catalog_trim.select_option(label="Supercharged")
    expect(plate).to_be_checked()
    expect(trim.locator("option")).to_have_count(7)
    expect(paint.locator("option")).to_have_count(15)
    expect(panel).not_to_contain_text("unnumbered dash plaque")
    expect(panel).not_to_contain_text("Sterling Silver Metallic")
    year.select_option("1993")
    expect(part).to_have_count(0)
    button(page, "Show emergency placeholder").click()
    expect(field(page, "Front plate holder · estimate")).to_be_checked()
    year.select_option("1999")
    expect(plate).to_be_checked()
    expect(trim).to_have_value("arrowGray")
    expect(paint.locator("option:checked")).to_have_text("12 · Sterling Silver Metallic")
    field(page, "Make").select_option("Pontiac")
    expect(field(page, "Open left door")).to_have_count(0)
    expect(part).to_have_count(0)


def check(viewer, shots):
    if shots:
        shots.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory() as folder, sync_playwright() as client:
        local = Path(folder) / "controls.html"
        controls(viewer, local, False)
        browser = client.chromium.launch(headless=True, args=[
            "--disable-gpu", "--disable-gpu-compositing", "--disable-webgl", "--disable-webgl2",
            "--disable-software-rasterizer", "--disable-accelerated-2d-canvas", "--disable-background-networking",
            "--disable-extensions", "--no-first-run", "--renderer-process-limit=1",
        ])
        try:
            page = browser.new_page(offline=True, viewport={"width": 1440, "height": 900})
            page.set_default_timeout(5000)
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.on("request", lambda r: errors.append("Network attempt") if r.url.startswith(("http:", "https:")) else None)
            page.goto(local.as_uri())
            exercise(page, shots)
            assert not errors, errors
        finally:
            browser.close()
    print("Offline doors, cabin imports, materials, finishes, plates, 1995 player, Silver Arrow and resets passed at three widths.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("viewer", type=Path)
    parser.add_argument("--shots", type=Path)
    options = parser.parse_args()
    check(options.viewer, options.shots)
