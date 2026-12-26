"""The two author cards of the real website, without the QR code, stacked as photo over text.

Needs the dev server: cd front_end && npx vite --port 5199 --strictPort
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).parent / "assets/site"
CSS = """
.author-donation { display: none !important }
.author { display: flex !important; flex-direction: column; width: 290px; padding: 0 !important; border: 0 !important; align-self: start }
.author-photo-wrapper { width: 290px !important; height: 270px; aspect-ratio: auto !important; border-radius: 0 !important }
.author-photo { object-position: 50% 35% }
.author-id { margin-top: 16px }
.author-id h2 { font-size: 26.5px !important; white-space: nowrap }
.author-contacts { align-self: start !important; column-gap: 16px !important }
"""

TIMEOUT = 8000

with sync_playwright() as p:
    page = p.chromium.launch().new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=3)
    page.set_default_timeout(TIMEOUT)
    page.route("**/health", lambda r: r.fulfill(status=200, body="{}", headers={"Access-Control-Allow-Origin": "*"}))
    page.goto("http://localhost:5199/")
    page.get_by_text("Authors", exact=True).first.click()
    page.wait_for_selector(".author")
    page.add_style_tag(content=CSS)
    page.wait_for_function("[...document.querySelectorAll('.author-photo')].every(i => i.complete && i.naturalWidth)")
    page.evaluate("document.fonts.ready.then(() => 1)")
    page.wait_for_timeout(800)
    for i, name in enumerate(("phong", "huy")):
        card = page.locator(".author").nth(i)
        card.screenshot(path=str(OUT / f"author_{name}.png"))
        print(name, card.bounding_box())
