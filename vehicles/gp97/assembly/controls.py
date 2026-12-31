"""Lightweight local UI regressions. No renderer, 3D assets or network access."""

import argparse
import json
from contextlib import contextmanager
from math import dist
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from ..review.controls import overflow, stripped
from ..review.source_check import require


@contextmanager
def offline(file, channel, tag, expected_errors=()):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            channel=channel,
            headless=True,
            args=[
                "--disable-background-networking",
                "--disable-webgl",
                "--disable-gpu",
                "--disable-software-rasterizer",
                "--disable-component-update",
                "--disable-extensions",
                "--no-first-run",
            ],
        )
        try:
            page = browser.new_page(viewport=dict(width=1360, height=860), offline=True)
            page.set_default_timeout(4250)
            page.route("http**", lambda route: route.abort())
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)[:200]))
            page.on(
                "console",
                lambda c: (
                    errors.append(c.text[:180]) if c.type == "error" and "WebGL" not in c.text else None
                ),
            )
            page.goto(file.resolve().as_uri() + tag, wait_until="load")
            yield page
            assert len(errors) == len(expected_errors) and all(
                label in error for label, error in zip(expected_errors, errors, strict=True)
            ), errors
        finally:
            browser.close()


def download(page, label):
    with page.expect_download() as event:
        page.get_by_role("button", name=label, exact=True).click()
    return json.loads(event.value.path().read_bytes())


def garage(p, audit):
    def click(name):
        p.get_by_role("button", name=name, exact=True).click()

    def heading():
        return p.locator("#eyebrow").inner_text().lower()

    def panel(title):
        caption = p.get_by_text(title, exact=True).first
        parent = caption.locator("..")
        if parent.get_attribute("open") is None:
            caption.click()
        return parent

    def select(name):
        return p.locator('select[aria-label="' + name + '"]')

    assert "visual assembly study" in heading(), heading()
    assert p.locator("#subject").inner_text().startswith("1997 Pontiac Grand Prix")
    assert p.get_by_role("button", name="Download full sized version").is_enabled()
    click("Body study")
    controls = select("Isolate a part")
    assert controls.locator("option").count() == 1 + 8 + 48 + 311 - 2
    assert select("Wheel finish").input_value() == "polished"
    panel("Wheels, brakes and wipers")
    select("Wiper blades").select_option("service")
    controls.select_option("wiper.service.R")
    select("Wiper blades").select_option("manual")
    assert controls.input_value() == "wiper.manual.R"
    click("Reassemble")
    buttons = {
        "Cabin": "cabin",
        "Dashboard": "dash",
        "Powertrain": "engine",
        "Front hubs": "front",
        "Wheel faces": "corners",
        "Engine bay": "bay",
        "Underbody": "under",
        "Roof and glass": "glass",
    }
    for label, key in buttons.items():
        click(label)
        assert controls.input_value() == "study." + key
        if key in ("dash", "cabin"):
            assert "Choose Gauges" in p.locator("#inspector").inner_text()
        view = panel("Assembled dimensions")
        assert f"{audit['presets'][key]['triangles']:,}" in view.inner_text(), key
        doc = download(p, "Save measurements · JSON")
        assert doc["revision"] == audit["revision"]
        assert len(doc["parts"]) == audit["presets"][key]["parts"]
        click(label)
        assert controls.input_value() == ""
    controls.select_option("wheels.front.brakes.L")
    panel("Assembled dimensions")
    doc = download(p, "Save measurements · JSON")
    rotor = next(t for t in audit["extents"]["parts"] if t["key"] == "wheels.front.brakes.L")
    assert doc["parts"] == [rotor] and doc["units"] == "mm"
    click("Reassemble")
    panel("Visible layers")
    for label in ("Wheels, brakes and wipers", "Use in Blender", "Mesh dimensions and evidence"):
        panel(label)
    for w, h in [(1360, 860), (980, 660), (830, 950), (420, 910), (375, 812), (320, 680)]:
        p.set_viewport_size(dict(width=w, height=h))
        assert not overflow(p), (w, overflow(p))
        click("Body measurements")
        text = p.locator("#dialogContent").inner_text()
        assert "A is unresolved" in text and "740.5 mm" in text, text[:540]
        assert not overflow(p), (w, overflow(p))
        p.locator("#closeDialog").click()
    p.set_viewport_size(dict(width=1360, height=860))
    assert p.get_by_text("This uses the revised cap depth", exact=False).count() == 1
    click("Check against a photo")
    assert "Visual assembly study" in p.locator("#dialogContent").inner_text()
    p.locator("#closeDialog").click()
    assert not p.get_by_role("button", name="Front frame").count()
    click("Coupe")
    assert "dimensions only" in heading()
    click("Sedan")
    select("Trim").select_option(label="GT")
    assert "dimensions only" in heading()
    select("Trim").select_option(label="GTP")
    assert "visual assembly study" in heading()
    click("Find a car")
    assert "Visual assembly study" in p.locator("#dialogContent").inner_text()
    print("Garage controls, 8 studies, exact rotor readings, unsupported variants and 6 layouts passed")


def pointer(p, sample):
    """Click the two visible flange edges using real pointer events."""

    def loc(key):
        return p.locator("#" + key)

    p.evaluate("location.hash='reading=8'")
    expect(loc("sample")).to_have_value("7")
    doc = download(p, "Save measurement")
    loc("undo").click()
    loc("drawing").scroll_into_view_if_needed()
    # Let both the content and ResizeObserver settle. Immediate consecutive
    # clicks can hide a scale change caused by the first coordinate label.
    def stable_canvas():
        p.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        return loc("drawing").bounding_box()

    box = stable_canvas()
    left, bottom, right, top = sample["box"]
    scale = 0.95 * min((box["width"] - 38) / (right - left), (box["height"] - 105) / (top - bottom))
    for end in doc["points"]:
        u, v = end["point"]
        x = box["x"] + box["width"] / 2 + (u - (left + right) / 2) * scale
        y = box["y"] + box["height"] / 2 - (v - (bottom + top) / 2) * scale - 7
        p.mouse.click(x, y)
        assert stable_canvas() == box, "The ruler moved the drawing while picking an edge"
    manual = download(p, "Save measurement")
    assert "example" not in manual and manual["section"] == sample["cut"] + 1
    assert abs(doc["distanceMM"] - manual["distanceMM"]) < 0.05, manual
    for point in manual["points"]:
        assert point["part"] == "hub.flange.L" and point["evidence"] and not point["optional"]
        assert point["part"] in manual["view"]["visibleParts"]
    for reading in (doc, manual):
        contact = reading["points"][1]
        assert "wheels.front.brakes.L" in contact["coincidentParts"]
        assert [s["part"] for s in contact["coincidentSources"]] == contact["coincidentParts"]
        assert all(dist(s["vehicleMM"], contact["vehicleMM"]) <= 1.1e-8 for s in contact["coincidentSources"])
    assert "Also on" in loc("anchors").inner_text()
    # Saving can scroll the page. Pan from the current drawing center.
    loc("drawing").scroll_into_view_if_needed()
    after = stable_canvas()
    x, y = after["x"] + after["width"] / 2, after["y"] + after["height"] / 2
    p.mouse.move(x, y)
    p.mouse.down()
    p.mouse.move(x - 30, y - 35, steps=3)
    p.mouse.up()
    assert download(p, "Save measurement") == manual
    p.evaluate("location.hash='section=67'")
    expect(loc("station")).to_have_value("66")
    loc("message").wait_for(state="hidden")
    assert loc("save").is_disabled()
    # Only the last request may set the visible drawing, even if the other file arrives later.
    p.evaluate("""() => {
        for(const el of document.querySelectorAll('#presets button')) el.click()
    }""")
    loc("message").wait_for(state="hidden")
    assert p.locator("#presets button[aria-pressed=true]").inner_text() == "Rear axle"
    p.evaluate("location.hash='part=hub.stud.R'")
    expect(loc("part")).to_have_value("hub.stud.R")
    loc("message").wait_for(state="hidden")
    assert loc("part").input_value() == "hub.stud.R"


def wrong_section(html, channel):
    """A missing data callback and a valid but mismatched plane must both fail closed."""
    with TemporaryDirectory() as folder:
        test = Path(folder) / html.name
        test.write_bytes(html.read_bytes())
        dest = test.parent / "Sections"
        dest.mkdir()
        src = html.parent / "Sections"
        good = (src / "65.js").read_bytes()
        (dest / "65.js").write_bytes(good)
        (dest / "66.js").write_bytes(b"")
        with offline(
            test, channel, "#reading=8", ("Missing plane 66", "Section integrity check failed")
        ) as p:
            p.locator("#message").wait_for(state="hidden")
            assert p.locator("#save").is_enabled()
            p.locator("#right").click()
            for data in (good.replace(b"readPlane(65,", b"readPlane(66,"), (src / "66.js").read_bytes()):
                p.get_by_text("Cannot verify this section", exact=False).wait_for()
                assert p.locator("#summary").inner_text().startswith("0 visible")
                assert p.locator("#save").is_disabled()
                (dest / "66.js").write_bytes(data)
                p.locator("#redo").click()
            p.locator("#message").wait_for(state="hidden")
            assert p.locator("#station").input_value() == "66"
            assert not p.locator("#summary").inner_text().startswith("0 visible")


def worksheet(p, audit):
    def loc(key):
        return p.locator("#" + key)

    def ready():
        loc("message").wait_for(state="hidden")
        assert not loc("summary").inner_text().startswith("0 visible")

    def size(w, h):
        p.set_viewport_size(dict(width=w, height=h))
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), w
        over = p.evaluate("""() => [...document.querySelectorAll('button,h2,table,.side,.station,aside,.spec,.tabs,.plot')]
            .filter(e=>e.clientWidth && e.scrollWidth>e.clientWidth+1)
            .map(e=>[e.tagName,e.id,e.className,e.scrollWidth-e.clientWidth]).slice(0,6)""")
        assert not over, (w, over)

    ready()
    assert loc("station").locator("option").count() == 71
    assert loc("part").locator("option").count() == 312
    examples = p.evaluate("JSON.parse(document.querySelector('#index').textContent).examples")
    assert len(examples) == 17
    assert [entry["cut"] for entry in examples[-4:]] == [67, 68, 69, 70]
    for i, study in enumerate(examples):
        loc("sample").select_option(str(i))
        ready()
        assert loc("note").inner_text() == study["note"]
        assert loc("station").input_value() == str(study["cut"])
        doc = download(p, "Save measurement")
        assert doc["example"] == study["label"] and doc["revision"] == audit["revision"]
        assert abs(doc["distanceMM"] - study["lengthMM"]) < 1e-8
        assert doc["tableSha256"] == audit["tableSha256"]
        a, b = doc["points"]
        assert abs(dist(a["vehicleMM"], b["vehicleMM"]) - study["lengthMM"]) < 1e-8
        for point, (segment, fraction) in zip(doc["points"], study["points"], strict=True):
            assert segment == point["segment"] and fraction == point["fraction"]
            assert point["half"] in (0, 1) and point["polygon"] >= 0
        if i in (0, 7):
            for w, h in [(320, 680), (375, 812), (768, 920), (840, 740), (1160, 780), (1360, 900)]:
                size(w, h)
    loc("imperial").click()
    assert loc("value").inner_text().endswith(" in")
    loc("metric").click()
    loc("undo").click()
    assert loc("save").is_disabled()
    loc("ruler").click()
    for name in ("hub.stud.R", "wheels.front.brakes.R", "power.frontLoomL67", "backing"):
        loc("part").select_option(name)
        ready()
        assert loc("part").input_value() == name
        if name in ("backing", "power.frontLoomL67"):
            assert "optional" in loc("group").inner_text().lower(), loc("group").inner_text()
        loc("solo").click()
        assert loc("summary").inner_text().startswith("1 visible")
        loc("solo").click()
        loc("clear").click()
        ready()
    for control in ("glass", "left", "right", "lip"):
        loc(control).click()
        ready()
    loc("drawing").press("m")
    assert loc("measure").is_visible()
    loc("drawing").press("Escape")
    assert loc("measure").is_hidden()
    for w, h in [(1360, 900), (1210, 760), (976, 810), (832, 740), (768, 920), (375, 812)]:
        size(w, h)
        pointer(p, examples[7])
        print("Manual flange and stable drawing", w, h, flush=True)
    print("Guided and pointer readings, JSON, units, isolation, deep links and mobile layouts passed")


def run(html, report, tab, channel):
    audit = json.loads(report.read_bytes())
    if tab == "sections":
        require(
            html.stat().st_size < 1_000_000 and b'id="drawing"' in html.read_bytes(),
            "Expected a small section inspector",
        )
        with offline(html, channel, "") as page:
            worksheet(page, audit)
        wrong_section(html, channel)
        print("Rejected missing and incorrect planes and restored the matched section")
        return
    with TemporaryDirectory() as folder:
        file = Path(folder) / "garage.html"
        file.write_bytes(stripped(html))
        with offline(file, channel, "#grand-prix") as page:
            garage(page, audit)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("html", type=Path)
    cli.add_argument("report", type=Path)
    cli.add_argument("tab", choices=("garage", "sections"))
    cli.add_argument("--channel", default="chrome")
    args = cli.parse_args()
    run(args.html, args.report, args.tab, args.channel)
