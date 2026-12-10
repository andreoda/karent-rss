#!/usr/bin/env python3
"""Build an RSS 2.0 feed from KARENT's album listing."""
from datetime import datetime, timezone
from email.utils import format_datetime
from urllib.parse import urljoin
import re
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup

SOURCE = "https://karent.jp/album/"
FEED_TITLE = "KARENT – New Albums"
FEED_DESCRIPTION = "New album releases listed on KARENT."
FEED_LINK = SOURCE
OUTPUT = "feed.xml"
MAX_ITEMS = 40

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; KARENT-RSS-Bot/1.0; +https://github.com/)"
}

def clean_text(node):
    return " ".join(node.stripped_strings) if node else ""

def parse_album(url):
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    # KARENT album pages expose the album title as the main heading.
    heading = soup.find(["h1", "h2", "h3"])
    title = clean_text(heading)
    if not title:
        title = clean_text(soup.title).split("|")[0].strip()
    if not title:
        title = url.rstrip("/").split("/")[-1]

    # The creator is normally the first linked name immediately after the title.
    creator = ""
    if heading:
        for sibling in heading.find_all_next(["a", "p", "div"], limit=8):
            candidate = clean_text(sibling)
            href = sibling.get("href", "")
            if candidate and href and "/artist/" in href:
                creator = candidate
                break

    page_text = soup.get_text(" ", strip=True)
    date_match = re.search(r"(?:release|Release)\s*[:：]\s*(\d{4})[./年-](\d{1,2})[./月-](\d{1,2})", page_text)
    release_date = None
    if date_match:
        y, m, d = map(int, date_match.groups())
        try:
            release_date = datetime(y, m, d, tzinfo=timezone.utc)
        except ValueError:
            pass

    description = f"Creator: {creator}" if creator else "New album listed on KARENT."
    if release_date:
        description += f" Release date: {release_date.date().isoformat()}."
    return title, description, release_date

def main():
    response = requests.get(SOURCE, headers=HEADERS, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    seen = set()
    album_urls = []
    for a in soup.find_all("a", href=True):
        href = a["href"].split("#", 1)[0]
        if re.fullmatch(r"/album/\d+/?", href):
            absolute = urljoin(SOURCE, href.rstrip("/") + "/")
            if absolute not in seen:
                seen.add(absolute)
                album_urls.append(absolute)

    items = []
    for url in album_urls[:MAX_ITEMS]:
        try:
            title, description, release_date = parse_album(url)
            items.append((title, description, release_date, url))
        except Exception as exc:
            print(f"Skipping {url}: {exc}")

    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = FEED_TITLE
    ET.SubElement(channel, "link").text = FEED_LINK
    ET.SubElement(channel, "description").text = FEED_DESCRIPTION
    ET.SubElement(channel, "language").text = "en"
    ET.SubElement(channel, "lastBuildDate").text = format_datetime(datetime.now(timezone.utc))

    for title, description, release_date, url in items:
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = title
        ET.SubElement(item, "link").text = url
        ET.SubElement(item, "guid", isPermaLink="true").text = url
        ET.SubElement(item, "description").text = description
        if release_date:
            ET.SubElement(item, "pubDate").text = format_datetime(release_date)

    ET.indent(rss, space="  ")
    ET.ElementTree(rss).write(OUTPUT, encoding="utf-8", xml_declaration=True)
    print(f"Wrote {OUTPUT} with {len(items)} album entries.")

if __name__ == "__main__":
    main()
