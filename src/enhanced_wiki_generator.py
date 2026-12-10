#!/usr/bin/env python3
"""
Wiki generator - builds the data-driven pages of the site.

Generated pages (do not edit them by hand; edit the data and re-run):
- docs/organizations/README.md   from data/grants.json (curated list)
- docs/reference/live-dashboard.md from data/grants_live_master.json (scraped)

All other pages under docs/ are hand-written.
"""

import json
import os
from datetime import datetime, date
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from collections import defaultdict

REPO_URL = 'https://github.com/yueyueL/awesome-grants'
ROOT = Path(__file__).resolve().parent.parent


class EnhancedWikiGenerator:
    """Generates the data-driven wiki pages from the grant datasets"""

    def __init__(self, data_dir: Path = ROOT / "data", docs_dir: Path = ROOT / "docs"):
        self.data_dir = data_dir
        self.docs_dir = docs_dir
        self.grants = []          # live scraped grants
        self.metadata = {}        # live scrape metadata
        self.curated = []         # curated grants (data/grants.json)

    def load_grants(self, filename: str = "grants_live_master.json"):
        """Load grants from scraped data"""
        data = self._load_json(filename, "Run: python3 src/master_scraper.py first")
        self.grants = data.get('grants', [])
        self.metadata = data.get('collection_info', {})

        print(f"✓ Loaded {len(self.grants)} live grants")
        print(f"  Scraped at: {self.metadata.get('scraped_at', 'Unknown')}")
        print(f"  Sources: {', '.join(self.metadata.get('successful_sources', []))}")

    def load_curated(self, filename: str = "grants.json"):
        """Load the hand-curated grant list"""
        data = self._load_json(filename, "The curated list lives in data/grants.json")
        self.curated = data.get('grants', [])
        print(f"✓ Loaded {len(self.curated)} curated grants")

    def _load_json(self, filename: str, hint: str) -> Dict[str, Any]:
        filepath = os.path.join(self.data_dir, filename)
        print(f"📖 Loading {filename}...")
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            raise SystemExit(f"❌ Data file not found: {filepath}\n{hint}")
        except json.JSONDecodeError as e:
            raise SystemExit(f"❌ Data file is not valid JSON ({filepath}): {e}\n{hint}")

    def generate_all(self):
        """Generate all data-driven pages"""
        print("\n🎨 Generating pages...\n")
        self.generate_by_organization()
        self.generate_live_dashboard()
        print("\n✨ Page generation complete!")

    def generate_by_organization(self):
        """Generate the curated grants grouped by funding organization (A-Z)"""
        by_org = defaultdict(list)
        for grant in self.curated:
            by_org[grant.get('organization') or 'Other'].append(grant)

        def sort_key(org: str) -> str:
            name = org[4:] if org.lower().startswith('the ') else org
            return name.lower()

        def letter_of(org: str) -> str:
            first = sort_key(org)[:1].upper()
            return first if first.isalpha() else '0–9'

        by_letter = defaultdict(list)
        for org in sorted(by_org, key=sort_key):
            by_letter[letter_of(org)].append(org)
        letters = sorted(by_letter, key=lambda l: (l != '0–9', l))

        content = self._front_matter(
            layout="default",
            title="Grants by Organization",
            nav_order=9,
            permalink="/docs/by-organization",
        )
        content += "# 🏛️ Browse by Organization\n\n"
        content += (
            f"All {len(self.curated)} curated grants, grouped by the "
            f"{len(by_org)} organizations that fund them (A–Z). "
            "Looking for something specific? [Search all grants]"
            "(../search/README.md) instead.\n"
            "{: .ag-section-intro }\n\n"
        )
        content += " · ".join(f"[{l}](#{self._letter_id(l)})" for l in letters) + "\n\n"
        content += (
            "{: .note }\n"
            "> Amounts and deadlines change. Always confirm the details on the "
            "funder's official page before applying.\n\n"
        )

        for letter in letters:
            # Header-ID syntax ({#id} on the heading line) works in kramdown and
            # is also understood by the lychee link checker, unlike a separate IAL line.
            content += f"## {letter} {{#{self._letter_id(letter)}}}\n\n"
            for org in by_letter[letter]:
                content += f"### {org}\n\n"
                for grant in sorted(by_org[org], key=lambda g: g.get('name', '').lower()):
                    content += self._format_curated_entry(grant)
                content += "\n"

        content += (
            "---\n\n"
            "This page is generated from [`data/grants.json`]"
            f"({REPO_URL}/blob/main/data/grants.json) by "
            "`src/enhanced_wiki_generator.py`. To add or fix a grant, edit the "
            f"data file or [suggest a grant]({REPO_URL}/issues/new/choose).\n"
        )

        self._write_file(os.path.join("organizations", "README.md"), content)
        print("  ✓ Generated organizations/README.md")

    def generate_live_dashboard(self):
        """Generate live grants dashboard"""
        active_grants, expired_grants = self._split_expired(self.grants)

        content = self._front_matter(
            layout="default",
            title="Live Dashboard",
            nav_order=6,
            parent="Resources",
            permalink="/docs/live-dashboard",
        )
        content += f"""# Live Grants Dashboard

Recently posted opportunities, collected automatically from public feeds (NSF, Grants.gov and others).
{{: .ag-section-intro }}

{{: .warning }}
> These entries are scraped automatically and are **not reviewed** like the rest of this site. Many are US federal notices aimed at organizations rather than individuals. Check eligibility and deadlines on the official page.

## Overview

- **Open opportunities listed**: {len(active_grants)}
- **Data collected**: {self._get_freshness_indicator()}
- **Sources that returned data**: {len(self.metadata.get('successful_sources', []))}

## Data Sources

"""

        # Show sources with counts
        for source in self.metadata.get('successful_sources', []):
            count = self.metadata.get('grants_by_source', {}).get(source, 0)
            content += f"- ✅ **{source}**: {count} grants\n"

        if self.metadata.get('failed_sources'):
            content += "\n**Sources that returned no data** (their scrapers may need updating):\n"
            for source in self.metadata.get('failed_sources', []):
                content += f"- ⚙️ {source}\n"

        content += "\n## Latest Opportunities\n\n"

        # Group by source for display
        by_source = defaultdict(list)
        for grant in active_grants:
            source = grant.get('source', 'Unknown')
            by_source[source].append(grant)

        for source in sorted(by_source.keys()):
            grants = by_source[source]
            content += f"### From {source}\n\n"
            content += f"**{len(grants)} opportunities**\n\n"

            for grant in grants:
                content += self._format_grant_entry(grant, show_source=False)

            content += "\n"

        content += self._closed_note(expired_grants)

        content += """
---

## How this page is updated

A scheduled GitHub Action runs the scrapers weekly and opens a pull request with the new data. To refresh it yourself:

```bash
pip install -r requirements.txt
python3 src/master_scraper.py
python3 src/enhanced_wiki_generator.py
```
"""

        self._write_file(os.path.join("reference", "live-dashboard.md"), content)
        print("  ✓ Generated reference/live-dashboard.md")

    def _front_matter(self, **fields) -> str:
        """Build a Jekyll front matter block from ordered keyword fields."""
        lines = ["---"]
        for key, value in fields.items():
            lines.append(f"{key}: {value}")
        lines.append("---")
        return "\n".join(lines) + "\n\n"

    def _letter_id(self, letter: str) -> str:
        return 'num' if letter == '0–9' else f"letter-{letter.lower()}"

    def _format_curated_entry(self, grant: Dict[str, Any]) -> str:
        """One-line entry for a curated grant"""
        entry = f"- **[{grant.get('name', 'Unknown')}]({grant.get('url', '#')})**"
        details = []
        if grant.get('amount'):
            details.append(grant['amount'])
        if grant.get('deadline'):
            details.append(f"Deadline: {grant['deadline']}")
        if grant.get('audience'):
            details.append("For: " + ", ".join(grant['audience']))
        if details:
            entry += " — " + " · ".join(details)
        return entry + "\n"

    def _parse_deadline(self, deadline: Any) -> Optional[date]:
        """Parse a deadline string; return None when unparseable."""
        if not deadline or not isinstance(deadline, str):
            return None
        for fmt in ('%m/%d/%Y', '%Y-%m-%d'):
            try:
                return datetime.strptime(deadline.strip(), fmt).date()
            except ValueError:
                continue
        return None

    def _split_expired(self, grants: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Split grants into (active, expired) using parseable deadlines.

        Grants with unparseable or missing deadlines pass through as active.
        """
        today = date.today()
        active, expired = [], []
        for grant in grants:
            parsed = self._parse_deadline(grant.get('deadline'))
            if parsed is not None and parsed < today:
                expired.append(grant)
            else:
                active.append(grant)
        return active, expired

    def _closed_note(self, expired: List[Dict[str, Any]]) -> str:
        """Render a collapsed note listing recently closed (expired) grants."""
        if not expired:
            return ""
        note = "<details markdown=\"1\">\n"
        note += f"<summary>Recently closed ({len(expired)})</summary>\n\n"
        note += "These opportunities have deadlines in the past and are excluded from the main listing:\n\n"
        for grant in sorted(expired, key=lambda x: x.get('name', '')):
            note += self._format_grant_entry(grant)
        note += "</details>\n\n"
        return note

    def _format_grant_entry(self, grant: Dict[str, Any], show_source: bool = True) -> str:
        """Format a grant entry for display"""
        entry = f"#### [{grant.get('name', 'Unknown')}]({grant.get('url', '#')})\n\n"

        if grant.get('organization'):
            entry += f"- **Organization**: {grant['organization']}\n"

        if grant.get('amount'):
            entry += f"- **Amount**: {grant['amount']}\n"

        if grant.get('deadline'):
            entry += f"- **Deadline**: {grant['deadline']}\n"

        if grant.get('description'):
            desc = grant['description'][:200] + ('...' if len(grant['description']) > 200 else '')
            entry += f"- **Description**: {desc}\n"

        if show_source and grant.get('source'):
            entry += f"- **Source**: {grant['source']}\n"

        if grant.get('scraped_at'):
            entry += f"- **Collected**: {self._format_date(grant['scraped_at'])}\n"

        entry += "\n"
        return entry

    def _format_date(self, date_str: str) -> str:
        """Format ISO date to readable format"""
        if not date_str:
            return "Unknown"

        try:
            dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            return dt.strftime("%B %d, %Y at %H:%M UTC")
        except Exception as e:
            print(f"  ⚠️ Could not parse date '{date_str}': {e}")
            return date_str

    def _get_freshness_indicator(self) -> str:
        """Report the actual collection date, warning when data is stale."""
        scraped_at = self.metadata.get('scraped_at', '')
        if not scraped_at:
            return "Unknown"

        formatted = self._format_date(scraped_at)
        try:
            dt = datetime.fromisoformat(scraped_at.replace('Z', '+00:00'))
            now = datetime.now(dt.tzinfo)
            delta = now - dt
            if delta.days > 30:
                return (
                    f"{formatted} — ⚠️ this data is {delta.days} days old; "
                    "run `python3 src/master_scraper.py` to refresh"
                )
        except Exception as e:
            print(f"  ⚠️ Could not compute data age from '{scraped_at}': {e}")
        return formatted

    def _write_file(self, relpath: str, content: str):
        """Write content to a path relative to the docs directory."""
        filepath = os.path.join(self.docs_dir, relpath)
        dirname = os.path.dirname(filepath)
        if dirname:
            os.makedirs(dirname, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)


def main():
    """Main function"""
    print("\n" + "=" * 60)
    print(" " * 20 + "WIKI GENERATOR")
    print("=" * 60 + "\n")

    generator = EnhancedWikiGenerator()
    generator.load_curated("grants.json")
    generator.load_grants("grants_live_master.json")
    generator.generate_all()

    print("\n✅ Pages generated in docs/ (organizations/README.md, reference/live-dashboard.md)")


if __name__ == "__main__":
    main()
