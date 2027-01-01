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
    page.add_init_script("""new MutationObserver(()=>{
        const seal=document.querySelector('#bootScreen svg.seal')
        if(seal && seal.getBoundingClientRect().height>100 && seal.querySelectorAll('circle').length>50)
            window.sawBootSeal=true
    }).observe(document,{childList:true,subtree:true})""")
    page.goto(path.resolve().as_uri())
    expect(page.locator("#facts h1")).to_have_text("Sol (Sun)", timeout=60000)
    if os.getenv("RELEASE") not in {"v1.0.0","v1.0.1","v1.0.2","v1.1.0","v1.2.0"}:
        assert page.evaluate("!!window.sawBootSeal"), "Federation emblem missing"
        expect(page.locator("#bootScreen")).to_have_count(0)
        print("Federation loading screen OK")
    counts = COUNTS.copy()
    if os.getenv("RELEASE") not in {"v1.0.0","v1.0.1","v1.0.2","v1.1.0","v1.2.0","v1.3.0"}:
        counts.update(All=117292, Stars=4896)
        page.locator("#q").fill("eps Eri")
        expect(page.locator("#facts h1")).to_have_text("Epsilon Eridani")
        expect(page.locator("#system button")).to_have_count(2)
    for label, count in counts.items():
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
    if page.locator("#playAudio").count():
        expect(page.locator("#playAudio")).to_be_visible()
        page.locator("#facts summary").click()
        expect(page.get_by_label("Reading pace")).to_have_value("0.94")
        expect(page.get_by_label("Readout voice").locator("option[value=piper]")).to_have_count(0)
        expect(page.get_by_role("button",name="Preview voice")).to_be_visible()
        page.locator("#facts summary").click()
        print("Readout controls and portable voice settings OK")
    page.screenshot(path=OUT/"catalog.png")
    if os.getenv("RELEASE") not in {"v1.0.0","v1.0.1","v1.0.2"}:
        page.locator("#mapToggle").click()
        canvas = page.locator("#view")
        box = canvas.bounding_box()
        # TRAPPIST-1's direction in the reference table, on the full-sky grid.
        w,h = box["width"],box["height"]
        canvas.click(position={"x":w/2-69.71*(w-24)/360,"y":h/2+56.63*(h-104)/180})
        expect(page.locator("#facts h1")).to_have_text("TRAPPIST-1")
        expect(page.locator("#scale")).to_contain_text("3×")
        page.locator("#closer").click()
        expect(page.locator("#scale")).to_contain_text("6×")
        page.locator("#system button").last.click()
        expect(page.locator("#facts h1")).to_have_text("TRAPPIST-1 h")
        expect(page.locator("#scale")).to_contain_text("Host direction")
        page.screenshot(path=OUT/"focus.png")
        page.locator("#overview").click()
        expect(page.locator("#scale")).to_contain_text("1×")
        page.locator("#mapToggle").click()
        expect(page.locator("#scale")).to_contain_text("Schematic")
        print("Click focus, zoom, host, overview and object scan OK")
    expect(page.locator("#tools")).to_have_attribute("href","https://github.com/Voidveil/AstrometricsLab")
    expect(page.locator("footer a[href*=releases]")).to_have_count(1)
    expect(page.locator("footer a.creator")).to_have_attribute("href", KOFI)
    page.set_viewport_size({"width":390,"height":844})
    page.locator("footer button").click()
    expect(page.locator("dialog")).to_contain_text("Keegan Budavari" if page.locator("#playAudio").count() else "Keegan")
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
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        print(version or "local", digest)
        if os.getenv("GITHUB_EVENT_NAME")=="release":
            assert path.read_bytes()==(ROOT/"AstrometricsLab.html").read_bytes(), "Release differs from the tagged HTML"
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
