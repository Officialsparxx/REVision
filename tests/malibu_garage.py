"""Offline local review, desktop and narrow layouts. Takes an HTML path."""

import json
import math
import struct
import sys
from hashlib import sha256
from pathlib import Path

from garage import button, field, ready, result, slide
from playwright.sync_api import expect, sync_playwright


def extra(data):
    n = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20 : 20 + n])["asset"]["extras"]


def compare_files(path, data):
    # V8 builds can differ in the last bit of trigonometric functions used
    # to weight display normals. All geometry and other bytes must be exact.
    disk = path.read_bytes()
    if disk == data:
        return
    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20 : 20 + n])
    end = 28 + n
    assert disk[:end] == data[:end] and len(disk) == len(data)
    ref, received = memoryview(disk), memoryview(data)
    cursor, maximum = end, 0
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            j = prim["attributes"]["NORMAL"]
            view = doc["bufferViews"][doc["accessors"][j]["bufferView"]]
            start = end + view["byteOffset"]
            assert cursor <= start and ref[cursor:start] == received[cursor:start]
            stop = start + view["byteLength"]
            a, b = ref[start:stop], received[start:stop]
            if a != b:
                for x, y in zip(a.cast("f"), b.cast("f"), strict=True):
                    assert math.isfinite(x) and math.isfinite(y)
                    maximum = max(maximum, abs(x - y))
            cursor = stop
    assert ref[cursor:] == received[cursor:]
    assert maximum <= 2e-7, maximum
    print("Only display normals differ, maximum component", maximum, flush=True)


def check(path, captures=None):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(offline=True, viewport={"width": 1440, "height": 900})
        page.set_default_timeout(80000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(path.resolve(strict=True).as_uri())
        rating = page.locator("#accuracy")
        info = page.locator("#dialogContent")
        trim = field(page, "Trim")

        def snap(label):
            if captures:
                page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())))")
                page.screenshot(path=captures / (label + ".png"))

        def study(label, part=False):
            ready(page, "review")
            expect(page.locator("#subject")).to_contain_text("Malibu")
            expect(page.locator("#subtitle")).to_contain_text(label)
            expect(rating).to_contain_text("Estimated" if part else "Visual study")
            expect(rating).to_contain_text("Low")
            expect(button(page, "Show emergency placeholder")).to_have_count(0)
            assert not errors, errors

        study("LS · 1LS")
        snap("ls")
        view = page.locator("#view")
        for pose in (
            "dashboard",
            "driver",
            "instruments",
            "audio",
            "console",
            "driverDoor",
            "bench",
            "overhead",
        ):
            view.select_option(pose)
            expect(view).to_have_value(pose)
            snap("LS-" + pose)
        view.select_option("quarter")
        rating.click()
        for text in ("107.8 in", "Low", "62.2 in", "62.0 in"):
            expect(info).to_contain_text(text)
        expect(info).not_to_contain_text("undefined")
        snap("evidence")
        page.keyboard.press("Escape")
        labels = trim.locator("option").all_text_contents()
        assert len(labels) == 10 and len(set(labels)) == 10
        assert labels[0] == "LS · 1LS"
        codes = ["1LS", "1FL", "1LT", "2LT", "3LT", "1LZ", "2LZ", "2SA", "1LT-PC", "2LZ-EE"]
        # The assemblies and the byte-verified command-line versions go
        # through the same native decoder and GLB writer.
        for i, (label, code) in enumerate(zip(labels, codes, strict=True)):
            if i:
                trim.select_option(label=label)
            study(label)
            colors = page.get_by_role("group", name="Body color").get_by_role("button")
            expect(colors).to_have_count([6, 6, 7, 9, 9, 8, 8, 6, 7, 8][i])
            expect(colors.first).to_have_attribute("aria-pressed", "true")
            colors.last.click()
            expect(colors.last).to_have_attribute("aria-pressed", "true")
            if i in (3, 6, 7, 8, 9):
                snap(code)
            colors.first.click()
            view.select_option("dashboard")
            snap(code + "-dash")
            if i in (4, 6, 7):
                view.select_option("instruments")
                snap(code + "-dials")
            if i == 6:
                view.select_option("overhead")
                snap("LTZ-roof")
            view.select_option("quarter")
            button(page, "Body study").click()
            study(label)
            page.locator("summary").filter(has_text="Use in Blender").click()
            if (path.parent / "GLB").exists() or i in (0, 6, 9):
                data = result(page, "Export visible parts · GLB")
                app = extra(data)
                assert app["application"]["trim"] == label
                cli = path.parent / "GLB" / ("Malibu-2014-" + code + "-Visual-Study.glb")
                if cli.exists():
                    compare_files(cli, data)
                del data
            field(page, "Isolate part").select_option("frontWheelL")
            study(label, True)
            rating.click()
            tire = {
                0: "215/60R16",
                1: "215/60R16",
                2: "215/60R16",
                7: "225/55R17",
                8: "225/55R17",
                9: "245/45R19",
            }.get(i, "235/50R18")
            expect(info).to_contain_text("P" + tire)
            page.keyboard.press("Escape")
            if i == 6:
                snap("wheel")
            button(page, "Car").click()
            study(label)
            print(code, "selected, isolated, restored", flush=True)
        page.locator("#view").select_option("side")
        profile = page.locator("#surface").screenshot()
        with page.expect_download() as save:
            page.locator("#saveView").click()
        assert "malibu" in save.value.suggested_filename.lower()
        if captures:
            save.value.save_as(captures / "capture.png")
        button(page, "Body study").click()
        field(page, "Isolate part").select_option("hood")
        study(labels[-1], True)
        page.locator("summary").filter(has_text="Use in Blender").click()
        data = result(page, "Export visible parts · GLB")
        assert extra(data)["assessment"]["scope"] == "Hood"
        slide(page, "Separate parts", 63)
        expect(page.locator("#ruler")).to_be_disabled()
        assert sha256(result(page, "Export visible parts · GLB")).digest() == sha256(data).digest()
        button(page, "Check against a photo").click()
        expect(info).to_contain_text("Visual study")
        with page.expect_file_chooser() as chooser:
            button(page, "Choose photo").click()
        chooser.value.set_files({"name": "test.png", "mimeType": "image/png", "buffer": profile})
        expect(info).to_contain_text("front wheel first")
        canvas = page.locator(".photoCanvas")
        box = canvas.bounding_box()
        for x in (0.24, 0.74):
            canvas.click(position={"x": box["width"] * x, "y": box["height"] * 0.65})
        expect(info).to_contain_text("Drag F or R", timeout=38000)
        snap("photo")
        page.keyboard.press("Escape")
        expect(field(page, "Isolate part")).to_have_value("hood")
        button(page, "Car").click()
        study(labels[-1])
        expect(page.locator("#ruler")).to_be_enabled()
        button(page, "Dimensions").click()
        ready(page, "diagram")
        expect(button(page, "Show emergency placeholder")).to_have_count(0)
        snap("dimensions")
        button(page, "Car").click()
        study(labels[-1])
        page.set_viewport_size({"width": 390, "height": 844})
        expect(rating).to_be_in_viewport()
        expect(colors.last).to_be_in_viewport()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        snap("mobile")
        # Exercise the longest menu at the smallest supported widths. A
        # clipped swatch can be off-screen even with no document scroll.
        page.set_viewport_size({"width": 1440, "height": 900})
        trim.select_option(label=labels[3])
        study(labels[3])
        expect(colors).to_have_count(9)
        for width in (320, 365, 390, 479, 480, 545, 546, 665):
            page.set_viewport_size({"width": width, "height": 844})
            assert colors.evaluate_all("""cells => cells.every(cell => {
                const {left,top,width,height} = cell.getBoundingClientRect();
                return document.elementFromPoint(left+width/2,top+height/2)?.closest('button')===cell;
            })"""), width
        page.set_viewport_size({"width": 1440, "height": 900})
        button(page, "Find a car").click()
        field(page, "Search vehicles").fill("97 Regal GS")
        page.locator(".carTile").filter(has_text="Buick Regal").first.click()
        button(page, "Open car").click()
        ready(page, "diagram")
        button(page, "Find a car").click()
        field(page, "Search vehicles").fill("2014 Malibu 1LS")
        page.locator(".carTile").filter(has_text="Malibu").first.click()
        button(page, "Open car").click()
        study(labels[0])
        print("GLB, capture, separation, photo projection, mobile and vehicle selection passed.", flush=True)
        page.add_init_script("""const observer=new MutationObserver(()=>{
          const block=document.getElementById('data-review');
          if(block){observer.disconnect();block.id='test-missing';}
        });observer.observe(document,{childList:true,subtree:true});""")
        page.reload()
        expect(page.locator("#empty")).to_contain_text("does not include review", timeout=70000)
        expect(rating).to_be_hidden()
        expect(page.locator("#saveView")).to_be_disabled()
        expect(button(page, "Show emergency placeholder")).to_have_count(0)
        button(page, "Dimensions").click()
        ready(page, "diagram")
        page.evaluate("document.getElementById('test-missing').id='data-review'")
        button(page, "Car").click()
        study(labels[0])
        browser.close()
        assert not errors, errors
        print("Failure and retry passed. No substitution.")


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
