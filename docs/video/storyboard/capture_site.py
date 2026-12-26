"""Sharp pictures of the real website for the video, with the saved sample result (nothing is sent anywhere).

Needs the dev server: cd front_end && npx vite --port 5173
"""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).parent / "assets/site"
OUT.mkdir(exist_ok=True)
PHOTO = ROOT / "front_end/public/examples/daytona.jpg"
result = next(e["result"] for e in json.loads((ROOT / "front_end/src/data/examples.json").read_text("utf-8")) if e["id"] == "daytona")
cors = {"Access-Control-Allow-Origin": "*"}
boxes, pending = {}, []

with sync_playwright() as p:
    page = p.chromium.launch().new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=3)
    page.route("**/health", lambda r: r.fulfill(status=200, body="{}", headers=cors))
    page.route("**/predict", lambda r: pending.append(r))
    page.goto("http://localhost:5173/")
    page.wait_for_load_state("networkidle")
    page.add_style_tag(content=".tutorial-panel{visibility:hidden}::-webkit-scrollbar{display:none}")

    def shot(name, *selectors):
        page.wait_for_timeout(900)
        page.screenshot(path=str(OUT / f"{name}.png"))
        for s in selectors:
            boxes[f"{name} {s}"] = page.locator(s).first.bounding_box()

    shot("empty", ".drop-zone", ".find-btn", ".prediction-panel")
    page.set_input_files("input[type=file]", str(PHOTO))
    page.wait_for_timeout(1500)
    page.mouse.move(900, 700)
    shot("photo", ".find-btn")
    boxes["photo img"] = page.evaluate("() => { const i=[...document.querySelectorAll('img')].filter(i=>i.src.startsWith('blob')||i.src.startsWith('data')).map(i=>i.getBoundingClientRect())[0]; return i && {x:i.x,y:i.y,width:i.width,height:i.height}; }")
    page.locator(".find-btn").click()
    page.mouse.move(900, 700)
    shot("busy")
    pending[0].fulfill(status=200, json=result, headers=cors)
    page.wait_for_selector(".variant.best")
    page.wait_for_timeout(1500)
    shot("result", ".variant.best", ".variant.best .variant-refs button", ".variant.best .variant-shown a")
    boxes["result imgs"] = page.evaluate("() => [...document.querySelectorAll('.prediction-panel img')].map(i=>[i.src.slice(-60),i.getBoundingClientRect().toJSON()])")
(OUT / "boxes.json").write_text(json.dumps(boxes, indent=1))
print(json.dumps(boxes)[:2500])
