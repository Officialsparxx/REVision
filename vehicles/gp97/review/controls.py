"""Offline control and layout check. Never launch the heavy page or create a 3D context."""

import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright


def stripped(file):
    raw = file.read_bytes()
    page, count = re.subn(rb'<script type="application/octet-stream"[^>]+>[^<]*</script>', b"", raw)
    if count == 0 or len(page) > 5_000_000 or b'application/octet-stream" id="data-' in page:
        raise ValueError("Expected a stripped REVision interface")
    print(count, "assets omitted from temporary controls check,", len(page), "bytes")
    return page


def overflow(page):
    return page.evaluate("""() => [...document.querySelectorAll('#inspector *, #dialog *')].filter(
      e=>e.clientWidth && e.scrollWidth-e.clientWidth>3 && !['SELECT','OPTION','INPUT'].includes(e.tagName)
      ).slice(0,6).map(e=>[e.tagName, e.className, e.scrollWidth-e.clientWidth])""")


def inspect(p, report, cradle):
    def button(s):
        return p.get_by_role("button", name=s, exact=True)

    def select(s):
        return p.locator('select[aria-label="' + s + '"]')

    def expand(s):
        title = p.get_by_text(s, exact=True).first
        parent = title.locator("..")
        if parent.get_attribute("open") is None:
            title.click()
        return parent

    def close():
        p.locator("#closeDialog").click()

    def heading():
        return p.locator("#eyebrow").inner_text().lower()

    assert "visual exterior study" in heading()
    assert p.locator("#subject").inner_text().startswith("1997 Pontiac Grand Prix")
    assert button("Download full sized version").is_enabled()
    assert "Included in this viewer" in p.locator("#inspector").inner_text()
    assert button("Sedan").get_attribute("aria-pressed") == "true"
    assert not button("Show emergency placeholder").count()
    button("Body study").click()
    assert select("Isolate a part").locator("option").count() == 95
    assert select("Wheel finish").input_value() == "polished"
    expand("Wheels, brakes and wipers")
    assert ("flange and the estimated rotor web" in p.locator("#inspector").inner_text()) == cradle
    select("Wheel finish").select_option("white")
    select("Wiper blades").select_option("service")
    assert select("Wheel finish").input_value() == "white"
    select("Isolate a part").select_option("wiper.service.R")
    select("Wiper blades").select_option("manual")
    assert select("Isolate a part").input_value() == "wiper.manual.R"
    button("Reassemble").click()
    title = "Assembled dimensions"
    panel = expand(title)
    assert f"{report['glb']['triangles']:,}" in panel.inner_text()
    assert f"{report['extents']['span'][0]:,.1f}".removesuffix(".0") in panel.inner_text()
    select("Isolate a part").select_option("wheels.front.brakes.L")
    bounds = expand(title)
    assert "14,072" in bounds.inner_text()
    assert bounds.locator("tbody tr").all_inner_texts() == [
        "X left\t784\t836\t52",
        "Y aft\t-139\t139\t278",
        "Z up\t-139\t139\t278",
    ]
    with p.expect_download() as event:
        button("Save measurements · JSON").click()
    doc = json.loads(event.value.path().read_bytes())
    assert doc["parts"][0]["key"] == "wheels.front.brakes.L"
    assert doc["revision"] == report["revision"] and doc["units"] == "mm"
    select("Isolate a part").select_option("wheels.rear.covers.R")
    assert "22,340" in expand(title).inner_text()
    button("Reassemble").click()
    panel = expand(title)
    expand("Visible layers")
    for count, name in enumerate(("Heater grid", "Inside mirror"), start=73):
        control = p.get_by_role("checkbox", name=re.compile(name))
        assert not control.is_checked()
        control.check()
        assert control.is_checked()
        assert f"{count} visible parts" in panel.inner_text()
    for name in ("Wheels, brakes and wipers", "Use in Blender", "Mesh dimensions and evidence"):
        expand(name)
    for w, h in [(1360, 850), (980, 660), (830, 950), (420, 910), (375, 812), (320, 680)]:
        p.set_viewport_size(dict(width=w, height=h))
        issues = overflow(p)
        assert not issues, (w, issues)
        button("Body measurements").click()
        text = p.locator("#dialogContent").inner_text()
        assert "816.5 mm" in text and "A is unresolved" in text
        assert p.locator("#dialogContent svg.sideDrawing").count() == 1
        issues = overflow(p)
        assert not issues, (w, issues)
        close()
        # The real dock stays hidden without WebGL. Check its CSS in this disposable page only.
        fits = p.locator("#dock").evaluate("""dock=>{
           dock.style.setProperty('display','flex','important');
           const within=(a,b)=>a.left>=b.left-1&&a.right<=b.right+1;
           const bounds=dock.getBoundingClientRect(), buttons=[...dock.querySelectorAll('button')];
           const ok=buttons.length===8 && within(bounds,{left:0,right:innerWidth}) &&
               buttons.every(b=>b.clientWidth>=18 && within(b.getBoundingClientRect(),bounds));
           dock.style.removeProperty('display');
           return ok;
        }""")
        assert fits, w
    p.set_viewport_size(dict(width=1360, height=860))
    button("Check against a photo").click()
    assert "Visual exterior study" in p.locator("#dialogContent").inner_text()
    close()
    assert bool(button("Front frame").count()) == cradle
    if cradle:
        button("Front frame").click()
        assert "front cradle study" in heading()
    button("Coupe").click()
    assert ("front cradle study" if cradle else "dimensions only") in heading()
    download = button("Download full sized version")
    assert download.count() == 0 or not download.is_enabled()
    button("Sedan").click()
    select("Trim").select_option(label="GT")
    assert "dimensions only" in heading()
    assert button("Show emergency placeholder").count()
    select("Trim").select_option(label="GTP")
    assert "visual exterior study" in heading()
    button("Find a car").click()
    assert "1997 GTP sedan · Visual exterior study" in p.locator("#dialogContent").inner_text()
    close()
    button("Compare cars").click()
    assert "matching configurations" in p.locator("#dialogContent").inner_text()
    close()
    print("Garage controls, part measurements, comparison and layouts from 320 to 1360 px passed.")


def worksheet(page, report):
    """Every component must select a real cut. Use the UI for units and downloads."""
    assert page.locator("#part option").count() == 77
    assert page.locator("#plane option").count() == 29
    assert page.locator("#plot circle").count() == 31
    assert "76.5" in page.locator("#glass").inner_text()
    if report["datums"]:
        assert page.locator("#overlap").inner_text() == "7 mm"
        assert page.locator("#tested").inner_text() == "36 / 36"
        page.locator("#hubSide").select_option("R")
        page.locator("#sample").press("End")
        assert "Radius 68 mm" in page.locator("#sampleRead").inner_text()
        assert "1.5 mm" in page.locator("#centering").inner_text()
        page.locator("#inch").click()
        assert page.locator("#overlap").inner_text() == "0.276 in"
        page.locator("#mm").click()
    # Selecting a trace must keep the inspected cut, even for a long panel.
    page.locator("#next").click()
    station = page.locator("#position").input_value()
    page.locator('#cross g[data-part="quarterRoof"] path').last.dispatch_event("click")
    assert page.locator("#position").input_value() == station
    assert page.locator("#part").input_value() == "quarterRoof"
    checked = page.evaluate("""() => {
      const select=document.getElementById('part');
      const button=document.getElementById('zoom');
      return Array.from(select.options).slice(1).map(o=>{
        select.value=o.value;
        select.dispatchEvent(new Event('change'));
        if(button.disabled)return o.value+' disabled';
        // Zoom rebuilds the chart. Query the live trace after it has been drawn.
        if(button.getAttribute('aria-pressed')!=='true')button.click();
        const paths=Array.from(document.querySelectorAll('#cross g')).filter(g=>g.dataset.part===o.value);
        if(paths.length!==1||paths[0].getAttribute('opacity')!=='1')return o.value+' missing';
        const box=paths[0].getBBox(), v=document.getElementById('cross').viewBox.baseVal;
        if ((!box.width&&!box.height)||box.x<v.x || box.y<v.y || box.x+box.width>v.x+v.width || box.y+box.height>v.y+v.height)return o.value+' bounds';
        return '';
      }).filter(Boolean)
    }""")
    assert not checked, checked
    page.locator("#part").select_option("wheels.front.brakes.L")
    if page.locator("#zoom").get_attribute("aria-pressed") != "true":
        page.locator("#zoom").click()
    assert page.locator("#cross").evaluate("e=>getComputedStyle(e).overflow") == "hidden"
    page.locator("#inch").click()
    assert (
        "10.944" in page.locator("#bounds").inner_text() or "10.945" in page.locator("#bounds").inner_text()
    )
    with page.expect_download() as event:
        page.locator("#save").click()
    data = json.loads(event.value.path().read_bytes())
    rotor = next(p for p in report["extents"]["parts"] if p["key"] == "wheels.front.brakes.L")
    assert data["units"] == "mm" and data["parts"] == [rotor] and data["span"] == rotor["span"]
    page.locator("#ruler").click()
    page.locator("#vertical").click()
    assert "10.9444 in" in page.locator("#result").inner_text(), page.locator("#result").inner_text()
    assert page.locator("#cross .points circle").count() == 2
    page.locator("#mm").click()
    assert "Distance 277.987 mm" in page.locator("#result").inner_text()
    with page.expect_download() as event:
        page.locator("#record").click()
    reading = json.loads(event.value.path().read_bytes())
    assert reading["revision"] == data["revision"] and reading["tableSha256"] == data["tableSha256"]
    # The reloaded STEP mesh cuts between the extremal vertices on this plane.
    # Do not replace its actual chord with the solid's nominal 278 mm diameter.
    assert reading["units"] == "mm" and abs(reading["distance"] - 277.98659035) < 1e-6
    for i, pick in enumerate(reading["points"]):
        assert pick["key"] == rotor["key"] and pick["material"] == "cast"
        assert 0 <= pick["face"] < rotor["triangles"] and pick["row"] >= 0
        assert pick["xyz"][1] == 0 and abs(pick["xyz"][2] - (-1, 1)[i] * reading["distance"] / 2) < 1e-8
    # Pointer events can be quantized to whole CSS pixels. Verify the nearest
    # surface in screen space separately from the exact extrema above.
    page.locator("#clear").click()
    assert page.locator("#record").is_disabled()
    targets = []
    for pick in reading["points"]:
        x, _, z = pick["xyz"]
        pos = page.locator("#cross").evaluate(
            """(s,xy)=>{
          const p=new DOMPoint(...xy).matrixTransform(s.getScreenCTM());
          return [p.x+.1,p.y];
        }""",
            [x, -z],
        )
        targets.append(pos)
        page.mouse.click(*pos)
    assert page.locator("#record").is_enabled()
    snapped = page.locator("#cross .points circle").evaluate_all("""dots=>dots.map(c=>{
        const p=new DOMPoint(c.cx.baseVal.value,c.cy.baseVal.value).matrixTransform(c.getScreenCTM());
        return [p.x,p.y];
    })""")
    assert len(snapped) == 2
    for (x, y), (a, b) in zip(snapped, targets):
        assert (x - a) ** 2 + (y - b) ** 2 < 2.0**2, (snapped, targets)
    page.locator("#lateral").click()
    assert "ΔX +52" in page.locator("#result").inner_text()
    page.locator("#snap").uncheck()
    assert page.locator("#record").is_disabled()
    page.locator("#lateral").click()
    assert page.locator("#record").is_enabled()
    page.locator("#snap").check()
    page.locator("#vertical").click()
    page.locator("#position").focus()
    page.keyboard.press("End")
    assert page.locator("#record").is_disabled()
    assert page.locator("#return").is_visible()
    page.locator("#return").click()
    assert "Front axle" in page.locator("#plane option:checked").inner_text()
    page.locator("#vertical").click()
    page.locator("#column").focus()
    page.keyboard.press("Home")
    assert "Column 100 " in page.locator("#pixelRead").inner_text()
    page.keyboard.press("End")
    assert "Column 1600 " in page.locator("#pixelRead").inner_text()
    page.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
    assert "DW01288" in page.locator("#partNumbers").inner_text()
    assert "3.7 px" in page.locator("#edgeTest").inner_text()
    assert "+109" in page.locator("#planTable").inner_text()
    page.locator("#planRow").press("End")
    assert "+113" in page.locator("#planTable").inner_text()
    with page.expect_download() as event:
        page.locator("#savePlan").click()
    marks = json.loads(event.value.path().read_bytes())
    assert marks["revision"] == report["revision"] and marks["units"] == "mm"
    assert len(marks["rows"]) == 11 and all(len(r["hits"]) == 4 for r in marks["rows"])
    assert "901" in page.locator("#paneData").inner_text()
    assert "1,513" in page.locator("#paneData").inner_text()
    assert "50%" in page.locator("#paneLocation").inner_text()
    assert page.locator("#paneWidth path").count() == 2
    page.locator("#paneSection").press("Home")
    assert "1,636.3" in page.locator("#paneData").inner_text()
    page.locator("#paneSection").press("End")
    assert "1,353.7" in page.locator("#paneData").inner_text()
    assert "15 mm" in page.locator("#projection").inner_text()
    page.locator("#rearPane").click()
    assert "DB09114" in page.locator("#partNumbers").inner_text()
    assert "1,175" in page.locator("#paneData").inner_text()
    page.locator("#paneSection").press("ArrowLeft")
    page.locator("#paneSection").press("ArrowLeft")
    assert "1,355.3" in page.locator("#paneData").inner_text()
    page.locator("#inch").click()
    assert "36.8 × 55" in page.locator("#paneData").inner_text()
    page.locator("#mm").click()
    assert "76.5 mm" in page.locator("#projection").inner_text()
    assert page.locator("#panePlot path").count() == 2
    page.locator("#surrounds").evaluate("e => e.open = false")
    for code, title in (("A", "Hood and windshield"), ("B", "Rear glass and trunk lid")):
        page.locator("#trace" + code).click()
        assert page.locator("#edgeTitle").inner_text() == title
        buttons = page.locator("#edgePoints button")
        assert buttons.count() == 6
        for i in range(6):
            buttons.nth(i).click()
            assert page.locator("#edgeRead").inner_text().startswith(buttons.nth(i).inner_text())
            assert buttons.nth(i).get_attribute("aria-pressed") == "true"
            assert page.locator("#edgePoints [aria-pressed=true]").count() == 1
    assert "+76.5" in page.locator("#edgePoints").inner_text()
    assert "742.3" in page.locator("#edgePoints").inner_text()
    page.locator("#inch").click()
    assert "29.223" in page.locator("#edgePoints").inner_text()
    assert page.locator("#edgeRead").inner_text().startswith("Lid crest")
    with page.expect_download() as event:
        page.locator("#saveEdges").click()
    edges = json.loads(event.value.path().read_bytes())
    assert edges["units"] == "mm" and edges["revision"] == report["revision"]
    assert edges["tableSha256"] == report["extents"]["tableSha256"]
    assert edges["A"]["model"] is None and edges["B"]["model"] == report["inspection"]["B"]
    assert len(edges["A"]["segmentsYZ"]) + len(edges["B"]["segmentsYZ"]) == 115
    for side in ("A", "B"):
        for pick in edges[side]["marks"]:
            assert any(
                p["row"] == pick["row"]
                and p["face"] == pick["face"]
                and p["material"] == pick["material"]
                and pick["xyz"][1:] in [p["a"], p["b"]]
                for p in edges[side]["segmentsYZ"]
            )
    page.locator("#mm").click()
    page.locator("#edgeA").click()
    assert "A stays open" in page.locator("#edgeExplanation").inner_text()
    page.locator("#edgeB").click()
    page.locator("#edgePlot").locator("circle").first.click()
    assert page.locator("#edgePoints button[aria-pressed=true]").inner_text() == "Band bottom"
    for code in ("C", "D", "E"):
        page.locator("#trace" + code).click()
        assert page.locator("#referenceReadout").inner_text().startswith(code + " · Δ")
        with page.expect_download() as event:
            page.locator("#record").click()
        record = json.loads(event.value.path().read_bytes())
        axis = 0 if code == "E" else 2
        survey = report["measurements"]["survey"]
        assert record["comparison"]["id"] == code
        assert abs(record["delta"][axis] - survey["model"][code]) < 1e-7
        assert abs(record["comparison"]["difference"] - survey["difference"][code]) < 1e-7
        assert all(
            hit["xyz"][1] == survey["roofStation" if code == "E" else "station"] for hit in record["points"]
        )
        assert [point["material"] for point in record["points"]] == {
            "C": ["solar", "solar"],
            "D": ["paint", "solar"],
            "E": ["seal", "seal"],
        }[code]
    for w in (1360, 1001, 851, 820, 570, 390, 360, 320):
        page.set_viewport_size(dict(width=w, height=850))
        for u in ["mm", "inch"]:
            page.locator("#" + u).click()
            issues = page.evaluate("""()=>[...document.querySelectorAll('body, main, .panel, .bar, .row, table, details, .choices, .stationLabel')].filter(e=>
               e.clientWidth && e.scrollWidth-e.clientWidth>2).map(e=>[e.id,e.className,e.scrollWidth-e.clientWidth])""")
            assert not issues, (w, u, issues)
    page.locator("#reset").click()
    assert page.locator("#part").input_value() == ""
    assert not page.locator("#reading").is_visible()
    print(
        "Inspection worksheet passed. All 76 components, zoom, ruler, panes, conversion, JSON and narrow views checked."
    )


def run(html, report, cradle, channel, charts):
    with TemporaryDirectory() as folder, sync_playwright() as pw:
        sample = Path(folder) / "interface.html"
        if charts:
            if (
                html.stat().st_size > 5_000_000
                or b'id="cross"' not in html.read_bytes()
                or b"application/octet-stream" in html.read_bytes()
            ):
                raise ValueError("Expected the lightweight inspection page")
            sample.write_bytes(html.read_bytes())
        else:
            sample.write_bytes(stripped(html))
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
            page = browser.new_page(viewport={"width": 1360, "height": 860}, offline=True)
            page.set_default_timeout(3000)
            page.route("http**", lambda route: route.abort())
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)[:200]))
            page.on(
                "console",
                lambda c: (
                    errors.append(c.text[:180]) if c.type == "error" and "WebGL" not in c.text else None
                ),
            )
            page.goto(sample.resolve().as_uri(), wait_until="load")
            record = json.loads(report.read_bytes())
            if charts:
                worksheet(page, record)
            else:
                inspect(page, record, cradle)
            assert not errors, errors
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--cradle", action="store_true")
    parser.add_argument("--worksheet", action="store_true")
    parser.add_argument("--channel", default="chrome")
    args = parser.parse_args()
    run(args.html, args.report, args.cradle, args.channel, args.worksheet)
