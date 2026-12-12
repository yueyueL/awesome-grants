#!/usr/bin/env python3
"""Collect public research notices. Run directly to preview JSON on stdout."""

import html
import json
import re
import textwrap
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

USER_AGENT = "awesome-grants-bot/1.0 (+https://github.com/yueyueL/awesome-grants)"


def today():
    return datetime.now(timezone.utc).date()


def clean(value):
    return " ".join(html.unescape(value or "").split())


def text(element):
    return clean(element.get_text(" ", strip=True)) if element else ""


def parse_date(value, *formats):
    """Only publish dates when the source specifies a complete calendar day."""
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"Unrecognised date: {value!r}")


class GrantScraper:
    """Sources provide a stable name, a listing URL and a records() iterator."""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        # The only POST is the read-only Grants.gov search.
        retries = Retry(
            total=2, backoff_factor=1, allowed_methods={"GET", "POST"},
            status_forcelist=(429, 500, 502, 503, 504),
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retries))

    def page(self):
        response = self.session.get(self.url, timeout=25)
        response.raise_for_status()
        return BeautifulSoup(response.content, "html.parser")

    def record(self, name, organization, href, status, **details):
        """Reject external links, including protocol-relative URLs and userinfo."""
        if not name or not organization or not href:
            raise ValueError(f"Missing title, organization or link in {self.name}")
        url = urljoin(self.url, href.strip())
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.netloc != self.host
                or parsed.path in ("", "/") or re.search(r'[\s<>"\\]', url)):
            raise ValueError(f"Unexpected {self.name} link: {url!r}")
        if details.get("description"):
            details["description"] = textwrap.shorten(details["description"], 380, placeholder="…")
        return {
            "name": name, "organization": organization, "url": url,
            "source": self.name, "status": status,
            "scraped_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **{key: value for key, value in details.items() if value},
        }

    def scrape(self, max_grants=50):
        if max_grants < 1:
            raise ValueError("max_grants must be positive")
        results = []
        seen = set()
        for grant in self.records(max_grants):
            if grant.get("deadline") and grant["deadline"] < today().isoformat():
                continue
            key = grant["url"].rstrip("/")
            if key not in seen:
                seen.add(key)
                results.append(grant)
                if len(results) == max_grants:
                    break
        return results


class GrantsGovScraper(GrantScraper):
    """Search posted US research opportunities, including a dedicated NIH query."""

    name = "Grants.gov API"
    host = "www.grants.gov"
    # https://www.grants.gov/api/common/search2
    url = "https://api.grants.gov/v1/api/search2"

    def records(self, limit):
        research = max(1, round(limit * 0.6))
        queries = [
            (research, {"fundingCategories": "ST"}),
            (limit - research, {"agencies": "HHS-NIH11"}),
        ]
        for rows, filters in queries:
            if not rows:
                continue
            response = self.session.post(self.url, timeout=25, json={
                "oppStatuses": "posted", "sortBy": "openDate|desc",
                "rows": rows, "startRecordNum": 0, **filters,
            })
            response.raise_for_status()
            body = response.json()
            data = body.get("data") or {}
            if (body.get("errorcode") != 0 or data.get("errorMsgs")
                    or not isinstance(data.get("oppHits"), list)):
                raise ValueError("Grants.gov search failed or returned an unexpected response")
            for item in data["oppHits"]:
                if item.get("oppStatus") != "posted":
                    continue
                grant = self._parse_opportunity(item)
                if grant:
                    yield grant

    def _parse_opportunity(self, item):
        opportunity_id = str(item.get("id", ""))
        if not re.fullmatch(r"[0-9]+", opportunity_id) or not clean(item.get("title")):
            return None
        posted = parse_date(item["openDate"], "%m/%d/%Y") if item.get("openDate") else None
        closes = parse_date(item["closeDate"], "%m/%d/%Y") if item.get("closeDate") else None
        # Some ongoing calls have a placeholder 50 years in the future.
        if closes and int(closes[:4]) > today().year + 10:
            closes = None
        # search2 returns neither a description nor a per-award amount.
        return self.record(
            clean(item["title"]), clean(item.get("agency") or item.get("agencyName")),
            f"https://www.grants.gov/search-results-detail/{opportunity_id}", "posted",
            opportunity_number=clean(item.get("number")), posted_date=posted, deadline=closes,
            agency_code=item.get("agencyCode"), category=item.get("cfdaList") or item.get("alnist"),
        )


class NSFScraper(GrantScraper):
    """The NSF feed publishes programme updates, including undated notices."""

    name = "NSF RSS Feed"
    host = "www.nsf.gov"
    url = "https://www.nsf.gov/rss/rss_www_funding.xml"

    def records(self, limit):
        response = self.session.get(self.url, timeout=25)
        response.raise_for_status()
        root = ET.fromstring(response.content)
        if root.find("channel") is None:
            raise ValueError("Missing NSF RSS channel")
        for item in root.findall("./channel/item"):
            title = clean(item.findtext("title"))
            link = clean(item.findtext("link"))
            if not title or not link:
                continue
            published = item.findtext("pubDate")
            summary = clean(item.findtext("description"))
            # Some feed items repeat their entire synopsis twice without a space.
            if summary and summary[:len(summary) // 2] * 2 == summary:
                summary = summary[:len(summary) // 2]
            yield self.record(
                title, "National Science Foundation", link, "notice",
                posted_date=parsedate_to_datetime(published).date().isoformat() if published else None,
                description=summary,
            )


class UKRIScraper(GrantScraper):
    """Read the newest listings from the UKRI funding finder."""

    name = "UKRI"
    host = "www.ukri.org"
    url = "https://www.ukri.org/opportunity/?filter_status%5B%5D=open"

    def records(self, limit):
        rows = self.page().select("main .type-opportunity")
        if not rows:
            raise ValueError("No UKRI opportunity rows found")
        for row in rows:
            fields = {
                text(dt).rstrip(":"): dt.find_next_sibling("dd")
                for dt in row.select(".entry-meta dt")
            }
            if text(fields.get("Opportunity status")) != "Open":
                continue
            link = row.select_one(".entry-title a[href]")
            closing = fields.get("Closing date")
            stamp = closing.select_one("time[datetime]") if closing else None
            # The total fund is the budget across all recipients.
            amount = text(fields.get("Award range"))
            maximum = text(fields.get("Maximum award"))
            if not amount and maximum:
                amount = f"Up to {maximum}"
            funders = text(fields.get("Funders")).replace(" ,", ",")
            if not funders or len(funders) > 120:
                funders = "UK Research and Innovation"
            yield self.record(
                text(link), funders,
                link["href"], "open", description=text(row.select_one(".entry-content")),
                deadline=parse_date(stamp["datetime"][:10], "%Y-%m-%d") if stamp else None,
                deadline_note=text(closing), amount=amount,
            )


PUBLIC_SOURCES = (GrantsGovScraper, NSFScraper, UKRIScraper)


def preview(sources):
    grants = [record for source in sources for record in source().scrape()]
    print(json.dumps({"total_grants": len(grants), "grants": grants}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    preview(PUBLIC_SOURCES)
