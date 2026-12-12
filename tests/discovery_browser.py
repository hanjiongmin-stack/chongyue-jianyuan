"""Run against a local server with Playwright and Chrome."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

base, target = sys.argv[1:3]
folder = Path(target)
folder.mkdir(exist_ok=True, parents=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1400, "height": 975}, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda error: errors.append(error.stack))
    page.route("https://fonts.**/*", lambda route: route.abort())
    page.goto(base + "/discover", wait_until="domcontentloaded", timeout=90000)
    expect(page.locator(".ds-card").first).to_be_visible(timeout=20000)
    assert page.locator("#megaWrap a[href='/discover']").count() == 1
    page.screenshot(path=folder / "desktop.png")
    page.locator("#ds-query").fill("colab")
    expect(page.locator(".ds-card")).to_have_count(1)
    page.locator(".ds-save").click()
    page.locator("a[href='#saved']").click()
    page.reload(wait_until="domcontentloaded")
    expect(page.locator(".ds-card h2")).to_have_text("Google Colab", timeout=12000)
    page.locator(".ds-save").click()
    expect(page.locator(".ds-card")).to_have_count(0)
    page.locator("a[href='#ai']").click()
    page.locator("#ds-tags").get_by_text("工作流", exact=True).click()
    expect(page.locator(".ds-card").first).to_contain_text("工作流")
    page.locator("#ds-query").fill("no_such_term_87654321")
    page.locator("#ds-reset").click()
    page.locator("#themeToggle").click()
    page.locator("a[href='#oss']").click()
    expect(page.locator(".ds-card").first).to_contain_text("★")
    page.wait_for_timeout(550)
    page.screenshot(path=folder / "light.png")
    for width in (320,390,768,1024):
        page.set_viewport_size({"width":width,"height":850})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        for tab in ("oss","ai","free"):
            page.locator(f"a[href='#{tab}']").click()
            expect(page.locator(f".ds-card[data-type={tab}]").first).to_be_visible()
            if width == 390 and tab == "free":
                page.wait_for_timeout(1800)
                page.screenshot(path=folder / "mobile.png")
    page.set_viewport_size({"width":390,"height":850})
    page.locator("#menuBtn").click()
    expect(page.locator("#mobileMenu a[href='/discover']")).to_be_visible()
    page.goto(base + "/",wait_until="domcontentloaded")
    expect(page.locator("a.bc[href='/discover']")).to_be_attached()
    page.locator("a.bc[href='/discover']").screenshot(path=folder / "home.png")
    assert not errors, errors
    print("PASS navigation, filters, saved items, reload, themes and four responsive sizes")
    browser.close()
