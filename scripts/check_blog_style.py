#!/usr/bin/env python3
"""Check that published Oaklane Gym blog pages use the shared design."""
from html.parser import HTMLParser
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
CSS = ROOT / "assets" / "blog.css"
STYLE_URL = "/assets/blog.css?v=3"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.shared_styles = 0
        self.has_cta = False
        self.prohibited = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("rel", "").lower() == "stylesheet" and a.get("href") == STYLE_URL:
            self.shared_styles += 1
        elif tag == "link" and a.get("rel", "").lower() == "stylesheet" and not a.get("href", "").startswith("https://fonts.googleapis.com/"):
            self.prohibited.append("dodatkowy arkusz stylów")
        if tag == "style" or "style" in a:
            self.prohibited.append("własne style w HTML")
        if tag == "a" and a.get("href") == "/#form":
            self.has_cta = True


def main():
    pages = [ROOT / "blog" / "index.html", ROOT / "jak-dziala-franczyza-silowni-24-7" / "index.html"]
    pages += sorted((ROOT / "blog").glob("*/index.html"))
    errors = []
    css = CSS.read_text(encoding="utf-8")
    if ".article a.button:not(.button--secondary)" not in css:
        errors.append("brak wspólnej reguły kontrastu przycisku")
    for path in pages:
        p = Page()
        p.feed(path.read_text(encoding="utf-8"))
        if p.shared_styles != 1:
            errors.append(f"{path.relative_to(ROOT)}: wymagany dokładnie jeden wspólny arkusz {STYLE_URL}")
        if not p.has_cta:
            errors.append(f"{path.relative_to(ROOT)}: brak odnośnika do oryginalnego formularza")
        if p.prohibited:
            errors.append(f"{path.relative_to(ROOT)}: {', '.join(p.prohibited)}")
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print(f"OK: wspólny styl i formularz — {len(pages)} stron")
    return 0


if __name__ == "__main__":
    sys.exit(main())
