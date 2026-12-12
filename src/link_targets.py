#!/usr/bin/env python3
"""Print unique external links for lychee, optionally limited to new URLs in a PR."""

import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("README.md", "CONTRIBUTING.md", "data/README.md", "src/README.md",
           "docs", "_includes", "_layouts", "data/grants.json", "data/grants_live_master.json")


def urls(revision):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True)

    paths = git("ls-tree", "-r", "--name-only", revision, "--", *SOURCES).splitlines()
    links = set()
    for path in paths:
        content = git("show", f"{revision}:{path}")
        if path.endswith(".json"):
            for grant in json.loads(content)["grants"]:
                links.add(grant["url"])
                links.update(grant.get("sources", []))
        else:
            links.update(re.findall(r'(?:\]\(|href=")(https?://[^\s")]+)', content))
    # The local build check owns the project URLs, including paths added in this PR.
    return {url for url in links if not url.startswith(("https://yueyuel.github.io/awesome-grants/", "http://127.0.0.1:"))
            and re.fullmatch(r'https?://[^\s<>{}"]+', url)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="Compare with this git revision")
    options = parser.parse_args()
    targets = urls("HEAD")
    if options.base:
        targets -= urls(options.base)
    for target in sorted(targets):
        print(target)
