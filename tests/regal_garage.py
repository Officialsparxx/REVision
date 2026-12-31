"""Offline smoke test for the local Regal Garage with the optional public stock pair."""

import json
import struct
import sys
from hashlib import sha256
from pathlib import Path

from garage import button, field, ready, result, slide
from playwright.sync_api import expect, sync_playwright


def check(path, captures=None):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(offline=True, viewport={"width": 1440, "height": 900})
        page.set_default_timeout(65000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(path.resolve(strict=True).as_uri())
        rating = page.locator("#accuracy")

        def snap(label):
            if captures:
                page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())))")
                page.screenshot(path=captures / (label + ".png"))

        def check_regal(part=False):
            ready(page, "review")
            expect(rating).to_contain_text("Estimated" if part else "Visual study")
            expect(rating).to_contain_text("Low")
            expect(button(page, "Show emergency placeholder")).to_have_count(0)
            expect(page.locator("#subject")).to_contain_text("Regal")

        def pick(query, text):
            button(page, "Find a car").click()
            field(page, "Search vehicles").fill(query)
            choice = page.locator(".carTile").filter(has_text=text)
            choice.first.click()
            button(page, "Open car").click()

        check_regal()
        snap("garage")
        rating.click()
        info = page.locator("#dialogContent")
        for label in ("Visual study", "Low", "109 in", "194.5 in", "196.2 in", "wheel offset"):
            expect(info).to_contain_text(label)
        expect(info).not_to_contain_text("null")
        snap("accuracy")
        page.keyboard.press("Escape")
        page.locator("#view").select_option("side")
        # Use the local model view as a synthetic photo. No third-party image is read.
        profile = page.locator("#surface").screenshot()
        with page.expect_download() as capture:
            page.locator("#saveView").click()
        assert "regal" in capture.value.suggested_filename.lower()
        if captures:
            capture.value.save_as(captures / "capture.png")
        button(page, "Body study").click()
        for part in ("frontL", "headlamp", "hood"):
            field(page, "Isolate part").select_option(part)
            check_regal(True)
            rating.click()
            expect(info).to_contain_text(
                {"frontL": "P225/60R16", "headlamp": "Reflector bowls", "hood": "hinge locations"}[part]
            )
            page.keyboard.press("Escape")
        page.locator("summary").filter(has_text="Use in Blender").click()
        glb = result(page, "Export visible parts · GLB")
        extras = json.loads(glb[20 : 20 + struct.unpack_from("<I", glb, 12)[0]])["asset"]["extras"]
        assert extras["assessment"]["scope"] == "Hood" and extras["assessment"]["confidence"] == "Low"
        slide(page, "Separate exterior parts", 61)
        expect(page.locator("#ruler")).to_be_disabled()
        assert sha256(result(page, "Export visible parts · GLB")).digest() == sha256(glb).digest()
        button(page, "Check against a photo").click()
        expect(info).to_contain_text("Exterior study")
        expect(info).to_contain_text("Visual study")
        with page.expect_file_chooser() as chooser:
            button(page, "Choose photo").click()
        chooser.value.set_files({"name": "side.png", "mimeType": "image/png", "buffer": profile})
        expect(info).to_contain_text("front wheel first")
        canvas = page.locator(".photoCanvas")
        box = canvas.bounding_box()
        for x in (0.24, 0.74):
            canvas.click(position={"x": box["width"] * x, "y": box["height"] * 0.65})
        expect(info).to_contain_text("Drag F or R", timeout=30000)
        snap("photo")
        page.keyboard.press("Escape")
        check_regal(True)
        expect(field(page, "Isolate part")).to_have_value("hood")
        button(page, "Car").click()
        check_regal()
        expect(page.locator("#ruler")).to_be_enabled()
        print("Assembled, isolated, exploded, photo overlay and exports passed.", flush=True)
        page.set_viewport_size({"width": 390, "height": 844})
        check_regal()
        expect(rating).to_be_in_viewport()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        snap("mobile")
        rating.click()
        expect(info).to_contain_text("Visual study")
        snap("mobile-details")
        page.keyboard.press("Escape")
        page.set_viewport_size({"width": 1440, "height": 900})
        field(page, "Trim").select_option(label="LS")
        ready(page, "diagram")
        field(page, "Year").select_option("1998")
        ready(page, "diagram")
        field(page, "Trim").select_option(label="GS")
        ready(page, "diagram")
        field(page, "Year").select_option("1997")
        check_regal()
        if page.locator("#data-stock").count():
            pick("97 Riviera Supercharged", "Buick Riviera")
            ready(page, "riviera")
            expect(rating).to_contain_text("Scale checked")
            expect(rating).to_contain_text("Moderate")
            snap("riviera")
            pick("97 Grand Prix GTP", "Grand Prix")
            ready(page, "grand-prix")
            snap("cradle")
            pick("97 Regal GS", "Buick Regal")
            check_regal()
            snap("returned")
        print("Mobile label, exact trim and vehicle changes passed.", flush=True)
        page.add_init_script("""const watch=new MutationObserver(()=>{
            const r=document.getElementById('data-review');
            if(r){watch.disconnect();r.id='missing-review'}
        });watch.observe(document,{childList:true,subtree:true});""")
        page.reload()
        expect(page.locator("#empty")).to_contain_text("does not include review", timeout=65000)
        expect(rating).to_have_text("")
        expect(rating).to_be_hidden()
        expect(page.locator("#saveView")).to_be_disabled()
        expect(button(page, "Show emergency placeholder")).to_have_count(0)
        button(page, "Dimensions").click()
        ready(page, "diagram")
        page.evaluate("document.getElementById('missing-review').id='data-review'")
        button(page, "Car").click()
        check_regal()
        assert not errors, errors
        print("Failure, clean retry and no automatic downgrade passed.", flush=True)
        browser.close()


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
