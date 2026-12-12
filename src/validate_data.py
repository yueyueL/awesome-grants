#!/usr/bin/env python3
"""Validate the curated directory, scraper output, last-run report and published copies."""
import argparse
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "grants.json"
LIVE_FILE = ROOT / "data" / "grants_live_master.json"
REPORT = ROOT / "data" / "last_run_report.json"

REQUIRED_TEXT = ("name", "organization", "url", "amount", "deadline", "description",
                 "verified", "eligibility", "application")

ALLOWED = {
    "audience": {
        "Students / PhD",
        "Postdocs / ECRs",
        "Faculty / PI",
        "OSS maintainers",
        "Indie builders / microgrants",
    },
    "region": {"Global", "US", "EU", "UK", "Asia-Pacific", "Other", "Australia", "Canada",
               "Africa", "Latin America & Caribbean", "Middle East", "Europe"},
    "support": {"Cash", "In-kind", "Credits", "Investment", "Cryptocurrency"},
    "type": {
        "Industry PhD Fellowships",
        "Prizes & Awards",
        "Fellowships",
        "Research Project Grants",
        "OSS Grants",
        "Microgrants",
        "Travel & Conference Grants",
        "Compute Credits",
        "Startup Program",
    },
    "domains": {
        "Computer Science & AI",
        "Data & Math",
        "Engineering & Physical Sciences",
        "Environment & Earth",
        "Humanities & Arts",
        "Life Sciences & Biomedicine",
        "Open Tech / OSS / Internet",
        "Social Sciences & Policy",
    },
}


def valid_url(value):
    if not isinstance(value, str) or re.search(r'[\s<>"{}\\]', value):
        return False
    try:
        parts = urlsplit(value)
        return (parts.scheme == "https" and bool(parts.hostname) and "." in parts.hostname
                and not parts.username and not parts.password and parts.port in (None, 443)
                and not any(key.lower().startswith("utm_") or key.lower() == "ref"
                            for key, _ in parse_qsl(parts.query)))
    except ValueError:
        return False


def valid_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False


def valid_time(value):
    try:
        return isinstance(value, str) and datetime.fromisoformat(
            value.replace("Z", "+00:00")).tzinfo is not None
    except ValueError:
        return False


def normalized_url(value):
    parts = urlsplit(value)
    return (parts.netloc.lower().removeprefix("www."), parts.path.rstrip("/").lower(),
            tuple(sorted(parse_qsl(parts.query))), parts.fragment)


def validate(data, live=False):
    if not isinstance(data, dict) or not isinstance(data.get("grants"), list) or not data["grants"]:
        return ["expected a non-empty grants list"]
    errors = []
    grants = data["grants"]
    meta = data.get("collection_info") if live else data
    if not isinstance(meta, dict):
        return ["missing collection_info"]
    if type(meta.get("total_grants")) is not int or meta["total_grants"] != len(grants):
        errors.append(f"total_grants must be {len(grants)}")
    if not valid_time(meta.get("scraped_at" if live else "generated_at")):
        errors.append("expected an ISO timestamp with timezone")

    seen = {}
    for number, grant in enumerate(grants, 1):
        if not isinstance(grant, dict):
            errors.append(f"grant #{number} must be an object")
            continue
        where = f"#{number} {grant.get('name', '')!r}"
        required = ("name", "organization", "url", "source", "status") if live else REQUIRED_TEXT
        for field in required:
            value = grant.get(field)
            if not isinstance(value, str) or not value.strip() or value != value.strip():
                errors.append(f"{where}: missing or invalid {field}")

        urls = grant.get("sources", [])
        if not isinstance(urls, list):
            errors.append(f"{where}: sources must be a list")
            urls = []
        local = set()
        for url in [grant.get("url")] + urls:
            if not valid_url(url):
                errors.append(f"{where}: invalid HTTPS URL {url!r}")
            elif normalized_url(url) in local:
                errors.append(f"{where}: repeated source {url}")
            else:
                local.add(normalized_url(url))
        for field in ("name", "url"):
            val = grant.get(field)
            if not isinstance(val, str) or (field == "url" and not valid_url(val)):
                continue
            identity = normalized_url(val) if field == "url" else " ".join(val.casefold().split())
            key = (field, identity)
            if key in seen:
                errors.append(f"{where}: duplicate {field} of #{seen[key]}")
            seen[key] = number

        for field in (("deadline", "posted_date") if live else ("verified", "closes")):
            if field in grant and not valid_date(grant[field]):
                errors.append(f"{where}: invalid {field}, expected YYYY-MM-DD")
        if live:
            if not valid_time(grant.get("scraped_at")):
                errors.append(f"{where}: invalid collection time")
            if grant.get("status") not in ("open", "notice", "posted", "apply anytime"):
                errors.append(f"{where}: invalid feed status")
            continue

        if "closed_months" in grant:
            months = grant["closed_months"]
            if (not isinstance(months, list) or not months or
                    not all(type(m) is int and 1 <= m <= 12 for m in months) or
                    len(set(months)) != len(months)):
                errors.append(f"{where}: invalid closed_months")
        if "status" in grant and grant["status"] != "closed":
            errors.append(f"{where}: unknown status")
        if "closes" in grant and grant.get("status") == "closed":
            errors.append(f"{where}: remove closes from a closed round")
        if valid_date(grant.get("verified")):
            if date.fromisoformat(grant["verified"]) > datetime.now(timezone.utc).date():
                errors.append(f"{where}: verification in the future")
            if valid_date(grant.get("closes")) and grant["closes"] < grant["verified"]:
                errors.append(f"{where}: deadline predates verification")
        for field, allowed in ALLOWED.items():
            values = grant.get(field)
            if not isinstance(values, list) or not values or not all(isinstance(v, str) for v in values):
                errors.append(f"{where}: expected a non-empty string list for {field}")
            elif len(set(values)) != len(values) or not set(values) <= allowed:
                errors.append(f"{where}: duplicate or unknown {field} label in {values!r}")
    return errors


def validate_report(live, report):
    meta = live["collection_info"]
    if not isinstance(report, dict) or not isinstance(report.get("sources"), dict):
        return ["missing report sources"]
    sources = report["sources"]
    counts = Counter(g["source"] for g in live["grants"])
    if not set(counts) <= set(sources) or not all(isinstance(s, dict) for s in sources.values()):
        return ["unknown source or malformed source report"]
    errors = []
    if any(meta.get(k) != report.get(k) for k in ("scraped_at", "total_grants")):
        errors.append("report timestamp or total differs from snapshot")
    if meta.get("grants_by_source") != {s: counts[s] for s in sources}:
        errors.append("incorrect counts by source")
    for name, info in sources.items():
        if (info.get("count") != counts[name] or info.get("status") not in ("empty", "error", "success")
                or (info["status"] == "success") != bool(counts[name])):
            errors.append(f"inconsistent result for {name}")
    for state, field in (("success", "successful_sources"), ("error", "failed_sources"), ("empty", "empty_sources")):
        names = [s for s, info in sources.items() if info.get("status") == state]
        if names != meta.get(field) or len(names) != report.get(field):
            errors.append(f"inconsistent {field}")
    return errors


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_data():
    values = []
    for path in (DATA_FILE, LIVE_FILE, REPORT):
        try:
            values.append(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys))
        except (OSError, ValueError) as error:
            raise ValueError(f"{path}: {error}") from error
    curated, live, report = values
    errors = validate(curated) + validate(live, live=True)
    if not errors:
        errors = validate_report(live, report)
        if max(g["verified"] for g in curated["grants"]) > curated["generated_at"][:10]:
            errors.append("generated_at predates a verification")
    if errors:
        raise ValueError("\n".join(errors))
    return curated, live


def review_queue(grants, today):
    """Surface expiring cutoffs and older checks without guessing the next round."""
    for grant in grants:
        closes = grant.get("closes")
        if closes and date.fromisoformat(closes) <= today + timedelta(days=14):
            yield f"Cutoff {closes} · {grant['name']} · {grant['url']}"
        elif today - date.fromisoformat(grant["verified"]) >= timedelta(days=180):
            yield f"Last checked {grant['verified']} · {grant['name']} · {grant['url']}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", action="store_true", help="List cutoffs and older source checks")
    args = parser.parse_args()
    try:
        curated, live = read_data()
        for path in (DATA_FILE, LIVE_FILE):
            if (ROOT / "assets/data" / path.name).read_bytes() != path.read_bytes():
                raise ValueError(f"Site copy of {path.name} differs. Run src/enhanced_wiki_generator.py")
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"Validated {len(curated['grants'])} curated entries and {len(live['grants'])} notices.")
    if args.review:
        for item in sorted(review_queue(curated["grants"], datetime.now(timezone.utc).date())):
            print("- " + item)
    return 0


if __name__ == "__main__":
    sys.exit(main())
