"""Capture AS-IS / TO-BE card thumbnails for the redesign lab.

Renders every non-document item from items.js against the current web_build pages with the same
specimen.js the lab uses, then saves shots/<id>-before.jpg and shots/<id>-after.jpg.
Run it again after the public site changes so the card thumbnails match web_build.

    python redesign-lab/capture.py            # all items
    python redesign-lab/capture.py home-hero-search products-card
"""

from __future__ import annotations

import asyncio
import io
import json
import sys
from pathlib import Path

from PIL import Image
from playwright.async_api import async_playwright
from serve import start

LAB = Path(__file__).resolve().parent
SHOTS = LAB / "shots"
WIDTHS = {"desktop": 1280, "mobile": 390}
THUMB_WIDTH = 720
THUMB_RATIO = 0.625
MOBILE_MAX_HEIGHT = 760
CANVAS = "#e9ecf1"


def save_thumbnail(png: bytes, target: Path, focus: list[int] | None, mobile: bool) -> None:
    image = Image.open(io.BytesIO(png)).convert("RGB")
    if focus:
        left, width = focus
        image = image.crop((left, 0, min(image.width, left + width), image.height))
    if mobile:
        image = image.crop((0, 0, image.width, min(image.height, MOBILE_MAX_HEIGHT)))
        canvas = Image.new("RGB", (round(image.height / THUMB_RATIO), image.height), CANVAS)
    else:
        image = image.crop((0, 0, image.width, min(image.height, round(image.width * THUMB_RATIO))))
        canvas = Image.new("RGB", (image.width, round(image.width * THUMB_RATIO)), CANVAS)
    canvas.paste(image, ((canvas.width - image.width) // 2, (canvas.height - image.height) // 2))
    canvas = canvas.resize((THUMB_WIDTH, round(canvas.height * THUMB_WIDTH / canvas.width)), Image.LANCZOS)
    canvas.save(target, "JPEG", quality=82, optimize=True)


async def capture(only: list[str]) -> int:
    server = start(0)
    base = f"http://127.0.0.1:{server.server_address[1]}"
    SHOTS.mkdir(exist_ok=True)
    failures = 0
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        probe = await browser.new_page()
        await probe.goto(f"{base}/index.html")
        await probe.add_script_tag(path=str(LAB / "items.js"))
        items = json.loads(
            await probe.evaluate(
                "JSON.stringify(LAB_ITEMS.filter(i => i.kind !== 'doc').map(i => ({id: i.id, page: i.page, target: i.target, viewport: i.viewport || 'desktop', screenHeight: i.screenHeight || 0, focus: i.focus || null})))"
            )
        )
        await probe.close()
        for item in items:
            if only and item["id"] not in only:
                continue
            width = WIDTHS[item["viewport"]]
            for variant in ("before", "after"):
                page = await browser.new_page(viewport={"width": width, "height": item["screenHeight"] or 900})
                await page.goto(f"{base}/{item['page']}", wait_until="load")
                await page.add_script_tag(path=str(LAB / "items.js"))
                await page.add_script_tag(path=str(LAB / "specimen.js"))
                result = await page.evaluate(
                    "async ([id, variant]) => LabSpecimen.render(document, LabSpecimen.find(id), variant)",
                    [item["id"], variant],
                )
                await page.wait_for_timeout(700)
                if not result["ok"]:
                    failures += 1
                    print(f"FAIL {item['id']} {variant}: {result['message']}")
                    await page.close()
                    continue
                if item["screenHeight"]:
                    png = await page.screenshot()
                else:
                    png = await page.locator(item["target"]).first.screenshot()
                save_thumbnail(png, SHOTS / f"{item['id']}-{variant}.jpg", item["focus"], item["viewport"] == "mobile")
                print(f"ok   {item['id']} {variant}")
                await page.close()
        await browser.close()
    server.shutdown()
    return failures


if __name__ == "__main__":
    sys.exit(1 if asyncio.run(capture(sys.argv[1:])) else 0)
