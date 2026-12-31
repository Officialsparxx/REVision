"""Standalone model, section and download checks. No renderer or GPU."""

import argparse
import csv
import gzip
import json
import math
import re
from base64 import b64decode
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from playwright.sync_api import expect, sync_playwright


def visit(page, selector):
    target = page.locator(selector)
    target.click()
    return target


def no_overflow(page):
    sizes = page.evaluate("""() => [document.documentElement.scrollWidth,innerWidth]""")
    assert sizes[0] <= sizes[1], sizes


def readable_buttons(page):
    errors = page.evaluate("""() => [...document.querySelectorAll('button')].filter(b=>b.offsetWidth&&
      (b.scrollWidth>b.clientWidth+1||b.scrollHeight>b.clientHeight+1)).map(b=>b.textContent)""")
    assert not errors, errors


def check_meter(page, source, desktop):
    visit(page, "#measure")
    no_overflow(page)
    readable_buttons(page)
    points = {p["id"]: p for p in source["points"]}
    assert len(points) == 68
    for name in ("from", "to"):
        expect(page.locator("#" + name + " option")).to_have_count(len(points))
    expect(page.locator("#pointPicker")).to_be_hidden()
    expect(page.locator("#pointTargets")).to_be_hidden()
    expect(page.locator("#distance")).to_have_text("111.76 mm")
    expect(page.locator("#preset option")).to_have_count(17)
    for i in range(16):
        page.locator("#preset").select_option(str(i))
        a, b = [points[page.locator("#" + k).input_value()] for k in ("from", "to")]
        shown = float(page.locator("#distance").inner_text().split()[0])
        assert abs(shown - math.dist(a["positionMM"], b["positionMM"])) <= 0.05001
    page.locator("#from").select_option("dowel1")
    page.locator("#to").select_option("dowel2")
    expect(page.locator("#distance")).to_have_text("390.7 mm")
    expect(page.locator("#toStatus")).to_have_text("estimated")
    expect(page.locator("#preset")).to_have_value("")
    if desktop:
        # Exercise the real target events while graphics remain disabled.
        # The camera test independently checks the GLB projections.
        page.locator("#pointGroup").evaluate(
            """s => { s.value='Sump'; s.dispatchEvent(new Event('change')); }"""
        )
        expect(page.locator("#pointTargets button")).to_have_count(17)
        for end, key in [("A", "transfer1"), ("B", "transfer2")]:
            expect(page.locator("#pointTargets")).to_have_attribute("data-end", end)
            page.locator(f'[data-datum="{key}"]').dispatch_event("click")
        expect(page.locator("#from")).to_have_value("transfer1")
        expect(page.locator("#to")).to_have_value("transfer2")
        expect(page.locator("#distance")).to_have_text("32.0 mm")
        page.locator("#pickB").dispatch_event("click")
        page.locator('[data-datum="rail1"]').dispatch_event("click")
        expect(page.locator("#from")).to_have_value("transfer1")
        expect(page.locator("#to")).to_have_value("rail1")
        visit(page, "#reset")
        expect(page.locator("#pointTargets button")).to_have_count(0)
        expect(page.locator("#pointGroup")).to_have_value("")
        expect(page.locator("#pickA")).to_have_attribute("aria-pressed", "true")
        with page.expect_download() as dl:
            visit(page, "#coordinates")
        check_static_export(source, dl.value)
        with dl.value.path().open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream))
        assert len(rows) == len(points) + 1
        for row, p in zip(rows[1:], points.values(), strict=True):
            assert row[:4] == [p["id"], p["group"], p["title"], p["status"]]
            assert math.dist([float(v) for v in row[4:7]], p["positionMM"]) < 1e-6
            assert math.dist([float(v) for v in row[7:10]], p["axis"]) < 1e-6
            assert "unverified" in row[-1]
    visit(page, "#reset")
    visit(page, "#studio")
    expect(page.locator("#spread")).to_have_value("80")


def check_sheet(svg, cut):
    out = svg.evaluate("""(s) => {
      const {x,y,width:w,height:h}=s.viewBox.baseVal;
      const paths=s.querySelector('g[fill-rule]').getBBox();
      const errors=[];
      if(paths.x<x||paths.y<y+21||paths.x+paths.width>x+w||paths.y+paths.height>y+h-43)
        errors.push(['edges',paths.x,paths.y,paths.width,paths.height]);
      for(const node of s.querySelectorAll('text')){
        const box=node.getBBox(),m=s.getScreenCTM().inverse().multiply(node.getScreenCTM());
        for(const u of [box.x,box.x+box.width]){
          for(const v of [box.y,box.y+box.height]){
            const q=new DOMPoint(u,v).matrixTransform(m);
            if(q.x<x-.1||q.y<y-.1||q.x>x+w+.1||q.y>y+h+.1)errors.push([node.textContent,q.x,q.y]);
          }
        }
      }
      return errors;
    }""")
    assert not out, (cut["id"], out)


def check_bytes(path):
    raw = path.read_text(encoding="utf-8")
    data = json.loads(re.search(r'id="data">(.*?)</script>', raw, re.S).group(1))
    assert len(data["geometry"]) == 26
    for item in data["resources"]:
        assert gzip.decompress(b64decode(item["encoded"])) == (path.parent / item["file"]).read_bytes()
    return data


def check_static_export(source, download):
    sheets = source["sheets"]
    if sheets.exists():
        file = sheets / download.suggested_filename
        assert file.read_bytes() == download.path().read_bytes(), file


def test_ui(path, source, pw):
    source["sheets"] = path.parent / "sheets"
    browser = pw.chromium.launch(
        headless=True,
        args=[
            "--disable-gpu",
            "--disable-gpu-compositing",
            "--disable-webgl",
            "--disable-3d-apis",
            "--disable-background-networking",
            "--disable-extensions",
            "--renderer-process-limit=1",
        ],
    )
    context = browser.new_context(
        viewport={"width": 1360, "height": 880}, accept_downloads=True, offline=True
    )
    page = context.new_page()
    page.set_default_timeout(12000)
    faults = []
    page.on("pageerror", lambda error: faults.append(str(error)))
    page.on(
        "request",
        lambda request: (
            faults.append(request.url[:80]) if request.url.startswith(("http:", "https:")) else None
        ),
    )
    with TemporaryDirectory() as tmp:
        test = Path(tmp) / "LS1.html"
        test.write_bytes(path.read_bytes())
        page.goto(test.as_uri())
        expect(page.locator("#surface")).to_have_attribute("data-parts", "26", timeout=30000)
        expect(page.locator("#noticeTitle")).to_have_text("3D view unavailable")
        expect(page.locator("#rating")).to_have_text("Estimated · Low confidence")
        assert source["summary"]["assessment"]["confidence"] == "Low"

        for w, h in [(1360, 880), (1024, 768), (812, 660), (800, 900), (390, 844), (320, 690)]:
            page.set_viewport_size({"width": w, "height": h})
            visit(page, "#studio")
            no_overflow(page)
            readable_buttons(page)
            page.locator("#tree button").nth(1).click()
            expect(page.locator("#selected")).to_have_text("Block & liners")
            visit(page, "#alone")
            expect(page.locator("#tree button").first).to_contain_text("9 / 26")
            visit(page, "#showAll")
            page.locator("#part").select_option("block")
            expect(page.locator("#selected")).to_have_text(source["geometry"]["block"]["name"])
            visit(page, "#alone")
            expect(page.locator("#tree button").first).to_contain_text("1 / 26")
            visit(page, "#showAll")
            page.locator("#part").select_option("rh-sleeve")
            expect(page.locator("#selected")).to_contain_text("RH mount")
            before = page.locator("#dims").inner_text()
            page.locator("#spread").fill("80")
            assert page.locator("#dims").inner_text() == before
            visit(page, "#hide")
            expect(page.locator("#tree button").first).to_contain_text("25 / 26")
            check_meter(page, source, w == 1360)
            expect(page.locator("#tree button").first).to_contain_text("25 / 26")
            visit(page, "#reset")
            expect(page.locator("#spread")).to_have_value("0")
            if source.get("inspection"):
                visit(page, "#showImage")
                img = page.locator("#inspection")
                expect(img).to_be_visible()
                img.evaluate("image => image.decode()")
                assert img.evaluate("image => image.naturalWidth") == source["inspection"]["width"]
                assert img.evaluate("image => image.naturalHeight") == source["inspection"]["height"]
                assert img.evaluate("image=>image.getBoundingClientRect().right<=innerWidth")
                if w == 1360:
                    with page.expect_download() as dl:
                        visit(page, "#imageFile")
                    assert dl.value.path().read_bytes() == (path.parent / "LS1-inspection.png").read_bytes()
                visit(page, "#print .close")
            else:
                expect(page.locator("#showImage")).to_be_hidden()
            visit(page, "#showPaper")
            no_overflow(page)
            readable_buttons(page)
            sections = source["sections"]
            for i, cut in enumerate(sections):
                page.locator("#tree button").nth(i).click()
                expect(page.locator("#selected")).to_have_text(cut["title"])
                svg = page.locator("#paper svg")
                expect(svg.locator("g[fill-rule] path")).to_have_count(len(cut["pieces"]))
                bounds = svg.get_attribute("viewBox")
                check_sheet(svg, cut)
                visit(page, "#plus")
                assert svg.get_attribute("viewBox") != bounds
                visit(page, "#reset")
                assert svg.get_attribute("viewBox") == bounds
                if w == 1360:
                    with page.expect_download() as dl:
                        visit(page, "#tracing")
                    check_static_export(source, dl.value)
                    s = ElementTree.fromstring(dl.value.path().read_bytes())
                    assert s.tag.endswith("}svg") and s.attrib["viewBox"] == bounds

            visit(page, "#refs")
            for i, key in enumerate(("core", "block", "housing", "mount", "sump")):
                page.locator("#tree button").nth(i).click()
                rec = source["refs"][key]
                expect(page.locator("#recordName")).to_have_text(rec["part"]["name"])
                expect(page.locator(".reading")).to_have_count(len(rec["dimensions"]))
                expect(page.locator("#links li")).to_have_count(len(rec["evidence"]))
                no_overflow(page)
                readable_buttons(page)
            print("Checked controls at", w, h, flush=True)
        visit(page, "#about")
        expect(page.locator("#results")).to_contain_text(f"{source['summary']['joints']} joint")
        expect(page.locator("#results")).to_contain_text(source["summary"]["assessment"]["limits"])
        visit(page, "#information .close")
        visit(page, "#save")
        if source.get("inspection"):
            visit(page, "#viewPrint")
            expect(page.locator("#print")).to_be_visible()
            visit(page, "#print .close")
        for payload in source["resources"]:
            with page.expect_download(timeout=30000) as dl:
                visit(page, '[data-export="' + payload["type"] + '"]')
            file = dl.value
            assert file.suggested_filename == payload["file"]
            assert file.path().read_bytes() == (path.parent / payload["file"]).read_bytes()
        visit(page, "#exports .close")
        assert not faults, faults
    browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    path = parser.parse_args().file.resolve()
    data = check_bytes(path)
    with sync_playwright() as pw:
        test_ui(path, data, pw)
    print(
        "Verified standalone GLB, STEP,",
        len(data["sections"]),
        "sections and offline controls. WebGL disabled.",
    )
