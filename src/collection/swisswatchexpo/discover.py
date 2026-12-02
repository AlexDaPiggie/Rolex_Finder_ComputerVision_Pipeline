"""Queue product pages across SwissWatchExpo brand catalogs."""

import argparse
import re
import time
from itertools import zip_longest
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

from src.collection.label_pilot import read_rows
from src.collection.swisswatchexpo.products import SHOP, STOCK_IN_PRODUCT_PATH, product_url

CARD_STOCK = re.compile(r"\bStock Number:\s*(\d+)\b", re.I)


def catalog_products(html, page, brand):
    for anchor in BeautifulSoup(html, "html.parser").select("a[href]"):
        stock = CARD_STOCK.search(anchor.get_text(" ", strip=True))
        if stock is None:
            continue
        try:
            link = product_url(urljoin(page, anchor["href"]))
        except ValueError:
            continue
        path = urlsplit(link).path
        if path.startswith((f"/watches/{brand}-", f"/watches/{brand}/")):
            if STOCK_IN_PRODUCT_PATH.fullmatch(path)[1] == stock[1]:
                yield stock[1], link


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("brands", nargs="+", help="Brand slugs from the shop's catalog")
    parser.add_argument("--pages", type=int, default=1, help="Maximum catalog pages per brand")
    parser.add_argument("--skip-urls", type=Path, action="append", default=[])
    parser.add_argument("--skip-manifest", type=Path, action="append", default=[])
    args = parser.parse_args()
    if args.pages < 1 or any(not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", brand) for brand in args.brands):
        parser.error("Use a positive page count and lowercase brand slugs")
    seen = {
        match[1]
        for path in args.skip_urls for line in path.read_text(encoding="utf-8-sig").splitlines()
        if (match := STOCK_IN_PRODUCT_PATH.fullmatch(urlsplit(line.strip()).path))
    }
    seen.update(row["stock_number"] for path in args.skip_manifest for row in read_rows(path, ("stock_number",)))
    queues = []
    with requests.Session() as session:
        for brand in dict.fromkeys(args.brands):
            links = []
            for number in range(1, args.pages + 1):
                base = f"https://{SHOP}/watches/{brand}/"
                page = base if number == 1 else f"{base}all/{number}/"
                response = session.get(page, timeout=20)
                time.sleep(1)
                if response.status_code in {404, 410}:
                    break
                response.raise_for_status()
                products = list(catalog_products(response.text, response.url, brand))
                if not products:
                    break
                for stock, link in products:
                    if stock not in seen:
                        seen.add(stock)
                        links.append(link)
            queues.append(links)
            print(f"{brand}: {len(links)} listing leads", flush=True)
    ordered = [link for group in zip_longest(*queues) for link in group if link is not None]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(f"{link}\n" for link in ordered), encoding="utf-8")
    print(f"Saved {len(ordered)} listing leads")


if __name__ == "__main__":
    main()
