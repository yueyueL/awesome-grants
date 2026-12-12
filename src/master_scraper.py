#!/usr/bin/env python3
"""Build the live snapshot and source report together, separately from curated grants."""

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

if __package__:
    from .foundation_scrapers import FOUNDATION_SOURCES
    from .live_scrapers import PUBLIC_SOURCES
else:
    from foundation_scrapers import FOUNDATION_SOURCES
    from live_scrapers import PUBLIC_SOURCES

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "data" / "grants_live_master.json"
RUN_REPORT_PATH = ROOT / "data" / "last_run_report.json"


def write_json(path, data):
    """A cancelled job must never leave a partially written JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as temp:
        temp.write(content)
    temp_path = Path(temp.name)
    temp_path.chmod(0o644)
    temp_path.replace(path)


class MasterGrantScraper:
    def __init__(self, sources=PUBLIC_SOURCES + FOUNDATION_SOURCES):
        self.sources = sources

    def scrape_all(self, max_per_source=50):
        self.all_grants = []
        self.results = {}
        urls, titles = set(), set()
        for index, source in enumerate(self.sources):
            if index:
                time.sleep(2)
            name = source.name
            try:
                grants = source().scrape(max_grants=max_per_source)
            except Exception as error:
                # Report the failing feed separately from legitimate empty calls.
                message = f"{type(error).__name__}: {error}"
                self.results[name] = {"status": "error", "count": 0, "error": message}
                print(f"{name}: {message}", file=sys.stderr)
                continue

            count = 0
            for grant in grants:
                # Prefer the posted Grants.gov listing to an undated NSF duplicate.
                # A colon before an acronym often differs across the two feeds.
                url = grant["url"].rstrip("/")
                title = re.sub(r"[^\w]+", " ", grant["name"].casefold()).strip()
                if url in urls or title in titles:
                    continue
                urls.add(url)
                titles.add(title)
                self.all_grants.append(grant)
                count += 1

            status = "success" if count else "empty"
            self.results[name] = {"status": status, "count": count, "error": None}
            print(f"{name}: {status}, {count} distinct listings")

        self.scraped_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        return self.all_grants

    def metadata(self):
        data = {
            "scraped_at": self.scraped_at,
            "total_grants": len(self.all_grants),
            "grants_by_source": {name: info["count"] for name, info in self.results.items()},
        }
        for key, status in (("successful", "success"), ("failed", "error"), ("empty", "empty")):
            data[key + "_sources"] = [
                name for name, info in self.results.items() if info["status"] == status
            ]
        return data

    def report(self):
        meta = self.metadata()
        return {
            "scraped_at": self.scraped_at,
            "total_grants": len(self.all_grants),
            "successful_sources": len(meta["successful_sources"]),
            "failed_sources": len(meta["failed_sources"]),
            "empty_sources": len(meta["empty_sources"]),
            "sources": self.results,
        }

    def publish(self, output, report):
        """Keep the last published snapshot and its report in sync on feed failure."""
        metadata = self.metadata()
        if output.resolve() == report.resolve():
            raise ValueError("Choose different snapshot and report paths")
        previous = set()
        if output.exists():
            old = json.loads(output.read_text(encoding="utf-8"))
            previous = set(old["collection_info"]["successful_sources"])

        # A foundation can legitimately have no open rounds. Empty public feeds
        # usually mean the upstream format changed or a request was blocked.
        missing = previous.intersection(metadata["failed_sources"])
        missing.update({s.name for s in PUBLIC_SOURCES}.intersection(metadata["empty_sources"]))
        if missing or not self.all_grants:
            print("Refresh incomplete. Previous files unchanged.", file=sys.stderr)
            print(json.dumps(self.report(), indent=2), file=sys.stderr)
            return False

        write_json(output, {"collection_info": metadata, "grants": self.all_grants})
        write_json(report, self.report())
        return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--report", type=Path, help="Defaults to last_run_report.json beside output")
    parser.add_argument("--max-per-source", type=int, default=50)
    args = parser.parse_args(argv)
    if args.max_per_source <= 0:
        parser.error("--max-per-source must be positive")

    collector = MasterGrantScraper()
    collector.scrape_all(args.max_per_source)
    report = args.report or args.output.with_name(RUN_REPORT_PATH.name)
    if not collector.publish(args.output, report):
        return 1
    print(f"Published {len(collector.all_grants)} listings to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
