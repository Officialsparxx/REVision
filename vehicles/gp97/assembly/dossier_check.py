"""Verify a lightweight evidence page, section destinations and component search offline."""

import argparse
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from playwright.sync_api import expect

from .controls import offline
from .dossier import MANIFEST, SECTION_PAGE, VIEWER, read_inspector, review_files


def links(page, root, kit, index):
    parts = {part["key"] for part in index["parts"]}
    visited = set()
    examples = set()
    allowed = set(review_files()) | {MANIFEST}
    ids = page.locator("[id]").evaluate_all("els=>els.map(el=>el.id)")
    assert len(ids) == len(set(ids))
    hrefs = page.locator("a").evaluate_all("els=>els.map(el=>el.getAttribute('href'))")
    for link in hrefs:
        target = urlsplit(link)
        if target.scheme:
            assert target.scheme in {"http", "https"} and target.netloc, link
            continue
        path = target.path
        assert not target.netloc and not target.query
        if not path:
            assert target.fragment in ids, link
            continue
        assert path in allowed, link
        if path != MANIFEST or kit == root:
            assert (kit / path).is_file() or (root / path).is_file(), link
        if not target.fragment:
            continue
        if path == VIEWER:
            assert target.fragment == "grand-prix"
            continue
        assert path == SECTION_PAGE
        [(param, value)] = parse_qsl(target.fragment, strict_parsing=True)
        if param == "section":
            assert 1 <= int(value) <= len(index["cuts"]), link
        elif param == "reading":
            examples.add(int(value))
        else:
            assert param == "part" and value in parts, link
            visited.add(value)
    assert visited == parts
    assert examples == set(range(1, 1 + len(index["examples"])))
    print(
        len(hrefs), "links inspected,", len(parts), "component and", len(examples), "measurement destinations"
    )


def screen(page):
    field = page.get_by_role("searchbox", name="Search the parts index")
    field.fill("hub.flange.L")
    expect(page.locator("#count")).to_have_text("1 part")
    expect(page.locator("#catalog li:visible a")).to_have_attribute(
        "href", SECTION_PAGE + "#part=hub.flange.L"
    )
    field.fill("Front hub 513121")
    assert page.locator("#catalog li:visible").count() >= 2
    field.fill("")
    page.locator("#visibility").select_option("active")
    expect(page.locator("#count")).to_have_text("275 parts")
    page.locator("#visibility").select_option("optional")
    assert page.locator("#catalog li:visible em").count() == 36
    expect(page.locator("#count")).to_have_text("36 parts")
    field.fill("nonexistent part xyzxyz")
    assert page.locator("#none").is_visible()
    field.press("Escape")
    expect(page.locator("#count")).to_have_text("311 parts")
    assert page.locator("#catalog li:visible").count() == 0
    field.fill("hub")
    expect(page.locator("#anchors ~ .scroll .anchors tbody tr")).to_have_count(4)
    expect(page.locator("#anchors ~ .scroll .anchors tbody tr").first).to_contain_text("856.590")
    expect(page.locator("#anchors ~ .scroll .anchors tbody tr").last).to_contain_text("-848.589")
    expect(page.locator("#stud-seats tbody tr")).to_have_count(2)
    expect(page.locator("#stud-seats tbody a")).to_have_count(4)
    expect(page.locator("#stud-seats thead")).to_contain_text("Axial length")
    for value in ("27.00 mm", "22.40 mm"):
        expect(page.locator("#stud-seats tbody")).to_contain_text(value)
    for value in ("27.09 mm", "22.48 mm"):
        expect(page.locator("#stud-seats")).to_contain_text(value)
    expect(page.locator('a[href="Inspection.png"]')).to_have_count(2)
    expect(page.locator("#returns .profile")).to_have_count(2)
    expect(page.locator("#returns polyline")).to_have_count(8)
    expect(page.locator("#returns circle")).to_have_count(40)
    page.locator("#room summary").click()
    expect(page.locator("#room tbody tr")).to_have_count(5)
    expect(page.locator("#room tbody tr").nth(2)).to_contain_text("37.95 in")
    expect(page.locator("#room tbody tr").nth(2)).to_contain_text("37.89 in")
    page.locator("#donor summary").click()
    expect(page.locator("#donor a")).to_have_count(11)
    expect(page.locator("#donor a").last).to_be_visible()
    expect(page.locator("#donor a").last).to_have_attribute("href", SECTION_PAGE + "#reading=5")
    page.locator('a[href="#seams"]').click()
    expect(page.locator("#seams table")).to_be_visible()
    expect(page.locator("#seams tbody tr")).to_have_count(18)
    expect(page.locator("#seams tbody a")).to_have_count(36)
    for width in (320, 375, 560, 620, 650, 768, 900, 930, 1090, 1280, 1500):
        page.set_viewport_size({"width": width, "height": 830})
        assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth"), width
        clipped = page.evaluate("""() => [...document.querySelectorAll('nav,button,.read,.family li,.filelist a,.tour,.pair,.profile,table.plot,summary')].filter(
            e=>e.clientWidth && e.scrollWidth>e.clientWidth+2
        ).map(e=>[e.tagName,e.id,e.textContent.slice(0,35)])""")
        assert not clipped, (width, clipped[:3])
    page.locator("#clear").click()
    for target in ["measure", "parts", "glass", "wheels", "results", "files", "assembly", "exterior"]:
        page.locator('a[href="#' + target + '"]').first.click()
        expect(page.locator("#" + target)).to_be_in_viewport()
    print("Search, profiles, seams, navigation and eleven responsive layouts passed")


def run(root, kit, channel):
    index = read_inspector(root)
    file = kit / "Evidence.html"
    assert file.stat().st_size < 800000
    with offline(file, channel, "") as page:
        links(page, root, kit, index)
        screen(page)
        if root == kit:
            page.locator("#filter").fill("hub.flange.R")
            page.locator("#catalog li:visible a").click()
            page.locator("#message").wait_for(state="hidden")
            expect(page.locator("#part")).to_have_value("hub.flange.R")
            page.go_back()
            page.locator('#measure a.read[href$="#reading=8"]').click()
            expect(page.locator("#value")).to_have_text("11.00 mm")
            page.go_back()
            donor = page.locator("#donor")
            if not donor.evaluate("node => node.open"):
                donor.locator("summary").click()
            donor.locator('a[href$="#reading=8"]').click()
            expect(page.locator("#value")).to_have_text("11.00 mm")
            page.go_back()
            page.locator('#stud-seats a[href$="#reading=17"]').click()
            expect(page.locator("#station")).to_have_value("70")
            expect(page.locator("#value")).to_have_text("22.48 mm")
            print("Opened native right hub, left flange measurement and right tie-rod taper")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--channel", default="chrome")
    args = parser.parse_args()
    run(args.review, args.candidate or args.review, args.channel)
