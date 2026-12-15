#!/usr/bin/env python3
"""Validate the shared style and lead CTA on every published content page.

The sitemap is the public contract, so this intentionally discovers pages from
it instead of keeping a hard-coded list of the first five translations.
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
STYLE_PREFIX = "/assets/blog.css"
HOMES = {"pl": "/", "en": "/en/", "de": "/de/", "fr": "/fr/", "uk": "/ua/"}
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.lang = ""
        self.styles: list[str] = []
        self.links: list[str] = []
        self.prohibited: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "html":
            self.lang = values.get("lang", "")
        if tag == "link" and values.get("rel", "").lower() == "stylesheet":
            href = values.get("href", "")
            if href.startswith(STYLE_PREFIX):
                self.styles.append(href)
            elif not href.startswith("https://fonts.googleapis.com/"):
                self.prohibited.append("additional stylesheet")
        if tag == "style" or "style" in values:
            self.prohibited.append("inline style")
        if tag == "a":
            self.links.append(values.get("href", ""))


def local_file(url: str) -> Path:
    path = urlsplit(url).path
    return ROOT / (path.lstrip("/") + ("index.html" if path.endswith("/") else ""))


def main() -> int:
    css = (ROOT / "assets" / "blog.css").read_text(encoding="utf-8")
    errors: list[str] = []
    if ".tool-grid" not in css or ".article a.button:not(.button--secondary)" not in css:
        errors.append("shared stylesheet misses required content styles")

    sitemap = ET.parse(ROOT / "sitemap.xml").getroot()
    checked = 0
    for node in sitemap.findall("s:url", NS):
        url = node.findtext("s:loc", namespaces=NS)
        if not url:
            continue
        file = local_file(url)
        if not file.exists():
            errors.append(f"{url}: missing local file")
            continue
        source = file.read_text(encoding="utf-8")
        if STYLE_PREFIX not in source:
            continue
        checked += 1
        page = Page()
        page.feed(source)
        if page.lang not in HOMES:
            errors.append(f"{file.relative_to(ROOT)}: unsupported html language {page.lang!r}")
            continue
        if len(page.styles) != 1:
            errors.append(f"{file.relative_to(ROOT)}: expected one shared blog stylesheet")
        cta = HOMES[page.lang] + "#form"
        if cta not in page.links:
            errors.append(f"{file.relative_to(ROOT)}: missing lead CTA {cta}")
        if page.prohibited:
            errors.append(f"{file.relative_to(ROOT)}: {', '.join(page.prohibited)}")

    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print(f"OK: shared style and lead CTA on {checked} public content pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
