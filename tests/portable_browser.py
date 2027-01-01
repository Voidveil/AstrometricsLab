"""Exercise the actual downloadable HTML, independent of the Streamlit server."""
import hashlib
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "browser-output"
KOFI = "https://ko-fi.com/keegan666"
COUNTS = {"All":117293, "Stars":4897, "Planets":6498, "Objects":74174,
          "Detections":17747, "Deep sky":13970, "Compact":7}


def check_link(page, link):
    expect(link).to_have_attribute("href", KOFI)
    with page.expect_popup() as event:
        link.click()
    profile = event.value
    try:
        profile.wait_for_url(KOFI + "*", wait_until="commit")
        address = urlsplit(profile.url)
        assert address.hostname == "ko-fi.com" and address.path.rstrip("/") == "/keegan666"
        profile.wait_for_timeout(4000)
        title = profile.title()
        print("Ko-fi destination", address.path, ascii(title))
        if "keegan" not in title.lower():
            print("::warning::Ko-fi link opened. Profile content could not be confirmed.")
    finally:
        profile.close()


def check(page, path):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.context.set_offline(True)
    page.goto(path.resolve().as_uri())
    expect(page.locator("#facts h1")).to_have_text("Sol (Sun)", timeout=60000)
    for label, count in COUNTS.items():
        page.locator("#q").fill("Trappist 1-B")
        page.locator("nav button", has_text=label).click()
        expect(page.locator("#q")).to_have_value("")
        expect(page.locator("#count")).to_have_text(f"{count:,} records")
        results = page.locator("#list button")
        assert results.count() >= min(7, count)
        results.nth(2).click()
        expect(page.locator("#facts h1")).to_have_text(results.nth(2).locator("b").text_content())
        assert page.locator("#facts dd").count() > 0
        print(label, count, "records and detail panel OK")
    page.locator("#reset").click()
    page.locator("#q").fill("Trappist 1-B")
    expect(page.locator("#facts h1")).to_have_text("TRAPPIST-1 b")
    expect(page.locator("#system button")).to_have_count(8)
    page.locator("#system button").last.click()
    expect(page.locator("#facts h1")).to_have_text("TRAPPIST-1 h")
    page.locator("#reset").click()
    page.screenshot(path=OUT/"catalog.png")
    expect(page.locator("#tools")).to_have_attribute("href","https://github.com/Voidveil/AstrometricsLab")
    expect(page.locator("footer a[href*=releases]")).to_have_count(1)
    expect(page.locator("footer a.creator")).to_have_attribute("href", KOFI)
    page.set_viewport_size({"width":390,"height":844})
    page.locator("footer button").click()
    expect(page.locator("dialog")).to_contain_text("Keegan (Voidveil)")
    page.screenshot(path=OUT/"credits.png")
    assert not errors, errors
    page.context.set_offline(False)
    check_link(page, page.locator("dialog a[href*=ko-fi]"))


def main():
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
        version = os.environ.get("RELEASE")
        path = ROOT / "AstrometricsLab.html"
        if version:
            assert re.fullmatch(r"v\d+\.\d+\.\d+", version)
            url = f"https://github.com/Voidveil/AstrometricsLab/releases/download/{version}/{path.name}"
            path = Path(folder) / path.name
            with urlopen(url, timeout=90) as stream:
                path.write_bytes(stream.read())
        print(version or "local", hashlib.sha256(path.read_bytes()).hexdigest())
        engine = os.getenv("ENGINE","chromium")
        browser = getattr(pw,engine).launch(channel=os.getenv("BROWSER_CHANNEL"))
        page = browser.new_page(viewport={"width":1440,"height":900})
        try:
            check(page, path)
        except Exception:
            page.screenshot(path=OUT/"failure.png")
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    main()
