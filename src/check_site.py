#!/usr/bin/env python3
"""Crawl the local Pages build and validate internal links, fragments and directory presets."""

import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urljoin, urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "_site"


def check_site():
    errors, ids, links = [], {}, []
    grants = json.loads((SITE / "assets/data/grants.json").read_text())["grants"]
    origin = BeautifulSoup((SITE / "index.html").read_text(), "html.parser").find(
        "link", rel="canonical")["href"]
    prefix = urlsplit(origin).path
    pages = list(SITE.rglob("*.html"))
    for path in pages:
        relative = path.relative_to(SITE).as_posix()
        url = urljoin(origin, relative)
        doc = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        ids[path] = Counter(tag["id"] for tag in doc.select("[id]"))
        if not doc.title or len(doc.select("h1")) != 1:
            errors.append(f"{relative}: expected a page title and one h1")
        for anchor, count in ids[path].items():
            if count > 1:
                errors.append(f"{relative}: duplicate #{anchor}")
        for tag in doc.select("[href], [src]"):
            href = tag.get("href", tag.get("src"))
            if "{{" in href or "{%" in href or href.startswith(("javascript:", "file:")):
                errors.append(f"{relative}: invalid link {href!r}")
            links.append((relative, urljoin(url, href)))
        for tag in doc.select("[data-defaults]"):
            for key, value in parse_qsl(tag["data-defaults"]):
                if key != "past" and not any(value in g.get(key, []) for g in grants):
                    errors.append(f"{relative}: unknown preset {key}={value}")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for href in re.findall(r"\]\(([^)]+)\)", readme):
        if not urlsplit(href).scheme and not (ROOT / urlsplit(href).path).exists():
            errors.append(f"README.md: missing file {href}")
        if href.startswith(origin):
            links.append(("README.md", href))

    for source, href in links:
        parts = urlsplit(href)
        if parts.netloc != urlsplit(origin).netloc:
            continue
        if not parts.path.startswith(prefix):
            errors.append(f"{source}: outside project base URL {href}")
            continue
        target = SITE / unquote(parts.path[len(prefix):])
        if target.is_dir():
            target /= "index.html"
        if not target.is_file():
            errors.append(f"{source}: missing {href}")
        elif parts.fragment and target in ids and unquote(parts.fragment) not in ids[target]:
            errors.append(f"{source}: unknown fragment {href}")

    for src in (ROOT / "docs").rglob("*.md"):
        match = re.search(r"^permalink: (\S+)$", src.read_text(), re.M)
        if not match or (SITE / match[1].strip("/") / "index.html") not in ids:
            errors.append(f"{src.relative_to(ROOT)}: missing rendered page")
    if errors:
        print("\n".join(sorted(set(errors))), file=sys.stderr)
        return 1
    print(f"Checked local links, page headings, anchors and filter presets across {len(pages)} pages.")
    return 0


if __name__ == "__main__":
    sys.exit(check_site())
