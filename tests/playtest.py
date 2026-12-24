"""Plays Family Beach Day in a real browser and fails if the game is broken.

Set CHROME to use a specific browser; otherwise Playwright's Chromium is used.
"""
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
URL = (HERE.parent / "site" / "index.html").as_uri()
BOT = (HERE / "bot.js").read_text()
OUT = HERE / "output"
ROUNDS = 10

# The game draws its luck from Math.random, so seed it to make each run repeatable.
SEED = """seed => { let a = seed + 1; Math.random = () => {
  a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296 } }"""

failures = []


def check(name, ok, detail=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name} {detail}".rstrip())
    if not ok:
        failures.append(name)


def open_page(browser, errors, **options):
    page = browser.new_context(**options).new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    # Web fonts are cosmetic; do not let the network decide a test.
    page.route("https://**", lambda route: route.abort())
    return page


def test_coop_keyboard(browser, errors):
    page = open_page(browser, errors, viewport={"width": 1000, "height": 900})
    page.goto(URL)
    page.click("#coop")
    before = page.evaluate("FBD.S.par.map(p => p.x)")
    page.keyboard.down("KeyD")
    page.keyboard.down("ArrowLeft")
    page.wait_for_timeout(700)
    after = page.evaluate("FBD.S.par.map(p => p.x)")
    page.screenshot(path=OUT / "desktop-coop.png")
    check("co-op: both parents move", after[0] > before[0] and after[1] < before[1])


def test_solo_rounds(browser, errors):
    page = open_page(browser, errors)
    # Freeze the draw loop; the bot steps the game itself.
    page.add_init_script("window.requestAnimationFrame = () => 0")
    page.goto(URL)
    for i in range(ROUNDS):
        page.evaluate(SEED, i)
        r = page.evaluate(BOT, i)
        check(f"solo round {i}: reaches the beach and finishes",
              r["mode"] == "beach" and r["end"] == "end" and r["joy"] > 0, json.dumps(r))


def test_phone(browser, errors):
    page = open_page(browser, errors, viewport={"width": 390, "height": 700},
                     has_touch=True, is_mobile=True, device_scale_factor=2)
    page.goto(URL)
    page.screenshot(path=OUT / "phone-menu.png")
    page.tap("#solo")
    page.wait_for_timeout(500)
    page.screenshot(path=OUT / "phone-solo.png")
    check("phone: game starts", page.evaluate("FBD.S.mode") == "prep")
    check("phone: touch controls show", page.is_visible("#touch"))
    width = page.evaluate("document.documentElement.scrollWidth")
    check("phone: no sideways scroll", width <= 390, f"width={width}")


def main():
    OUT.mkdir(exist_ok=True)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROME"))
        for test in (test_coop_keyboard, test_solo_rounds, test_phone):
            test(browser, errors)
        browser.close()
    check("no JavaScript errors", not errors, "; ".join(errors))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
