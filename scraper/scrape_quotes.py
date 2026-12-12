#!/usr/bin/env python3
"""Scrape quotes from https://quotes.toscrape.com and save them as CSV or JSON.

quotes.toscrape.com is a public sandbox site built for practising scraping,
so it is fine to run this script as often as you like. The script still
behaves politely: it sends a real User-Agent, waits between requests and
retries a failed page a few times before giving up.

Examples
--------
    python scraper/scrape_quotes.py --pages 3 --out output/quotes.csv
    python scraper/scrape_quotes.py --pages 2 --out output/quotes.json
    python scraper/scrape_quotes.py --pages 0 --out output/all_quotes.csv   # 0 = every page
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://quotes.toscrape.com"
USER_AGENT = "python-automation-samples/1.0 (portfolio demo script)"
REQUEST_TIMEOUT = 15  # seconds
RETRIES = 3
DEFAULT_DELAY = 1.0  # seconds between page requests


def fetch_page(url: str, session: requests.Session) -> BeautifulSoup:
    """Download one page and return its parsed HTML.

    Network errors are retried with a growing pause so a single hiccup does
    not kill a long run.
    """
    last_error: Exception | None = None
    for attempt in range(1, RETRIES + 1):
        try:
            response = session.get(
                url,
                timeout=REQUEST_TIMEOUT,
                headers={"User-Agent": USER_AGENT},
            )
            response.raise_for_status()
            return BeautifulSoup(response.text, "html.parser")
        except requests.RequestException as exc:
            last_error = exc
            pause = DEFAULT_DELAY * attempt
            print(
                f"  ! {url} failed (attempt {attempt}/{RETRIES}): {exc}",
                file=sys.stderr,
            )
            time.sleep(pause)
    raise SystemExit(f"could not fetch {url}: {last_error}")


def parse_quotes(soup: BeautifulSoup) -> list[dict]:
    """Turn one page of HTML into a list of quote records."""
    quotes = []
    for block in soup.select("div.quote"):
        text_el = block.select_one("span.text")
        author_el = block.select_one("small.author")
        if text_el is None or author_el is None:
            continue  # malformed block, skip it rather than crash
        raw_text = text_el.get_text(strip=True)
        quotes.append(
            {
                "text": raw_text.strip().strip('\u201c\u201d"'),
                "author": author_el.get_text(strip=True),
                "tags": [tag.get_text(strip=True) for tag in block.select("div.tags a.tag")],
            }
        )
    return quotes


def next_page_url(soup: BeautifulSoup) -> str | None:
    """Return the absolute URL of the next page, or None on the last page."""
    link = soup.select_one("li.next a")
    if link is None or not link.get("href"):
        return None
    return BASE_URL + link["href"]


def scrape(max_pages: int, delay: float) -> list[dict]:
    """Walk the paginated list and collect every quote."""
    records: list[dict] = []
    url: str | None = BASE_URL + "/"
    page = 1
    with requests.Session() as session:
        while url and (max_pages == 0 or page <= max_pages):
            print(f"page {page}: {url}")
            soup = fetch_page(url, session)
            page_records = parse_quotes(soup)
            records.extend(page_records)
            print(f"  -> {len(page_records)} quotes (total {len(records)})")
            url = next_page_url(soup)
            page += 1
            if url:
                time.sleep(delay)  # stay polite
    return records


def write_csv(records: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["author", "text", "tags"])
        writer.writeheader()
        for record in records:
            writer.writerow(
                {
                    "author": record["author"],
                    "text": record["text"],
                    "tags": "; ".join(record["tags"]),
                }
            )


def write_json(records: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(records, handle, ensure_ascii=False, indent=2)


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape quotes.toscrape.com into CSV or JSON.")
    parser.add_argument("--pages", type=int, default=2, help="how many pages to read (0 = all)")
    parser.add_argument("--out", type=Path, default=Path("output/quotes.csv"), help="output file (.csv or .json)")
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY, help="seconds to wait between pages")
    args = parser.parse_args()

    if args.pages < 0:
        parser.error("--pages cannot be negative")
    if args.out.suffix.lower() not in {".csv", ".json"}:
        parser.error("--out must end with .csv or .json")

    records = scrape(max_pages=args.pages, delay=args.delay)
    if not records:
        raise SystemExit("no quotes found, nothing written")

    if args.out.suffix.lower() == ".json":
        write_json(records, args.out)
    else:
        write_csv(records, args.out)
    print(f"saved {len(records)} quotes to {args.out}")


if __name__ == "__main__":
    main()
