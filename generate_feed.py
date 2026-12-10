#!/usr/bin/env python3
"""Build an RSS 2.0 feed from KARENT's public album listing."""
from datetime import datetime, timezone
from email.utils import format_datetime
from urllib.parse import urljoin, urlparse
import re
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup

SOURCE = "https://karent.jp/album/"
FEED_TITLE = "KARENT – New Albums"
FEED_DESCRIPTION = "New album releases listed on KARENT."
OUTPUT = "feed.xml"
MAX_ITEMS = 40

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; KARENT-RSS-Bot/1.1)"
}

def clean_text(node):
    return " ".join(node.stripped_strings) if node else ""

def parse_album(url):
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    heading = soup.find(["h1", "h2", "h3"])
    title = clean_text(heading)
    if not title:
        title = clean_text(soup.title).split("|")[0].strip()
    if not title:
        title = url.rstrip("/").split("/")[-1]

    creator = ""
    if heading:
        for link in heading.find_all_next("a", limit=20):
            href = urljoin(url, link.get("href", ""))
            if "/artist/" in urlparse(href).path:
                creator = clean_text(link)
                if creator:
                    break

    page_text = soup.get_text(" ", strip=True)
    date_match = re.search(
        r"release\s*[:：]\s*(\d{4})[./年-](\d{1,2})[./月-](\d{1,2})",
        page_text,
        re.IGNORECASE,
    )
    release_date = None
    if date_match:
        y, m, d = map(int, date_match.groups())
        try:
            release_date = datetime(y, m, d, tzinfo=timezone.utc)
        except ValueError:
            pass

    description = f"Artist: {creator}" if creator else "New album listed on KARENT."
    if release_date:
        description += f" Release date: {release_date.date().isoformat()}."
    return title, description, release_date

def find_album_urls(soup):
    found = []
    seen = set()
    for anchor in soup.find_all("a", href=True):
        absolute = urljoin(SOURCE, anchor["href"])
        parsed = urlparse(absolute)
        # Match album detail pages even when KARENT provides absolute URLs,
        # query strings, or fragments. Exclude short numeric pagination paths.
        if parsed.netloc.lower() not in {"karent.jp", "www.karent.jp"}:
            continue
        if not re.fullmatch(r"/album/\d{3,}/?", parsed.path):
            continue
        clean_url = f"https://karent.jp{parsed.path.rstrip('/')}"
        if clean_url not in seen:
            seen.add(clean_url)
            found.append(clean_url)
    return found

def main():
    response = requests.get(SOURCE, headers=HEADERS, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")

    album_urls = find_album_urls(soup)
    print(f"Found {len(album_urls)} album links on KARENT.")
    if not album_urls:
        raise RuntimeError(
            "No album detail links found. KARENT may have changed its page structure "
            "or blocked the request; refusing to publish an empty feed."
        )

    items = []
    for url in album_urls[:MAX_ITEMS]:
        try:
            title, description, release_date = parse_album(url)
            items.append((title, description, release_date, url))
        except Exception as exc:
            print(f"Skipping {url}: {exc}")

    if not items:
        raise RuntimeError("Album links were found, but no album pages could be parsed.")

    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = FEED_TITLE
    ET.SubElement(channel, "link").text = SOURCE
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
