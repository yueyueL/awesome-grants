"""Small, offline samples of the public feed formats."""

import contextlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import Mock, patch

import requests

from src.foundation_scrapers import FAPESPScraper, NLnetScraper, WellcomeTrustScraper
from src.live_scrapers import GrantsGovScraper, NSFScraper, UKRIScraper
from src.master_scraper import MasterGrantScraper, main


def feed(scraper, content):
    scraper.session = Mock()
    scraper.session.get.return_value.content = content.encode()
    return scraper


def response(*items):
    result = Mock()
    result.json.return_value = {"errorcode": 0, "data": {"oppHits": list(items)}}
    return result


def opportunity(number=123, **kwargs):
    return {
        "id": str(number), "title": f"Science &amp; engineering {number}",
        "agencyName": "Foundation", "oppStatus": "posted", "openDate": "12/01/2026",
        "closeDate": "01/02/2027", **kwargs,
    }


@patch("src.live_scrapers.today", return_value=date(2026, 12, 12))
class GovernmentTests(unittest.TestCase):
    def test_grants_gov_filters_before_counting(self, today):
        scraper = GrantsGovScraper()
        scraper.session = Mock()
        scraper.session.post.side_effect = [
            response(
                opportunity(1, oppStatus="forecasted"), opportunity(2, closeDate="12/11/2026"),
                opportunity(3, closeDate="12/12/2026"), opportunity("bad-id"), opportunity(4),
            ),
            response(opportunity(4), opportunity(5, closeDate="12/01/2076")),
        ]
        results = scraper.scrape(10)
        self.assertEqual([r["url"].split("/")[-1] for r in results], ["3", "4", "5"])
        self.assertEqual(results[0]["name"], "Science & engineering 3")
        self.assertEqual(results[0]["deadline"], "2026-12-12")
        self.assertEqual(results[1]["deadline"], "2027-01-02")
        self.assertNotIn("deadline", results[2])
        self.assertNotIn("amount", results[1])
        searches = [call.kwargs["json"] for call in scraper.session.post.call_args_list]
        self.assertEqual([query["rows"] for query in searches], [6, 4])
        self.assertEqual(searches[1]["agencies"], "HHS-NIH11")
        self.assertTrue(all(q["oppStatuses"] == "posted" for q in searches))

    def test_api_failure_cannot_be_mistaken_for_empty_results(self, today):
        scraper = GrantsGovScraper()
        scraper.session = Mock()
        scraper.session.post.return_value.json.return_value = {"errorcode": 1}
        with self.assertRaises(ValueError):
            scraper.scrape()

    def test_one_record_limit_does_not_issue_second_request(self, today):
        scraper = GrantsGovScraper()
        scraper.session = Mock()
        scraper.session.post.return_value = response(opportunity(), opportunity(2))
        self.assertEqual(len(scraper.scrape(1)), 1)
        scraper.session.post.assert_called_once()

    def test_rss_notice_requires_title_and_funder_link(self, today):
        rss = """
        <rss><channel><item><title>Unlinked</title></item>
        <item><title>Research</title><link>https://www.nsf.gov/funding/science</link>
        <description>A summary.A summary.</description>
        <pubDate>Fri, 04 Dec 2026 13:21:42 -0500</pubDate></item>
        </channel></rss>"""
        record, = feed(NSFScraper(), rss).scrape()
        self.assertEqual(record["posted_date"], "2026-12-04")
        self.assertEqual(record["status"], "notice")
        self.assertEqual(record["description"], "A summary.")
        for bad_link in ("javascript:alert(1)", "//elsewhere.org/science", "https://www.nsf.gov@evil.org/funding"):
            with self.subTest(url=bad_link), self.assertRaises(ValueError):
                feed(NSFScraper(), rss.replace("https://www.nsf.gov/funding/science", bad_link)).scrape()

    def test_ukri_does_not_use_total_budget_as_an_individual_award(self, today):
        item = """
        <div class="type-opportunity">
        <h3 class="entry-title"><a href="/opportunity/example/">Climate</a></h3>
        <dl class="entry-meta"><dt>Opportunity status:</dt><dd>Open</dd>
        <dt>Total fund:</dt><dd>£25 million</dd>
        <dt>Closing date:</dt><dd><time datetime="2027-01-15T15:00:00">15 January 2027 3pm UK time</time></dd>
        </dl></div>"""
        record, = feed(UKRIScraper(), "<main>" + item + item.replace("Open", "Closed") + "</main>").scrape()
        self.assertNotIn("amount", record)
        self.assertEqual(record["deadline"], "2027-01-15")
        self.assertEqual(record["url"], "https://www.ukri.org/opportunity/example/")

    def test_http_errors_propagate_to_run_report(self, today):
        scraper = feed(UKRIScraper(), "")
        scraper.session.get.return_value.raise_for_status.side_effect = requests.HTTPError("403")
        with self.assertRaises(requests.HTTPError):
            scraper.scrape()


@patch("src.live_scrapers.today", return_value=date(2026, 12, 12))
class FoundationTests(unittest.TestCase):
    def test_nlnet_requires_active_form_and_date(self, today):
        html = """
        <div id="maincolumn"><h2>Next deadline: January 3<sup>rd</sup> 2027 12:00 CET</h2>
        <form><select id="call"><option value="">Choose</option>
        <option value="A">Open source</option></select></form></div>"""
        record, = feed(NLnetScraper(), html).scrape()
        self.assertEqual(record["deadline"], "2027-01-03")
        self.assertIn("12:00 CET", record["deadline_note"])
        self.assertNotIn("amount", record)
        self.assertEqual(feed(NLnetScraper(), '<div id="maincolumn">Closed</div>').scrape(), [])
        with self.assertRaises(ValueError):
            feed(NLnetScraper(), html.replace("January", "Unknown")).scrape()

    def test_wellcome_closed_schemes_are_omitted(self, today):
        card = """
        <article><h3><a href="/research-funding/schemes/award">Award</a></h3>
        <div class="c-text-card__status">Apply anytime</div>
        <h4>Funding amount:</h4><p>Up to £10,000</p></article>"""
        closed = card.replace("Apply anytime", "Closed to applications").replace("/award", "/expired")
        record, = feed(WellcomeTrustScraper(), '<div id="results">' + card + closed + "</div>").scrape()
        self.assertEqual(record["amount"], "Up to £10,000")
        self.assertEqual(record["status"], "apply anytime")

    def test_fapesp_only_uses_dated_listings_and_retains_stage(self, today):
        page = """<main><div><div class="accordion-header">Open Calls (All)</div>
        <h3><a href="/10">Seed funding</a></h3>Deadline for pre-proposal submission: Feb 3, 2027<br>
        <h3><a href="/11">Partnership</a></h3>Deadline: end March, 2027<br>
        <h3><a href="/12">Closed</a></h3>Deadline: December 11, 2026<br>
        </div></main>"""
        record, = feed(FAPESPScraper(), page).scrape()
        self.assertEqual(record["deadline"], "2027-02-03")
        self.assertIn("pre-proposal", record["description"])


def stub(name, records):
    scraper = Mock()
    scraper.name = name
    if isinstance(records, Exception):
        scraper.return_value.scrape.side_effect = records
    else:
        scraper.return_value.scrape.return_value = records
    return scraper


@patch("src.master_scraper.time.sleep")
class PublicationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name) / "snapshot.json"
        self.report = self.output.with_name("report.json")
        self.first = {"name": "Engineering (E)", "url": "https://example.org/1", "source": "A"}

    def test_report_counts_unique_published_records_and_distinguishes_errors(self, sleep):
        collector = MasterGrantScraper([
            stub("A", [self.first]),
            stub("B", [dict(self.first, name="Engineering: (E)", url="https://example.org/2")]),
            stub("C", requests.Timeout("timed out")),
        ])
        with contextlib.redirect_stderr(io.StringIO()):
            collector.scrape_all()
        self.assertTrue(collector.publish(self.output, self.report))
        report = json.loads(self.report.read_text())
        metadata = json.loads(self.output.read_text())["collection_info"]
        self.assertEqual(metadata["total_grants"], 1)
        self.assertEqual(metadata["grants_by_source"], {"A": 1, "B": 0, "C": 0})
        self.assertEqual(report["scraped_at"], metadata["scraped_at"])
        self.assertEqual(report["sources"]["B"]["status"], "empty")
        self.assertEqual(report["sources"]["C"]["status"], "error")
        self.assertIn("timed out", report["sources"]["C"]["error"])

    def test_failed_or_empty_refresh_preserves_snapshot_and_report(self, sleep):
        initial = MasterGrantScraper([stub("A", [self.first])])
        initial.scrape_all()
        initial.publish(self.output, self.report)
        snapshot = self.output.read_bytes()
        report = self.report.read_bytes()
        for sources in ([], [stub("A", ValueError("bad feed")), stub("B", [self.first])],
                        [stub("A", [self.first]), stub("Grants.gov API", [])]):
            collector = MasterGrantScraper(sources)
            with contextlib.redirect_stderr(io.StringIO()):
                collector.scrape_all()
                self.assertFalse(collector.publish(self.output, self.report))
            self.assertEqual(snapshot, self.output.read_bytes())
            self.assertEqual(report, self.report.read_bytes())

    def test_nonpositive_limit_is_rejected_before_network_requests(self, sleep):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(["--max-per-source", "0"])
