#!/usr/bin/env python3
"""Check data/grants.json before it is merged.

Usage:
    python3 src/validate_data.py

The Search page builds its filters from the label values in this file, and
the By Organization page is generated from it, so typos or new spellings of
a label show up on the website as extra filter options. This script checks
that every curated grant:

- has the required fields filled in,
- links to an http(s) URL,
- only uses the label values listed in ALLOWED below,
- is not a duplicate of another entry (same name or same URL),

and that the copy the website serves (assets/data/grants.json) matches.
To add a new label value, add it to ALLOWED in the same pull request.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "grants.json"
SITE_COPY = ROOT / "assets" / "data" / "grants.json"

REQUIRED_TEXT = ("name", "organization", "url", "amount", "deadline", "description")

ALLOWED = {
    "audience": {
        "Students / PhD",
        "Postdocs / ECRs",
        "Faculty / PI",
        "OSS maintainers",
        "Indie builders / microgrants",
    },
    "region": {"Global", "US", "EU", "UK", "Asia-Pacific", "Other"},
    "type": {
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


def validate(data):
    errors = []
    grants = data.get("grants")
    if not isinstance(grants, list):
        return ["the file must contain a \"grants\" list"]

    if data.get("total_grants") != len(grants):
        errors.append(
            f"total_grants is {data.get('total_grants')} but the file has {len(grants)} grants"
        )

    first_seen = {}
    for number, grant in enumerate(grants, 1):
        where = f"grant #{number} ({grant.get('name', 'no name')!r})"

        for field in REQUIRED_TEXT:
            value = grant.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{where}: '{field}' is missing or empty")

        url = grant.get("url", "")
        if isinstance(url, str) and url and not url.startswith(("https://", "http://")):
            errors.append(f"{where}: 'url' must start with https://")

        for field, allowed in ALLOWED.items():
            values = grant.get(field)
            if not isinstance(values, list) or not values:
                errors.append(f"{where}: '{field}' must be a non-empty list")
                continue
            if len(values) != len(set(values)):
                errors.append(f"{where}: '{field}' lists the same value twice")
            for value in dict.fromkeys(values):
                if value not in allowed:
                    options = ", ".join(sorted(allowed))
                    errors.append(f"{where}: unknown {field} {value!r} (allowed: {options})")

        for key in ("name", "url"):
            value = grant.get(key)
            if not isinstance(value, str) or not value.strip():
                continue
            normalized = value.strip().rstrip("/").lower()
            if (key, normalized) in first_seen:
                errors.append(
                    f"{where}: same {key} as grant #{first_seen[(key, normalized)]}"
                )
            else:
                first_seen[(key, normalized)] = number

    return errors


def main():
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Could not read {DATA_FILE.relative_to(ROOT)}: {exc}")
        return 1

    errors = validate(data)

    try:
        site_copy = json.loads(SITE_COPY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"could not read {SITE_COPY.relative_to(ROOT)}: {exc}")
    else:
        if site_copy != data:
            errors.append(
                "assets/data/grants.json differs from data/grants.json; "
                "copy it over with: cp data/grants.json assets/data/grants.json"
            )

    if errors:
        print(f"Found {len(errors)} problem(s) in data/grants.json:")
        for error in errors:
            print(f"  - {error}")
        return 1

    print(f"data/grants.json looks good ({len(data['grants'])} grants).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
