"""Offline real browser: all five locale routes, keyboard and small screens."""
from pathlib import Path
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent
BASE = "https://ziontechgroup.com/zion-ai-finops/"
LANGS = {"en": "en", "pt": "pt-BR", "es": "es", "fr": "fr", "de": "de"}
def url(locale):
    return BASE + ("" if locale == "en" else locale + "/")

def model_url(locale):
    return "https://ziontechgroup.com/ai-model-cost-calculator/" + ("" if locale == "en" else "?lang=" + ("pt-br" if locale == "pt" else locale))

def check(browser, width):
    pages = {url(locale): (ROOT / ("index.html" if locale == "en" else f"{locale}/index.html")).read_text(encoding="utf-8") for locale in LANGS}
    page = browser.new_page(viewport={"width": width, "height": 800}, reduced_motion="reduce")
    fixtures = {model_url(locale): LANGS[locale] for locale in LANGS}
    external = []
    errors = []
    def route_handler(route):
        target = route.request.url
        if target in pages:
            route.fulfill(status=200, content_type="text/html; charset=utf-8", body=pages[target])
        elif target in fixtures:
            assert route.request.method == "GET" and route.request.post_data is None
            route.fulfill(status=200, content_type="text/html; charset=utf-8", body=f'<!doctype html><html lang="{fixtures[target]}"><h1>Model cost fixture</h1></html>')
        else:
            external.append(target)
            route.abort()
    page.route("**/*", route_handler)
    page.on("pageerror", lambda error: errors.append(str(error)))
    locales = list(LANGS)
    for i, locale in enumerate(locales):
        page.goto(url(locale))
        expect(page.locator("html")).to_have_attribute("lang", LANGS[locale])
        expect(page.locator(".languages a[aria-current='page']")).to_have_attribute("hreflang", LANGS[locale])
        page.keyboard.press("Tab")
        expect(page.locator(".skip")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator("#main")).to_be_focused()
        page.keyboard.press("Tab")
        cta = page.locator("a.button").first
        expect(cta).to_be_focused()
        expect(cta).to_have_attribute("href", f"/{locale}/discovery/#dq")
        for code, language in LANGS.items():
            link = page.locator(f".languages a[hreflang='{language}']")
            expect(link).to_be_visible()
            assert urljoin(url(locale), link.get_attribute("href")) == url(code)
        expect(page.locator("#cost-per-accepted")).to_contain_text("50 ÷ 90")
        expect(page.locator("#cost-per-accepted")).to_contain_text("40 ÷ 72")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), f"horizontal overflow {locale} {width}px"
        next_locale = locales[(i+1) % len(locales)]
        next_link = page.locator(f".languages a[hreflang='{LANGS[next_locale]}']")
        next_link.focus()
        expect(next_link).to_be_focused()
        page.keyboard.press("Enter")
        expect(page).to_have_url(url(next_locale))
        expect(page.locator("html")).to_have_attribute("lang", LANGS[next_locale])
        print(f"Chromium {locale} {width}px: skip, CTA, links, math, layout, keyboard locale switch OK")
        # Fresh entry for the new handoff; keep original navigation above intact.
        page.goto("about:blank")
        page.goto(url(locale))
        original = page.locator("#cost-per-accepted").inner_text()
        page.keyboard.press("Tab")
        expect(page.locator(".skip")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator("#main")).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.locator("a.button").first).to_be_focused()
        page.keyboard.press("Tab")
        expect(page.locator("a.button.alt").first).to_be_focused()
        page.keyboard.press("Tab")
        link = page.locator("#model-cost-link")
        expect(link).to_be_focused()
        target = model_url(locale)
        expect(link).to_have_attribute("href", target)
        expect(link).to_have_attribute("lang", LANGS[locale])
        expect(link).to_have_attribute("hreflang", LANGS[locale])
        page.keyboard.press("Enter")
        expect(page).to_have_url(target)
        expect(page.locator("html")).to_have_attribute("lang", LANGS[locale])
        expect(page.locator("h1")).to_have_text("Model cost fixture")
        page.go_back()
        expect(page).to_have_url(url(locale) + "#main")
        expect(page.locator("#cost-per-accepted")).to_have_text(original, use_inner_text=True)
        assert page.locator("script,iframe,form,input,button,select,textarea").count() == 0
        print(f"Chromium {locale} {width}px: native model cost GET-only keyboard roundtrip and fictional example unchanged")
    assert not external, external
    assert not errors, errors
    page.close()

with sync_playwright() as p:
    browser = p.chromium.launch()
    for width in (200, 390, 1366):
        check(browser, width)
    browser.close()
