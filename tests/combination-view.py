"""Offline 3800 checks. The optional output directories hold local review files."""

import argparse
import json
import struct
from pathlib import Path
from urllib.parse import quote

from garage import button, drawn_scale, expect, field, ready, result, select_file, slide, sync_playwright


def glb_header(blob):
    magic, version, size, n, section = struct.unpack_from("<4s4I", blob)
    assert magic == b"glTF" and version == 2 and size == len(blob) and section == 0x4E4F534A
    return json.loads(blob[20 : 20 + n])


def no_overflow(page):
    sizes = page.evaluate("""() => [...document.querySelectorAll(
        'body, #nav, #inspector, .top, dialog[open], dialog[open] #dialogContent'
    )].map(el => [el.id || el.tagName, el.clientWidth, el.scrollWidth])""")
    assert all(w + 2 >= s for _, w, s in sizes), sizes


def inspect(page, shot, write):
    def choose(name, value):
        field(page, name).select_option(value)

    def dock(name):
        page.locator("#dock").get_by_role("button", name=name, exact=True).click()

    def parts():
        return set(
            field(page, "Inspect engine part")
            .locator("option")
            .evaluate_all("rows => rows.map(row=>row.value).filter(Boolean)")
        )

    def record(name):
        summary = page.locator("summary").filter(has_text="Export visible parts")
        if not summary.evaluate("el=>el.parentElement.open"):
            summary.click()
        raw = result(page, "Download concept GLB")
        data = glb_header(raw)
        ref = json.loads(result(page, "Save evidence and datums"))
        assert data["asset"]["extras"]["build"] == ref["build"]
        assert data["asset"]["extras"]["comparison"] == ref["comparison"]
        assert data["asset"]["extras"]["pose"] == "Assembled"
        assert "Standalone visual concept" in ref["scope"]
        assert {n["extras"]["part"] for n in data["nodes"] if "mesh" in n} == set(ref["components"])
        write(name + ".glb", raw)
        write(name + "-evidence.json", json.dumps(ref, ensure_ascii=False, indent=2).encode())
        return raw, ref

    def picture(name):
        expect(page.locator(".pairedImages canvas")).to_have_count(2)
        no_overflow(page)
        shot(name)
        data = result(page, "Save comparison")
        assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 110000
        w, h = struct.unpack_from(">II", data, 16)
        assert w >= 2300 and h >= 1000
        write(name + ".png", data)

    ready(page, "combinations")
    expect(field(page, "Engine combination")).to_have_value("l67-v")
    expect(page.locator("#eyebrow")).to_contain_text("fit unverified")
    expect(field(page, "Pulley").locator("option")).to_have_count(15)
    assert {"gen5", "lower5", "throttleL67", "fuelRailL67", "cable5"} <= parts()
    assert not {"m90", "etc", "returnless32"} & parts()
    scale = drawn_scale(page)
    surface = page.locator("#surface canvas")
    surface.click()
    assert field(page, "Inspect engine part").input_value()
    button(page, "Clear").click()
    page.locator("#ruler").click()
    surface.click()
    expect(field(page, "Inspect engine part")).to_have_value("")
    page.locator("#ruler").click()
    write("l67-gen-v-and-l32.json", result(page, "Save pair"))
    button(page, "Side by side").click()
    picture("l67-gen-v-and-l32")
    field(page, "Highlight changes").check()
    picture("l67-l32-highlights")
    page.locator("#dialog summary").filter(has_text="Model changes").click()
    expect(page.locator("#dialogContent")).to_contain_text("Only in B")
    field(page, "Highlight changes").uncheck()
    choose("Compare system", "inlet")
    choose("Compare angle", "axon")
    picture("cable-and-electronic")
    page.keyboard.press("Escape")
    assert drawn_scale(page) == scale
    button(page, "B · L32").click()
    assert drawn_scale(page) == scale
    donor = "US Grand Prix · base application"
    expect(field(page, donor)).to_have_value("2004-GTP")
    expect(field(page, donor).locator("option")).to_have_count(6)
    expect(field(page, "Throttle and meter")).to_have_count(0)
    assert {"oil", "etc", "gpDuct", "gpMeter", "returnless32", "pressure32"} <= parts()
    assert not {"castPan", "fprL67", "throttleL67", "cable5"} & parts()
    field(page, "Engine cover · reference").check()
    assert "shieldL32" in parts()
    choose(donor, "2007-GT")
    assert {"castPan", "shieldL32"} <= parts() and "oil" not in parts()
    shot("l32-covered")
    field(page, "Engine cover · reference").uncheck()
    write("l32-2007.json", result(page, "Save build"))
    _, ref = record("l32-2007")
    assert ref["components"]["pistonsL67"]["scope"] == "proxy"
    print("Matched views, scale, picking, ruler priority, donor years and cover passed.", flush=True)

    button(page, "A · L67").click()
    for name, value in [
        ("Throttle and meter", "northstar"),
        ("Pulley", "325"),
        ("Blower stack", "short"),
        ("Fuel rail", "logs"),
    ]:
        choose(name, value)
    assert {"star5", "starThrottle", "lq4", "short5", "wheel325", "billet", "logReturn2540"} <= parts()
    assert not {"star3", "cable5", "throttleL67", "logPlug", "etc", "pulley38"} & parts()
    saved = result(page, "Save build")
    write("l67-northstar.json", saved)
    config = json.loads(saved)
    pair = result(page, "Save pair")
    write("northstar-and-l32.json", pair)
    both = json.loads(pair)
    assert both["A"] == config and both["B"]["choice"]["donor"] == "2007-GT"
    dock("Top end")
    page.locator("#view").select_option("axon")
    button(page, "Side by side").click()
    expect(field(page, "Compare system")).to_have_value("top")
    picture("northstar-and-l32")
    choose("Compare system", "injectors")
    picture("injectors")
    choose("Compare system", "pulley")
    choose("Compare angle", "other")
    picture("modular-and-press")
    page.keyboard.press("Escape")
    top, ref = record("northstar-top")
    assert ref["comparison"]["riseMM"] == 25.4 and ref["poses"]["fprL67"]["rotation"]
    assert ref["solids"]["star5"]["axesAndRadiiMM"][0][2] == 37.5
    slide(page, "Separate parts", 60)
    expect(page.locator("#ruler")).to_be_disabled()
    assert result(page, "Download concept GLB") == top
    dock("Assemble")
    expect(page.locator("#ruler")).to_be_enabled()
    field(page, "Find engine part").fill("northstar adapter")
    page.locator(".engineMatches button").filter(has_text="adapter · Gen V").first.click()
    button(page, "Isolate").click()
    _, ref = record("gen-v-adapter")
    assert list(ref["components"]) == ["star5"]
    button(page, "B · L32").click()
    expect(field(page, "Inspect engine part")).to_have_value("")
    assert "etc" in parts()
    button(page, "A · L67").click()
    choose("Engine system", "pulley")
    _, ref = record("modular-325")
    assert set(ref["components"]) == {"mpsHub", "mpsScrews", "wheel325"}
    assert ref["comparison"]["drive"]["outerMM"] == 82.55
    print("Isolated adapter, assembled GLB, evidence, stack, regulator and modular drive passed.", flush=True)

    dock("Engine")
    button(page, "Copy A to B").click()
    expect(page.locator("#inspector")).to_contain_text("0 differences")
    button(page, "Undo copy to B").click()
    button(page, "B · L32").click()
    expect(field(page, donor)).to_have_value("2007-GT")
    select_file(page, "Open build", saved)
    expect(field(page, "Throttle and meter")).to_have_value("northstar")
    assert result(page, "Save build") == saved
    invalid = {**config, "choice": {**config["choice"], "throttle": "etc"}}
    select_file(page, "Open build", json.dumps(invalid).encode())
    expect(page.locator("#dialogContent")).to_contain_text("does not belong")
    button(page, "Go back").click()
    assert result(page, "Save build") == saved
    before = result(page, "Save pair")
    bad_pair = {
        **both,
        "A": both["B"],
        "B": {**both["B"], "geometry": "old revision"},
    }
    select_file(page, "Open pair", json.dumps(bad_pair).encode())
    expect(page.locator("#dialogContent")).to_contain_text("this version")
    button(page, "Go back").click()
    assert result(page, "Save pair") == before
    select_file(page, "Open pair", pair)
    expect(button(page, "Restore previous pair")).to_be_visible()
    assert result(page, "Save pair") == pair
    button(page, "Restore previous pair").click()
    expect(button(page, "Restore previous pair")).to_have_count(0)
    assert result(page, "Save pair") == before
    expect(button(page, "B · L67")).to_have_attribute("aria-pressed", "true")
    choose("Pulley", "255")
    choose("Blower stack", "full")
    expect(page.locator("#inspector")).to_contain_text("snout machining")
    expect(page.locator("#inspector")).to_contain_text("2.25 in core")
    choose("Blower stack", "insulator")
    choose("Fuel rail", "lift")
    assert "liftKit" in parts()
    choose("Blower stack", "quarter")
    expect(field(page, "Fuel rail")).to_have_value("standard")
    assert "liftKit" not in parts()
    choose("Engine combination", "l36-alloy")
    assert {"pistonsL36", "lowerL36", "throttleL36", "upper26", "cable5"} <= parts()
    expect(field(page, "Pulley")).to_have_count(0)
    dock("Inlet")
    _, ref = record("l36-alloy-cable")
    assert ref["poses"]["throttleL36"]["rotation"]
    choose("Engine combination", "l26")
    choose(donor, "2008-Base")
    assert {"upper26", "returnless26", "castPan", "seatsL36"} <= parts()
    choose("Engine combination", "l26-v")
    expect(field(page, donor)).to_have_value("2008-Base")
    assert {"pistonsL36", "seatsL67", "gen5", "lower5", "returnless32"} <= parts()
    expect(page.locator("#inspector")).to_contain_text("naturally aspirated short block")
    for width in (1210, 1025, 920, 800, 390, 320):
        page.set_viewport_size({"width": width, "height": 844})
        no_overflow(page)
    button(page, "Side by side").click()
    no_overflow(page)
    shot("mobile")
    page.keyboard.press("Escape")
    page.set_viewport_size({"width": 1440, "height": 900})
    print(
        "Local saves, copy and undo, invalid combinations, warnings, NA retention and mobile passed.",
        flush=True,
    )

    def example(name, system, angle="axon"):
        write(name + ".json", result(page, "Save pair"))
        choose("Engine system", system)
        button(page, "Side by side").click()
        expect(field(page, "Compare system")).to_have_value(system)
        choose("Compare angle", angle)
        picture(name)
        page.keyboard.press("Escape")
        dock("Engine")

    # The previous pair has A on a Gen V L67 and B on an L26 top swap.
    choose("Engine combination", "l67-v")
    button(page, "A · L67").click()
    choose("Engine combination", "l67")
    assert {"m90", "lowerL67"} <= parts() and "gen5" not in parts()
    example("l67-gen-iii-and-v", "blower")
    choose("Throttle and meter", "northstar")
    assert "star3" in parts() and "star5" not in parts()
    button(page, "B · L67").click()
    choose("Throttle and meter", "northstar")
    assert "star5" in parts() and "star3" not in parts()
    example("northstar-intakes", "inlet")
    example("northstar-adapters", "adapter", "side")
    choose("Engine combination", "l32-cable")
    choose(donor, "2007-GT")
    assert {"cable5", "fuelRailL67", "castPan"} <= parts() and "etc" not in parts()
    button(page, "A · L67").click()
    choose("Engine combination", "l32")
    choose(donor, "2007-GT")
    example("l32-controls", "top")
    choose("Engine combination", "l36")
    button(page, "B · L32").click()
    choose("Engine combination", "l26")
    choose(donor, "2008-Base")
    example("l36-and-l26", "top")
    choose("Engine combination", "l67-v")
    choose("Blower stack", "full")
    button(page, "A · L36").click()
    choose("Engine combination", "l67-v")
    choose("Blower stack", "short")
    example("stack-heights", "core")
    if button(page, "Rail surface check").count():
        button(page, "Rail surface check").click()
        expect(field(page, "Engine system")).to_have_value("railCheck")
        expect(page.locator("#subtitle")).to_contain_text("Cyan dots")
        shot("crossing-locations")
        rail, ref = record("rail-and-case")
        assert "sites" not in json.dumps(ref["comparison"]["railReview"])
        assert any(hit["upper"] for hit in ref["comparison"]["railReview"]["crossings"])
        assert set(ref["components"]) == {"fuelRailL67", "short5", "lower5", "gen5", "nose5"}
        slide(page, "Separate parts", 75)
        expect(page.locator("#subtitle")).to_contain_text("Reassemble")
        assert result(page, "Download concept GLB") == rail
        dock("Assemble")
        dock("Engine")
        button(page, "B · L67").click()
        choose("Blower stack", "short")
        choose("Fuel rail", "lift")
        example("rail-lift", "railCheck")
        choose("Blower stack", "direct")
        button(page, "A · L67").click()
        choose("Engine combination", "l67")
        example("rail-baselines", "railCheck")
        print("Rail overlays, stock observations and assembled export boundaries passed.", flush=True)
    print("L67 blowers, both Northstar plates, L32 controls and naturally aspirated pair passed.", flush=True)

    button(page, "Series II study").click()
    ready(page, "series")
    assert "m90" in parts() and "gen5" not in parts()
    button(page, "Garage").click()
    ready(page, "riviera")
    button(page, "3800 guide").click()
    choose("3800 family", "earlyL67")
    expect(page.locator("#dialogContent")).to_contain_text("Catalog only")
    choose("3800 family", "L32")
    field(page, "3800 application").select_option(label="2006 Pontiac Grand Prix GT")
    button(page, "Show vehicle record").click()
    expect(page.locator("#subject")).to_contain_text("2006 Pontiac Grand Prix")
    ready(page, "diagram")
    expect(page.locator("#subtitle")).to_contain_text("GT")
    expect(page.locator(".engineFamily")).to_contain_text("L32 · Series III")
    expect(button(page, "Inspect L67 engine")).to_have_count(0)
    button(page, "Study L32 donor parts").click()
    ready(page, "combinations")
    expect(field(page, donor)).to_have_value("2006-GT")
    print("Engine handoff, earlier L67, Garage gating and 2006 GT donor passed.", flush=True)
    return pair


def catalog(page):
    expect(button(page, "3800 guide")).to_be_visible(timeout=60000)
    expect(button(page, "Compare 3800 builds")).to_have_count(0)
    button(page, "3800 guide").click()
    expect(field(page, "3800 family").locator("option")).to_have_count(7)
    field(page, "3800 family").select_option("L32")
    expect(field(page, "3800 application").locator("option")).to_have_count(6)
    field(page, "3800 application").select_option(label="2007 Pontiac Grand Prix GT")
    button(page, "Show vehicle record").click()
    ready(page, "diagram")
    expect(page.locator("#subject")).to_contain_text("2007 Pontiac Grand Prix")
    expect(page.locator(".engineFamily")).to_contain_text("L32 · Series III")
    expect(button(page, "Study L32 donor parts")).to_have_count(0)
    expect(page.locator("#data-study")).to_have_count(0)
    print("Catalog, trim selection and private asset boundary passed.", flush=True)


def run(html, shots=None, exports=None, catalog_only=False):
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(offline=True, viewport={"width": 1440, "height": 900})
        page.set_default_timeout(30000)
        page.on("pageerror", lambda e: errors.append(str(e)))

        def shot(name):
            if shots:
                shots.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=shots / (name + ".jpg"), quality=95)

        def write(name, data):
            if exports:
                exports.mkdir(parents=True, exist_ok=True)
                (exports / name).write_bytes(data)

        try:
            url = html.resolve(strict=True).as_uri()
            if catalog_only:
                page.goto(url, timeout=90000)
                catalog(page)
                assert not errors, errors
                return
            page.goto(url + "#3800=l67-v", timeout=90000)
            pair = inspect(page, shot, write)
            page.goto(url + "#3800=pair&pair=" + quote(pair), timeout=90000)
            page.reload(timeout=90000)
            ready(page, "combinations")
            assert result(page, "Save pair") == pair
            print("Both builds reopened from the offline link and matched the saved pair.", flush=True)
            page.goto(url + "#3800=l32&donor=2008-Base", timeout=90000)
            page.reload(timeout=90000)
            expect(page.locator("#empty")).to_contain_text("does not belong")
            expect(page.locator("#saveView")).to_be_disabled()
            assert not errors, errors
        except Exception:
            print(errors, flush=True)
            shot("investigate")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--shots", type=Path)
    parser.add_argument("--exports", type=Path)
    parser.add_argument(
        "--catalog-only", action="store_true", help="Check an edition without the local study"
    )
    args = parser.parse_args()
    run(args.html, args.shots, args.exports, args.catalog_only)
