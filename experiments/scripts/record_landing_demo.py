"""Record the landing page demo video from the real front end.

Needs the dev server on http://localhost:5173, ffmpeg and Google Chrome. The
backend is faked with the saved Daytona sample result, so nothing is sent to the
server. The Google Images scenes are screenshots taken at the start of each run
(a Chrome window opens briefly), drawn inside a hand-made browser tab bar. The
sample photo is placed among the search results so it can be "copied".

    python experiments/scripts/record_landing_demo.py

Writes front_end/public/demo/rolex-demo.mp4 and rolex-demo.jpg (poster), and
prints the start time of each step for TutorialPanel.jsx.
"""
import base64
import json
import subprocess
import tempfile
import time
import urllib.parse
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
PHOTO = ROOT / "front_end/public/examples/daytona.jpg"
OUT = ROOT / "front_end/public/demo"
WIDTH, HEIGHT = 1280, 800
BAR = 76  # height of the drawn browser tabs and address bar
VIEW = HEIGHT - BAR
QUERY = "rolex daytona panda"
SPEED = 2  # the saved video plays this many times faster than the recording
REF_QUERY = "Rolex Daytona Panda 116500LN"  # what "More on Google" searches for

result = next(
    e["result"]
    for e in json.loads((ROOT / "front_end/src/data/examples.json").read_text("utf-8"))
    if e["id"] == "daytona"
)

# Google puts ads above the picture grid; hide them.
HIDE_ADS = """
() => {
  let e = [...document.querySelectorAll('span, div, h1, h2')].find(
    (n) => n.childElementCount < 3 && /^Sponsored/.test(n.textContent.trim()) && n.textContent.length < 40);
  while (e?.parentElement && !e.parentElement.querySelector('[data-lpage]')) e = e.parentElement;
  if (e) e.style.display = 'none';
}
"""

# Swap one search result for the sample photo, and return where it ended up.
PLANT = """
async (photo) => {
  const cards = [...document.querySelectorAll('[data-lpage]')].slice(0, 5);
  const big = (card) => [...card.querySelectorAll('img')].sort((a, b) => b.height - a.height)[0];
  const card = cards.sort((a, b) => Math.abs(big(a).height - 290) - Math.abs(big(b).height - 290))[0];
  const img = big(card);
  const { width, height } = img.getBoundingClientRect();
  img.removeAttribute('srcset');
  img.src = photo;
  Object.assign(img.style, { width: width + 'px', height: height + 'px', objectFit: 'cover' });
  await img.decode();
  card.querySelectorAll('img').forEach((i) => { if (i !== img && i.width < 40) i.style.visibility = 'hidden'; });
  const walker = document.createTreeWalker(card, NodeFilter.SHOW_TEXT);
  const texts = [];
  while (walker.nextNode()) if (walker.currentNode.textContent.trim()) texts.push(walker.currentNode);
  const title = [...texts].sort((a, b) => b.length - a.length)[0];
  texts.forEach((t) => { t.textContent = t === title ? 'Rolex Cosmograph Daytona Panda' : ''; });
  const source = texts.find((t) => t !== title);
  if (source) source.textContent = 'Wikimedia Commons';
  const box = img.getBoundingClientRect();
  return { x: box.x, y: box.y, width: box.width, height: box.height };
}
"""


def data_url(jpeg):
    return "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()


def capture_google(p, photo):
    """Screenshot the three Google pages. Headless Chrome gets a bot check, so show the window."""
    browser = p.chromium.launch(
        channel="chrome", headless=False,
        args=["--disable-blink-features=AutomationControlled", "--blink-settings=preferredColorScheme=1"],
    )
    page = browser.new_page(
        viewport={"width": WIDTH, "height": VIEW}, locale="en-US", color_scheme="light",
        extra_http_headers={"Sec-CH-Prefers-Color-Scheme": "light"},
    )
    shots = {}

    page.goto("https://www.google.com/imghp?hl=en&gl=us")
    page.wait_for_timeout(2500)
    shots["search_box"] = page.locator("[name=q]").first.bounding_box()
    page.evaluate("document.activeElement.blur()")
    shots["home"] = data_url(page.screenshot(type="jpeg", quality=90))

    for name, query in (("results", QUERY), ("reference", REF_QUERY)):
        page.goto(f"https://www.google.com/search?udm=2&hl=en&gl=us&q={urllib.parse.quote(query)}")
        page.wait_for_selector("[data-lpage]")
        for _ in range(5):  # load the lazy pictures
            page.mouse.wheel(0, 500)
            page.wait_for_timeout(600)
        page.evaluate("scrollTo(0, 0)")
        page.evaluate(HIDE_ADS)
        page.wait_for_timeout(800)
        if name == "results":
            shots["card"] = page.evaluate(PLANT, photo)
        shots[name] = data_url(
            page.screenshot(type="jpeg", quality=88, full_page=True,
                            clip={"x": 0, "y": 0, "width": WIDTH, "height": 1700})
        )
    browser.close()
    return shots


# The guide must not appear inside its own recording. The cursor, browser bar,
# right-click menu and key caps are drawn by hand: headless browsers show none.
SETUP = """
({ bar, home, searchBox, photo }) => {
  const style = document.createElement('style');
  style.textContent = `
    .tutorial-panel { visibility: hidden; }
    body { margin-top: ${bar}px !important; }
    #root { transform-origin: 0 0; transform: translate(0, 0) scale(1);
      transition: transform 1s cubic-bezier(.65,0,.25,1); }
    html, body { overflow: hidden; background: #F6F2E8; }
    ::-webkit-scrollbar { display: none; }
    #cursor { position: fixed; left: 0; top: 0; z-index: 9999; pointer-events: none;
      transition: transform .75s cubic-bezier(.5,0,.2,1); }
    #cursor svg { display: block; transition: scale .12s; }
    #cursor.down svg { scale: .8; }

    #chrome { position: fixed; inset: 0 0 auto 0; height: ${bar}px; z-index: 9000;
      background: #DEE1E6; font: 13px/1 "Segoe UI", Arial, sans-serif; color: #202124; }
    #tabs { display: flex; gap: 2px; padding: 7px 10px 0; height: 40px; box-sizing: border-box; }
    .tab { width: 250px; padding: 10px 14px; box-sizing: border-box; border-radius: 9px 9px 0 0;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: #474a4f; }
    .tab.on { background: #fff; color: #202124; }
    .tab[hidden] { display: none; }
    #address { height: 36px; background: #fff; padding: 4px 14px; box-sizing: border-box; }
    #url { height: 28px; border-radius: 14px; background: #F1F3F4; padding: 7px 16px;
      box-sizing: border-box; white-space: nowrap; overflow: hidden; }

    #web { position: fixed; left: 0; right: 0; top: ${bar}px; bottom: 0; z-index: 8000;
      overflow: hidden; background: #fff; }
    #web[hidden] { display: none; }
    #shot { display: block; width: 100%; transition: transform 1.3s cubic-bezier(.45,0,.2,1); }
    #typed { position: absolute; display: flex; align-items: center; background: #fff;
      font: 16px Arial, sans-serif; color: #202124; white-space: pre; }
    #typed[hidden] { display: none; }
    #typed::after { content: ''; width: 1px; height: 20px; background: #202124; }

    #pick { position: absolute; border: 3px solid #1a73e8; border-radius: 12px; box-sizing: border-box; }
    #menu { position: fixed; z-index: 8500; width: 230px; padding: 6px 0; background: #fff;
      border: 1px solid #dadce0; border-radius: 8px; box-shadow: 0 8px 24px rgba(0,0,0,.2);
      font: 14px/1 "Segoe UI", Arial, sans-serif; color: #202124; }
    #menu div { padding: 10px 16px; }
    #menu div.hot { background: #E8EAED; }

    #keys { position: fixed; left: 50%; bottom: 38px; z-index: 9500; translate: -50% 0;
      display: flex; align-items: center; gap: 14px; padding: 18px 28px 20px;
      background: #0B2F23; border: 2px solid #C9A348; border-radius: 14px;
      box-shadow: 0 18px 40px rgba(0,0,0,.35); white-space: nowrap;
      font-family: "Tienne", Georgia, serif; color: #F6F2E8;
      animation: keys-in .35s cubic-bezier(.2,1.4,.4,1) both; }
    #keys kbd { min-width: 38px; padding: 12px 18px; text-align: center; border-radius: 9px;
      background: #F6F2E8; color: #0B2F23; border-bottom: 6px solid #C9A348;
      font: 700 30px/1 "Segoe UI", Arial, sans-serif; animation: key-press .5s .55s both; }
    #keys kbd:last-of-type { animation-delay: .75s; }
    #keys b { font-weight: 400; font-size: 26px; color: #F0D488; }
    #keys span { margin-left: 12px; font-size: 30px; }
    @keyframes keys-in { from { opacity: 0; transform: translateY(30px) scale(.9); } }
    @keyframes key-press { 40%, 70% { transform: translateY(5px); border-bottom-width: 1px;
      background: #F0D488; } }

    #yours { position: fixed; right: 26px; bottom: 26px; z-index: 8600; width: 190px; padding: 8px 8px 0;
      background: #fff; border: 2px solid #C9A348; box-shadow: 0 14px 34px rgba(0,0,0,.35);
      font: 20px/2 "Tienne", Georgia, serif; text-align: center; color: #0B2F23;
      animation: keys-in .4s ease both; }
    #yours img { display: block; width: 100%; height: 200px; object-fit: cover; }
  `;
  document.head.append(style);

  const add = (id, html) => {
    const node = document.createElement('div');
    node.id = id;
    node.innerHTML = html;
    document.body.append(node);
    return node;
  };
  add('chrome', `<div id="tabs"><div class="tab on" id="tab-google">Google Images</div>
    <div class="tab" id="tab-app">Rolex Finder</div><div class="tab" id="tab-new" hidden></div></div>
    <div id="address"><div id="url">google.com/imghp</div></div>`);
  const web = add('web', `<img id="shot" src="${home}"><div id="typed"></div>`);
  Object.assign(web.querySelector('#typed').style, {
    left: searchBox.x + 'px', top: searchBox.y + 'px',
    width: searchBox.width + 'px', height: searchBox.height + 'px',
  });
  const cursor = add('cursor', `<svg width="30" height="30" viewBox="0 0 24 24">
    <path d="M4 2l16 11-7 1-3.5 7z" fill="#111" stroke="#fff" stroke-width="1.6"/></svg>`);
  cursor.style.transform = 'translate(900px, 620px)';
  new Image().src = photo;
}
"""

# Show one browser tab: its title, address and (for Google) its screenshot.
TAB = """
({ id, title, url, shot }) => {
  const tab = document.getElementById(id);
  tab.hidden = false;
  if (title) tab.textContent = title;
  document.querySelectorAll('.tab').forEach((t) => t.classList.toggle('on', t === tab));
  document.getElementById('url').textContent = url;
  const web = document.getElementById('web');
  web.hidden = !shot;
  if (shot) {
    const img = document.getElementById('shot');
    img.style.transition = 'none';
    img.style.transform = 'none';
    img.src = shot;
    img.offsetHeight;
    img.style.transition = '';
  }
}
"""


def tab(page, id, url, title=None, shot=None):
    page.evaluate(TAB, {"id": id, "url": url, "title": title, "shot": shot})


def keys(page, letter, caption):
    page.evaluate(
        """([letter, caption]) => {
          const node = document.createElement('div');
          node.id = 'keys';
          node.innerHTML = `<kbd>Ctrl</kbd><b>+</b><kbd>${letter}</kbd><span>${caption}</span>`;
          document.body.append(node);
        }""",
        [letter, caption],
    )


def remove(page, *ids):
    page.evaluate("ids => ids.forEach(id => document.getElementById(id)?.remove())", list(ids))


def scroll(page, y):
    page.evaluate("y => document.getElementById('shot').style.transform = `translateY(${-y}px)`", y)
    page.wait_for_timeout(1600)


def camera(page, scale, focus_x=0, focus_y=0):
    """Zoom so that the page point (focus_x, focus_y) sits as near the centre as possible."""
    x = min(0, max(WIDTH - WIDTH * scale, WIDTH / 2 - focus_x * scale))
    y = min(0, max(VIEW - VIEW * scale, VIEW / 2 - (focus_y - BAR) * scale))
    page.evaluate(
        "t => document.getElementById('root').style.transform = t",
        f"translate({x}px, {y}px) scale({scale})",
    )


def centre(page, selector):
    box = page.locator(selector).first.bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def move(page, x, y):
    page.evaluate(
        "([x, y]) => document.getElementById('cursor').style.transform = `translate(${x}px, ${y}px)`",
        [x, y],
    )
    page.wait_for_timeout(800)


def press(page):
    page.evaluate("document.getElementById('cursor').classList.add('down')")
    page.wait_for_timeout(140)
    page.evaluate("document.getElementById('cursor').classList.remove('down')")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    frames, marks = [], []
    pending = []

    photo = data_url(PHOTO.read_bytes())

    with sync_playwright() as p:
        google = capture_google(p, photo)
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        cors = {"Access-Control-Allow-Origin": "*"}
        page.route("**/health", lambda r: r.fulfill(status=200, body="{}", headers=cors))
        page.route("**/predict", lambda r: pending.append(r))
        page.goto("http://localhost:5173/")
        page.wait_for_load_state("networkidle")
        box = google["search_box"]
        page.evaluate(SETUP, {"bar": BAR, "home": google["home"], "searchBox": box, "photo": photo})
        page.wait_for_timeout(800)

        cdp = page.context.new_cdp_session(page)

        def on_frame(event):
            frames.append((event["metadata"]["timestamp"], base64.b64decode(event["data"])))
            cdp.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})

        cdp.on("Page.screencastFrame", on_frame)
        cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92})
        start = time.time()

        def mark():
            marks.append(round((time.time() - start) / SPEED, 2))

        # 1. Search Google Images and copy a photo.
        mark()
        move(page, box["x"] + 130, BAR + box["y"] + box["height"] / 2)
        press(page)
        for i in range(1, len(QUERY) + 1):
            page.evaluate("t => document.getElementById('typed').textContent = t", QUERY[:i])
            page.wait_for_timeout(75)
        page.wait_for_timeout(500)
        page.evaluate("document.getElementById('typed').hidden = true")
        tab(page, "tab-google", f"google.com/search?q={QUERY.replace(' ', '+')}&udm=2",
            f"{QUERY} - Google", google["results"])
        page.wait_for_timeout(1400)
        card = google["card"]
        down = max(0, card["y"] + card["height"] / 2 - VIEW / 2)
        scroll(page, down)
        x, y = card["x"] + card["width"] / 2, BAR + card["y"] - down + card["height"] / 2
        move(page, x, y)
        press(page)
        page.evaluate(
            """([c, down, x, y]) => {
              const pick = document.createElement('div');
              pick.id = 'pick';
              Object.assign(pick.style, { left: c.x + 'px', top: c.y - down + 'px',
                width: c.width + 'px', height: c.height + 'px' });
              document.getElementById('web').append(pick);
              const menu = document.createElement('div');
              menu.id = 'menu';
              menu.innerHTML = '<div>Open image in new tab</div><div>Save image as...</div>' +
                '<div id="copy">Copy image</div><div>Copy image address</div>';
              Object.assign(menu.style, { left: x + 6 + 'px', top: y + 6 + 'px' });
              document.body.append(menu);
            }""",
            [card, down, x, y],
        )
        page.wait_for_timeout(900)
        move(page, *centre(page, "#copy"))
        page.evaluate("document.getElementById('copy').classList.add('hot')")
        page.wait_for_timeout(300)
        press(page)
        remove(page, "menu")
        keys(page, "C", "Copy the photo")
        page.wait_for_timeout(2200)
        remove(page, "keys", "pick")

        # 2. Switch to Rolex Finder and paste.
        mark()
        move(page, *centre(page, "#tab-app"))
        press(page)
        tab(page, "tab-app", "rolex-finder")
        page.wait_for_timeout(600)
        drop = centre(page, ".drop-zone")
        camera(page, 1.45, drop[0], drop[1] + 90)
        page.wait_for_timeout(1100)
        move(page, *centre(page, ".drop-zone"))
        keys(page, "V", "Paste your photo")
        page.wait_for_timeout(1300)
        page.set_input_files("input[type=file]", str(PHOTO))
        page.wait_for_timeout(1700)
        remove(page, "keys")
        page.wait_for_timeout(300)

        # 3. Press Find.
        mark()
        move(page, *centre(page, ".find-btn"))
        page.wait_for_timeout(300)
        press(page)
        page.locator(".find-btn").click()
        page.wait_for_timeout(250)
        camera(page, 1)
        page.wait_for_timeout(1900)

        # 4. See the match, then look at another reference.
        mark()
        pending[0].fulfill(status=200, json=result, headers=cors)
        page.wait_for_selector(".variant.best")
        page.wait_for_timeout(1500)
        compare = centre(page, ".variant.best")
        left = page.locator(".prediction-panel").bounding_box()["x"]
        scale = WIDTH / (WIDTH - left) + 0.02
        camera(page, scale, left + WIDTH / 2 / scale, compare[1])
        page.wait_for_timeout(1500)
        other = ".variant.best .variant-refs button >> nth=1"
        move(page, *centre(page, other))
        press(page)
        page.locator(".variant.best .variant-refs button").nth(1).click()
        page.wait_for_timeout(2200)
        page.screenshot(path=str(OUT / "rolex-demo.jpg"), type="jpeg", quality=82)

        # 5. Open the reference on Google in a new tab and look through it.
        mark()
        move(page, *centre(page, ".variant.best .variant-shown a"))
        page.wait_for_timeout(500)
        press(page)
        page.wait_for_timeout(200)
        tab(page, "tab-new", f"google.com/search?q={REF_QUERY.replace(' ', '+')}&udm=2",
            f"{REF_QUERY} - Google", google["reference"])
        camera(page, 1)
        page.evaluate(
            """photo => {
              const node = document.createElement('div');
              node.id = 'yours';
              node.innerHTML = `<img src="${photo}">Your photo`;
              document.body.append(node);
            }""",
            photo,
        )
        move(page, 700, 520)
        page.wait_for_timeout(1200)
        for y in (330, 720, 260, 0):
            scroll(page, y)
            page.wait_for_timeout(300)
        page.wait_for_timeout(1500)

        cdp.send("Page.stopScreencast")
        end = time.time()
        browser.close()

    with tempfile.TemporaryDirectory() as tmp:
        lines = []
        for i, (stamp, data) in enumerate(frames):
            name = Path(tmp) / f"{i:05}.jpg"
            name.write_bytes(data)
            until = frames[i + 1][0] if i + 1 < len(frames) else end
            lines += [f"file '{name.as_posix()}'", f"duration {max(until - stamp, 0.001):.4f}"]
        lines.append(lines[-2])
        listing = Path(tmp) / "frames.txt"
        listing.write_text("\n".join(lines))
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
             "-vf", f"setpts=PTS/{SPEED},fps=30,scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
             "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "libx264", "-preset", "slow", "-crf", "25",
             "-movflags", "+faststart", "-an", str(OUT / "rolex-demo.mp4")],
            check=True,
        )

    size = (OUT / "rolex-demo.mp4").stat().st_size // 1024
    print(f"frames={len(frames)} seconds={(end - start) / SPEED:.1f} size={size}KB step starts={marks}")


if __name__ == "__main__":
    main()
