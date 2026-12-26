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

# Stand-in controllers: tests set buttons and axes on window.pads.
PADS = """window.pads = [];
navigator.getGamepads = () => window.pads;
window.plug = id => { const i = pads.length; pads.push({ id, index: i, connected: true, mapping: 'standard',
  axes: [0, 0, 0, 0], buttons: Array.from({ length: 17 }, () => ({ pressed: false })) }) };"""
XBOX = "Xbox Wireless Controller (STANDARD GAMEPAD Vendor: 045e Product: 0b13)"
SWITCH = "Pro Controller (STANDARD GAMEPAD Vendor: 057e Product: 2009)"

# Plays by doing only what the helper says, and pressing only what the prompt offers.
FOLLOW = """([maxSteps, practice]) => { const F = FBD, S = F.S; let cool = 0, stuck = 0, lx = 0, ly = 0, side = 1, detour = 0;
  const seen = [];
  for (let n = 0; n < maxSteps && S.mode !== 'end'; n++) {
    F.coach(); const tip = F.tips[S.act], p = S.par[S.act], a = F.prompt(S.act), st = F.stick[0];
    if (!tip) return { mode: S.mode, error: 'no advice', seen };
    if (seen[seen.length - 1] !== tip.t) seen.push(tip.t);
    st.x = st.y = 0; cool -= 1 / 30; let hold = false;
    const near = tip.at && Math.hypot(p.x - tip.at.x, p.y - tip.at.y) < 50;
    if (/swap/.test(tip.t)) { if (cool <= 0) { F.swap(); cool = .5 } }
    else if (/Freeze!/.test(tip.t)) F.freeze();
    else if (/^Hold|Hold Space/.test(tip.t) && a && a.hold) hold = true;
    else if (/Tap Space|tap Space/.test(tip.t) && (!tip.at || near) && a && a.tap) {
      if (cool <= 0) { F.act(0, false); F.act(0, true); F.act(0, false); cool = .25 } }
    if (tip.at && !hold) { const v = F.via(p, tip.at), dx = v.x - p.x, dy = v.y - p.y, l = Math.hypot(dx, dy) || 1;
      if (l > 6) { st.x = dx / l; st.y = dy / l }
      stuck = Math.hypot(p.x - lx, p.y - ly) < 1 && l > 20 ? stuck + 1 : Math.max(0, stuck - .3); lx = p.x; ly = p.y;
      // Blocked by furniture: walk sideways for a while, and try the other way round next time.
      if (stuck > 4) { stuck = 0; detour = 22; side = -side }
      if (detour-- > 0) [st.x, st.y] = [-st.y * side, st.x * side] }
    F.act(0, hold); F.step(1 / 30);
  }
  F.stick[0].x = F.stick[0].y = 0; F.act(0, false);
  return { mode: S.mode, left: S.left, joy: S.joy, tut: S.tut, packed: S.packed.length, built: S.built, rides: S.rides,
    prep: S.kids.map(k => [k.suit, k.cream, k.snack]), seen: practice ? seen : seen.slice(-4) } }"""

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
    page.evaluate("FBD.practice()")
    page.wait_for_timeout(300)
    page.screenshot(path=OUT / "phone-walkthrough.png")


def press(page, pad, button, ms=120):
    page.evaluate("([p, b]) => pads[p].buttons[b].pressed = true", [pad, button])
    page.wait_for_timeout(ms)
    page.evaluate("([p, b]) => pads[p].buttons[b].pressed = false", [pad, button])
    page.wait_for_timeout(80)


def test_controllers(browser, errors):
    page = open_page(browser, errors, viewport={"width": 1000, "height": 900})
    page.add_init_script(PADS)
    page.goto(URL)
    page.evaluate("id => plug(id)", XBOX)
    press(page, 0, 0)
    check("controller: joining press does not start a game", page.evaluate("FBD.S") is None)
    check("controller: menu names it", "Controller (Coral in co-op)" in page.inner_text("#box"))
    page.screenshot(path=OUT / "controller-menu.png")
    press(page, 0, 0)
    check("controller: A starts solo", page.evaluate("FBD.S && !FBD.S.coop && FBD.S.mode") == "prep")
    x = page.evaluate("FBD.S.par[0].x")
    page.evaluate("pads[0].axes[0] = 1")
    page.wait_for_timeout(400)
    page.evaluate("pads[0].axes[0] = .1")
    page.wait_for_timeout(80)
    x2 = page.evaluate("FBD.S.par[0].x")
    page.wait_for_timeout(200)
    check("controller: stick moves the parent", x2 > x + 20, f"{x:.0f} to {x2:.0f}")
    check("controller: small drift is ignored", page.evaluate("FBD.S.par[0].x") == x2)
    press(page, 0, 2)
    check("controller: X swaps parent", page.evaluate("FBD.S.act") == 1)
    press(page, 0, 3)
    check("controller: Y shouts Freeze!", page.evaluate("FBD.S.freeze") > 0)
    page.evaluate("""() => { const S = FBD.S, p = S.par[1]; const it = S.items[0];
        S.kids.forEach(k => { k.x = 60; k.y = 200 }); it.x = p.x; it.y = p.y }""")
    press(page, 0, 0)
    check("controller: A grabs", page.evaluate("FBD.S.par[1].hold?.item") is not None)
    press(page, 0, 9, 500)
    check("controller: Start pauses, and stays paused while held", page.is_visible("#go"))
    press(page, 0, 9)
    check("controller: Start resumes", not page.is_visible("#over"))
    page.evaluate("pads[0].connected = false")
    page.wait_for_timeout(150)
    check("controller: disconnecting pauses", page.is_visible("#go"))

    page = open_page(browser, errors, viewport={"width": 1000, "height": 900})
    page.add_init_script(PADS)
    page.goto(URL)
    page.evaluate("ids => ids.forEach(plug)", [SWITCH, XBOX])
    press(page, 0, 0)
    press(page, 1, 0)
    press(page, 0, 15)  # D-pad right: from Solo to Co-op
    press(page, 0, 1)  # A, on the right of a Switch controller
    check("two controllers: Switch A starts co-op", page.evaluate("FBD.S && FBD.S.coop") is True)
    before = page.evaluate("FBD.S.par.map(p => p.x)")
    page.evaluate("pads[0].axes[0] = 1; pads[1].axes[0] = -1")
    page.wait_for_timeout(500)
    after = page.evaluate("FBD.S.par.map(p => p.x)")
    check("two controllers: each moves their own parent", after[0] > before[0] and after[1] < before[1])
    names = page.evaluate("[FBD.btn('act', 0), FBD.btn('act', 1)]")
    check("two controllers: prompts use each one's button names", names == ["B", "A"], str(names))
    page.screenshot(path=OUT / "controller-coop.png")


# Drops someone on every spot in the house, even inside furniture, and sees whether they can walk to the doormat.
TRAPS = """r => { FBD.start(false); const F = FBD, mat = { x: 620, y: 645 }, stuck = [];
  for (let x = 6; x < 720; x += 6) for (let y = 6; y < 720; y += 6) {
    const o = { x, y, f: 1, step: 0 }; F.slide(o, r); let n = 0;
    while (n < 900 && Math.hypot(o.x - mat.x, o.y - mat.y) > 15) { F.walk(o, mat, 122, 1 / 30, r); n++ }
    if (n === 900) stuck.push([x, y, Math.round(o.x), Math.round(o.y)]) }
  return stuck }"""


def test_traps(browser, errors):
    page = open_page(browser, errors)
    page.add_init_script("window.requestAnimationFrame = () => 0")
    page.goto(URL)
    page.evaluate(SEED, 0)
    for who, r in (("kids", 13), ("parents", 17)):
        stuck = page.evaluate(TRAPS, r)
        check(f"traps: {who} can walk out of every spot in the house", not stuck, f"{len(stuck)} stuck {stuck[:8]}")


SHAKES = """() => { let shakes = 0; const S = FBD.S, all = [...S.kids, S.dog];
  const log = all.map(() => ({ f: [], x: [], y: [] })), last = all.map(() => ({}));
  for (let n = 0; n < 6000 && S.mode === 'prep'; n++) { const was = all.map(o => [o.x, o.y]); FBD.step(1 / 60);
    all.forEach((o, i) => { const now = { f: o.f, x: o.x - was[i][0], y: o.y - was[i][1] };
      for (const k of ['f', 'x', 'y']) { if (Math.abs(now[k]) < .2) continue; const s = Math.sign(now[k]), t = log[i][k];
        if (last[i][k] && last[i][k] !== s) { t.push(n); if (t.filter(m => m > n - 60).length >= 5) shakes++ }
        last[i][k] = s } }) }
  return shakes }"""


def test_shaking(browser, errors):
    page = open_page(browser, errors)
    page.add_init_script("window.requestAnimationFrame = () => 0")
    page.goto(URL)
    shakes = 0
    for i in range(20):
        page.evaluate(SEED, i)
        page.evaluate("FBD.start(false)")
        shakes += page.evaluate(SHAKES)
    check("shaking: nobody turns back and forth five times in a second", shakes == 0, f"{shakes} times")


def test_lost(browser, errors):
    page = open_page(browser, errors, viewport={"width": 1000, "height": 900})
    page.goto(URL)
    page.click("#solo")
    page.wait_for_timeout(300)
    page.evaluate("FBD.S.t = FBD.T.day - .1")
    page.locator("text=Beach day is toast").wait_for()
    page.keyboard.press("Space")
    check("lost: mashing act does not skip the screen", page.is_visible("text=Beach day is toast"))
    page.wait_for_timeout(1000)
    check("lost: the sad tune plays", page.evaluate("FBD.MU.sad && FBD.MU.n") > 2)
    page.screenshot(path=OUT / "lost.png")
    page.keyboard.press("Enter")
    check("lost: advancing goes to the main menu", page.is_visible("#solo") and page.evaluate("FBD.S") is None)
    check("lost: the happy tune is back", page.evaluate("FBD.MU.sad") is False)


def test_embedded(browser, errors):
    """Some viewers show the page in a sandboxed frame that forbids controllers and storage."""
    page = open_page(browser, errors, viewport={"width": 1000, "height": 900})
    game_html = (HERE.parent / "site" / "index.html").read_text()
    viewer = ("<iframe src='http://game.test/' sandbox='allow-scripts' allow=\"gamepad 'none'\" "
              "style='width:960px;height:860px;border:0'></iframe>")
    page.route("http://game.test/", lambda r: r.fulfill(content_type="text/html", body=game_html))
    page.route("http://viewer.test/", lambda r: r.fulfill(content_type="text/html", body=viewer))
    page.goto("http://viewer.test/")
    frame = page.frame_locator("iframe")
    frame.locator("#solo").wait_for()
    game = page.frame(url="http://game.test/")
    blocked = game.evaluate("() => { try { navigator.getGamepads(); return false } catch (e) { return e.name } }")
    check("embedded: the frame really forbids controllers", blocked == "SecurityError", str(blocked))
    check("embedded: menu says so", "not allowed in this viewer" in frame.locator("#box").inner_text())
    frame.locator("#solo").click()
    page.wait_for_timeout(500)
    check("embedded: the game still runs", game.evaluate("FBD.S.t") > 0.2)


def test_helper(browser, errors):
    page = open_page(browser, errors, viewport={"width": 1000, "height": 900})
    page.add_init_script("window.requestAnimationFrame = () => 0")
    page.goto(URL)
    for i in range(5):
        page.evaluate(SEED, i)
        page.evaluate("FBD.practice()")
        r = page.evaluate(FOLLOW, [9000, True])
        check(f"walkthrough {i}: can be finished by following it",
              r["mode"] == "end" and page.is_visible("text=beach ready"), json.dumps(r))
    same = page.evaluate("""() => { FBD.start(true); for (const k of FBD.S.kids) k.want = 'crackers';
        FBD.coach(); return FBD.tips[0].at === FBD.tips[1].at }""")
    check("helper: co-op parents are not sent to the same item", not same)
    for i in range(ROUNDS):
        page.evaluate(SEED, i)
        page.evaluate("FBD.start(false)")
        r = page.evaluate(FOLLOW, [16000, False])
        check(f"helper round {i}: its advice gets everyone to the beach",
              r["mode"] == "end" and r["left"] > 0, json.dumps(r))
        check(f"helper round {i}: its advice builds castles and rides waves", r["built"] > 1 and r["rides"] > 1,
              f"{r['built']} built, {r['rides']} ridden")


# Goes straight to the beach with every job done, and nothing left to go wrong.
AT_BEACH = """coop => { FBD.start(coop); const S = FBD.S; S.packed = [...S.list]; S.t = 60;
  for (const k of S.kids) Object.assign(k, { suit: true, cream: true, snack: true, mood: 60 });
  FBD.toBeach(); S.waveT = .5 }"""
# Holds act (or taps it, for a tap job) beside a spot until something is true, and returns the seconds it took.
DO = """([i, at, tap, until]) => { const F = FBD, S = F.S, p = S.par[i], ok = new Function('S', 'p', 'return ' + until);
  if (at) { p.x = at[0]; p.y = at[1] } let n = 0;
  for (; n < 900 && !ok(S, p); n++) { const a = F.prompt(i); if (tap ? a && a.tap === tap : n === 0) { F.act(S.coop ? i : 0, false); F.act(S.coop ? i : 0, true) }
    F.step(1 / 30) }
  F.act(S.coop ? i : 0, false); return n < 900 ? n / 30 : null }"""


def test_beach(browser, errors):
    page = open_page(browser, errors, viewport={"width": 1000, "height": 900})
    page.add_init_script("window.requestAnimationFrame = () => 0")
    page.goto(URL)
    page.evaluate(SEED, 0)

    def do(i, at, tap, until):
        return page.evaluate(DO, [i, at, tap, until])

    page.evaluate(AT_BEACH, False)
    for n in range(4):
        dug = do(0, [520, 305], None, "p.sand")
        built = do(0, [560, 490], None, f"S.loads === {n + 1}")
        check(f"castle: load {n + 1} is dug and built", dug is not None and built is not None, f"{dug}s, {built}s")
    check("castle: four loads finish it", page.evaluate("FBD.S.built") == 1)
    check("castle: it scores joy", page.evaluate("FBD.S.joy") >= 140)

    page.evaluate(AT_BEACH, False)
    check("board: can be picked up", do(0, [110, 318], "board", "p.board") is not None)
    page.evaluate("Object.assign(FBD.S.kids[0], { x: 150, y: 330, wait: 9 }); FBD.S.kids[1].x = 600")
    check("board: a kid hops on", do(0, None, "aboard", "S.kids[0].on === 0") is not None)
    page.evaluate("FBD.S.joy = 0; FBD.S.stars = []; FBD.S.kids[0].mood = 50")
    check("board: catches a wave", do(0, [200, 80], "ride", "p.ride") is not None)
    page.evaluate("for (let i = 0; i < 12; i++) FBD.step(1 / 30); FBD.draw()")
    page.screenshot(path=OUT / "boarding.png")
    check("board: rides it to the sand", do(0, None, None, "!p.ride && S.rides === 1") is not None)
    r = page.evaluate("({ joy: FBD.S.joy, kid: FBD.S.kids[0] })")
    check("board: scores joy, cheers the kid up and lets them off",
          r["joy"] > 0 and r["kid"]["mood"] > 60 and r["kid"]["on"] is None, json.dumps(r["joy"]))
    check("board: can be put down on the sand", do(0, [300, 420], "unboard", "!p.board") is not None)
    do(0, [300, 420], "board", "p.board")
    do(0, [520, 305], "unboard", "!p.board")
    check("board: one left at the wet sand can be picked up again",
          page.evaluate("""() => { const p = FBD.S.par[0], b = FBD.S.boards[0]; p.x = b.x; p.y = b.y; return FBD.prompt(0).tap }""") == "board")
    page.evaluate("Object.assign(FBD.S.par[0], { x: 300, y: 0 }); FBD.slide(FBD.S.par[0], 17)")
    check("board: nobody goes deep without one", page.evaluate("FBD.S.par[0].y") >= 170)

    page.evaluate(AT_BEACH, True)
    board = do(0, [110, 318], "board", "p.board")
    sand = do(1, [520, 305], None, "p.sand")
    check("beach co-op: one boards while the other digs", board is not None and sand is not None)
    page.evaluate("FBD.S.loads = 7; FBD.S.built = 1; Object.assign(FBD.S.par[0], { x: 260, y: 90 }); FBD.draw()")
    page.screenshot(path=OUT / "beach-coop.png")


def test_puddle(browser, errors):
    page = open_page(browser, errors, viewport={"width": 1000, "height": 900})
    page.add_init_script("window.requestAnimationFrame = () => 0")
    page.goto(URL)
    page.evaluate(SEED, 0)
    r = page.evaluate("""() => { const F = FBD, out = {}; F.start(false); const S = F.S, k = S.kids[0];
      S.kids[1].pottyAt = 0; k.x = 150; k.y = 400; k.pottyAt = 0; k.potty = .01; F.step(1 / 30);
      out.puddles = S.mess.length;
      const everyoneOnMat = () => { S.kids.forEach((k, i) => Object.assign(k, { x: 570 + i * 60, y: 650, wait: 9 }));
        Object.assign(S.par[0], { x: 620, y: 620 }) };
      for (let n = 0; n < 150; n++) { everyoneOnMat(); F.step(1 / 30) }
      out.blocked = S.mode; F.draw(); return out }""")
    page.screenshot(path=OUT / "puddle-blocks-door.png")
    check("puddle: an accident leaves one", r["puddles"] == 1)
    check("puddle: nobody can leave while it is there", r["blocked"] == "prep")
    r = page.evaluate("""() => { const F = FBD, S = F.S, p = S.par[0], m = S.mess[0], out = {};
      S.items.forEach(it => { it.x = 690; it.y = 300 }); Object.assign(p, { x: m.x - 30, y: m.y - 10 });
      out.label = F.prompt(0).label; F.act(0, true);
      for (let n = 0; n < 40; n++) F.step(1 / 30);
      F.coach(); F.draw(); out.half = S.mess[0].done; return out }""")
    page.screenshot(path=OUT / "puddle-mopping.png")
    check("puddle: holding act mops it up", "mop" in r["label"] and 0.3 < r["half"] < 0.8, json.dumps(r))
    r = page.evaluate("""() => { const F = FBD, S = F.S;
      for (let n = 0; n < 60; n++) F.step(1 / 30); F.act(0, false); const left = S.mess.length;
      for (let n = 0; n < 60 && S.mode === 'prep'; n++) {
        S.kids.forEach((k, i) => Object.assign(k, { x: 570 + i * 60, y: 650, wait: 9 }));
        Object.assign(S.par[0], { x: 620, y: 620 }); F.step(1 / 30) }
      return { left, mode: S.mode } }""")
    check("puddle: once it is gone the family can leave", r == {"left": 0, "mode": "beach"}, json.dumps(r))
    # With no time to reach the toilet, both kids have an accident every round.
    page.evaluate("FBD.T.potty = .2")
    for i in range(ROUNDS):
        page.evaluate(SEED, i)
        r = page.evaluate(BOT, i)
        check(f"puddle round {i}: accidents can be cleaned up in time", r["mode"] == "beach", json.dumps(r))
        page.evaluate(SEED, i)
        page.evaluate("FBD.start(false)")
        r = page.evaluate(FOLLOW, [16000, False])
        check(f"puddle helper round {i}: its advice still gets everyone to the beach",
              r["mode"] == "end" and r["left"] > 0, json.dumps(r))


def test_music(browser, errors):
    page = open_page(browser, errors)
    page.goto(URL)
    r = page.evaluate("""async () => { const out = {};
      for (const tune of ['house', 'beach', 'sad']) { const d = .18, c = new OfflineAudioContext(1, 44100 * d * 258, 44100);
        for (let n = 0; n < 256; n++) tune === 'sad' ? FBD.sadBand(c, c.destination, n, n * d, d)
          : FBD.band(c, c.destination, n, n * d, d, tune === 'beach');
        const b = (await c.startRendering()).getChannelData(0); let peak = 0, quiet = 0;
        for (let s = 0; s + 44100 < b.length; s += 44100) { let e = 0;
          for (let i = s; i < s + 44100; i++) { e += b[i] * b[i]; peak = Math.max(peak, Math.abs(b[i])) }
          if (Math.sqrt(e / 44100) < .01) quiet++ }
        out[tune] = { peak: +peak.toFixed(2), quiet } }
      return out }""")
    check("music: all three tunes play throughout without clipping",
          all(t["quiet"] == 0 and 0.1 < t["peak"] * 0.6 < 0.95 for t in r.values()), json.dumps(r))
    page.click("#solo")
    page.wait_for_timeout(600)
    check("music: the band starts with the game", page.evaluate("FBD.MU.n") > 0)
    page.keyboard.press("m")
    page.wait_for_timeout(100)
    n = page.evaluate("FBD.MU.n")
    page.wait_for_timeout(500)
    check("music: M stops it", page.evaluate("FBD.MU.n") == n)


def main():
    OUT.mkdir(exist_ok=True)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROME"))
        for test in (test_coop_keyboard, test_solo_rounds, test_phone,
                     test_controllers, test_traps, test_shaking, test_lost, test_embedded, test_helper, test_puddle,
                     test_beach, test_music):
            # Name tests on the command line to run only those, e.g. "helper music".
            if not sys.argv[1:] or test.__name__.removeprefix("test_") in sys.argv[1:]:
                test(browser, errors)
        browser.close()
    check("no JavaScript errors", not errors, "; ".join(errors))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
