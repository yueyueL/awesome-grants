#!/usr/bin/env python3
"""List or check external URLs, optionally limited to new links in a PR."""

import argparse
import json
import re
import subprocess
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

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


# No usable HTTP response. These are distinct from missing URLs, DNS or TLS errors.
TRANSPORT = {"curl error 28", "curl error 92", "408"}
TRANSIENT = {"500", "502", "503", "504"}


def check_host(links):
    """Serialise requests to one sponsor. Some sites reset HTTP/2 streams."""
    for index, url in enumerate(links):
        if index:
            time.sleep(0.6)
        # If HTTP/1.1 times out, let curl negotiate a protocol on the second attempt.
        for protocol in (["--http1.1"], []):
            result = subprocess.run([
                "curl", *protocol, "--location", "--proto", "=http,https",
                "--globoff", "--silent", "--show-error", "--max-time", "15",
                "--connect-timeout", "10", "--max-redirs", "8",
                "--output", "/dev/null", "--write-out", "%{http_code}", url,
            ], capture_output=True, text=True)
            status = result.stdout if result.returncode == 0 else f"curl error {result.returncode}"
            if not protocol or status not in TRANSIENT | TRANSPORT:
                break
            time.sleep(1)
        yield url, status


def check_links(targets):
    hosts = defaultdict(list)
    for url in sorted(targets):
        hosts[urlsplit(url).hostname].append(url)
    # Run the longest queues first and avoid parallel requests to a single host.
    with ThreadPoolExecutor(max_workers=8) as pool:
        batches = sorted(hosts.values(), key=len, reverse=True)
        return dict(row for batch in pool.map(lambda links: list(check_host(links)), batches)
                    for row in batch)


def report(results, path, *, strict_transport=False):
    errors, blocked, interrupted = [], [], []
    for url, status in sorted(results.items()):
        if status in ("403", "429"):
            blocked.append(f"- {status} · <{url}>")
        elif status in TRANSPORT:
            interrupted.append(f"- {status} · <{url}>")
        elif not status.startswith("2"):
            errors.append(f"- {status} · <{url}>")
    lines = [f"Checked {len(results)} external URLs. {len(errors)} failed. "
             f"{len(interrupted)} timed out or had interrupted streams. {len(blocked)} returned 403 or 429 and need manual confirmation.", ""]
    if errors:
        lines += ["## Failed requests", "", *errors, ""]
    if interrupted:
        lines += ["## Transport warnings after retry, check manually", "", *interrupted, ""]
    if blocked:
        lines += ["## Automated access limited", "", *blocked, ""]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return bool(errors or (strict_transport and interrupted))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="Compare with this git revision")
    parser.add_argument("--check", type=Path, metavar="REPORT", help="Run curl and write a Markdown report")
    parser.add_argument("--strict-transport", action="store_true", help="Also fail on timeouts or HTTP/2 stream errors after retry")
    options = parser.parse_args()
    targets = urls("HEAD")
    if options.base:
        targets -= urls(options.base)
    if options.check:
        raise SystemExit(int(report(check_links(targets), options.check, strict_transport=options.strict_transport)))
    for target in sorted(targets):
        print(target)
