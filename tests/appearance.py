"""Optional offline UI check for a freshly built Core app.

python -m pip install playwright
python -m playwright install chromium
python tests/appearance.py build/REVision-Core.html
"""

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def choose_theme(page, name):
    page.locator("#theme").click()
    page.locator(f'[data-choice="{name}"]').click()
    expect(page.locator("#themeMenu")).to_be_hidden()
    expect(page.locator("html")).to_have_attribute("data-theme", name)


def check_support(page, container):
    options = page.locator("#content").evaluate("el => JSON.parse(el.textContent).support")
    menu = page.locator(f"{container} .support")
    if not options:
        expect(menu).to_have_count(0)
        return
    toggle = menu.locator("summary")
    expect(toggle).to_have_text("Support REVision")
    toggle.press("Enter")
    links = menu.get_by_role("link")
    expect(links).to_have_count(len(options))
    for i, option in enumerate(options):
        link = links.nth(i)
        expect(link).to_contain_text(option["account"])
        expect(link).to_have_attribute("href", option["url"])
        expect(link).to_have_attribute("target", "_blank")
        expect(link).to_have_attribute("rel", "noopener noreferrer")
    toggle.press("Space")
    expect(menu.locator("a").first).to_be_hidden()


def check_community(page):
    group = page.get_by_role("dialog").get_by_role("link", name="REVision and WRAITH Facebook group")
    expect(group).to_be_visible()
    expect(group).to_have_attribute("href", "https://www.facebook.com/groups/1829332021622691")
    expect(group).to_have_attribute("target", "_blank")
    expect(group).to_have_attribute("rel", "noopener noreferrer")


def check_downloads(page):
    page.locator("#about").click()
    check_community(page)
    check_support(page, "#dialog")
    with page.expect_download() as result:
        page.get_by_role("button", name="Save logo as SVG").click()
    logo = result.value.path().read_text(encoding="utf-8")
    assert ET.fromstring(logo).find(".//*[@id='revDial']") is not None
    assert "var(" not in logo
    assert (
        page.locator("html").evaluate("e => getComputedStyle(e).getPropertyValue('--accent').trim()") in logo
    )
    page.keyboard.press("Escape")
    with page.expect_download() as result:
        page.locator("#saveView").click()
    assert result.value.suggested_filename.endswith("-placeholder.png")
    with result.value.path().open("rb") as image:
        assert image.read(8) == b"\x89PNG\r\n\x1a\n"


def check_workspace(page, width, height):
    page.set_viewport_size({"width": width, "height": height})
    for name, panel in (
        ("hardware", "#viewer"),
        ("references", "#references"),
        ("contribute", "#community"),
        ("garage", "#viewer"),
    ):
        tab = page.locator(f'#nav button[data-page="{name}"]')
        expect(tab).to_be_in_viewport(ratio=0.99)
        tab.click()
        expect(tab).to_have_attribute("aria-pressed", "true")
        expect(page.locator(panel)).to_be_visible()
        if name == "contribute":
            check_support(page, panel)
        if panel == "#viewer":
            expect(page.locator("#saveView")).to_be_enabled(timeout=15000)
            expect(page.locator("#accuracy")).to_be_in_viewport(ratio=0.99)
            if name == "hardware":
                expect(page.locator("#accuracy")).to_contain_text("CAD envelope")
        # Pages may scroll inside the app, but the shell must fit the screen.
        overflow = page.evaluate(
            """() => [document.documentElement, document.body].some(
                el => el.scrollWidth > innerWidth || el.scrollHeight > innerHeight)"""
        )
        if overflow:
            raise AssertionError(f"{name} overflows at {width} × {height}")


def check_appearance(path):
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(offline=True, viewport={"width": 1440, "height": 900})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(path.resolve(strict=True).as_uri())
        root = page.locator("html")
        expect(root).to_have_attribute("data-theme", "ignition")
        page.locator("#theme").click()
        expect(page.locator("#themeMenu")).to_be_visible()
        page.keyboard.press("Escape")
        expect(page.locator("#themeMenu")).to_be_hidden()

        # Core starts with a dimension diagram. Ruler and exploded-view checks need a 3D model.
        rating = page.locator("#accuracy")
        expect(rating).to_contain_text("Diagram", timeout=15000)
        page.get_by_role("button", name="Show emergency placeholder").click()
        expect(rating).to_contain_text("Rough", timeout=15000)
        expect(rating).to_contain_text("Low")
        rating.press("Enter")
        expect(page.locator("#dialogContent")).to_contain_text("Emergency placeholder")
        expect(page.locator("#dialogContent")).not_to_contain_text("null")
        page.keyboard.press("Escape")
        expect(rating).to_be_focused()
        canvas = page.locator("#surface canvas")
        expect(canvas).to_be_visible(timeout=15000)
        original = canvas.element_handle()
        page.locator("#view").select_option("side")
        page.locator("#ruler").click()
        choose_theme(page, "midnight")
        if not canvas.evaluate("(node, previous) => node === previous", original):
            raise AssertionError("Changing the theme replaced the 3D canvas")
        expect(page.locator("#view")).to_have_value("side")
        expect(page.locator("#ruler")).to_have_attribute("aria-pressed", "true")

        page.reload()
        expect(root).to_have_attribute("data-theme", "midnight")
        page.get_by_role("button", name="Show emergency placeholder").click()
        expect(page.locator("#saveView")).to_be_enabled(timeout=15000)
        check_downloads(page)
        page.locator("#expand").click()
        expect(page.locator("#inspector")).to_be_hidden()
        page.keyboard.press("Escape")
        expect(page.locator("#inspector")).to_be_visible()
        page.locator('button[data-unit="in"]').click()
        expect(page.locator("#scale")).to_contain_text(" in")
        page.locator('.separation input[type="range"]').press("ArrowRight")
        expect(page.locator("#dock [aria-pressed=true]").first).to_have_text("Exploded")
        expect(page.locator("#ruler")).to_be_disabled()
        page.locator(".separation button").click()
        expect(page.locator("#ruler")).to_be_enabled()
        choose_theme(page, "studio")
        check_workspace(page, 1440, 900)
        choose_theme(page, "heritage")
        check_workspace(page, 390, 844)

        # Simulate a browser that denies storage access on local documents.
        page.add_init_script(
            """Object.defineProperty(window, 'localStorage', {
                get() { throw new DOMException('Storage denied', 'SecurityError') }
            })"""
        )
        page.reload()
        expect(root).to_have_attribute("data-theme", "ignition")
        choose_theme(page, "midnight")
        browser.close()
    if errors:
        raise AssertionError("\n".join(errors))
    print("Offline themes, viewer state and responsive workspace checks passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    check_appearance(parser.parse_args().html)
