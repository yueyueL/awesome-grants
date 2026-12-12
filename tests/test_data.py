import json
import unittest
from datetime import date
from copy import deepcopy

from src.enhanced_wiki_generator import calendar, directory, link, outputs, readme
from src.validate_data import read_data, REPORT, review_queue, unique_keys, validate, validate_report, valid_url


class DirectoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.curated, cls.live = read_data()

    def setUp(self):
        self.row = deepcopy(self.curated["grants"][0])
        self.data = dict(self.curated, total_grants=1, grants=[self.row])

    def test_publication_matches_sources(self):
        for path, expected in outputs().items():
            self.assertEqual(path.read_bytes(), expected.encode("utf-8"), str(path))

    def test_refresh_preserves_readme_selections_and_links_to_full_directory(self):
        original = "Intro\n<!-- directory:start -->\nOld tables\n<!-- directory:end -->\nHandwritten picks"
        updated = readme(original, self.curated)
        self.assertTrue(updated.startswith("Intro\n"))
        self.assertTrue(updated.endswith("\nHandwritten picks"))
        self.assertIn(f"[All {len(self.curated['grants'])} programmes](data/directory.md)", updated)
        self.assertNotIn("Old tables", updated)
        self.assertEqual(readme(updated, self.curated), updated)

    def test_directory_lists_each_programme_once_even_with_multiple_types(self):
        self.row["type"] = ["Research Project Grants", "Fellowships"]
        rendered = directory(self.data)
        self.assertIn("## Research Project Grants", rendered)
        self.assertNotIn("## Fellowships", rendered)
        self.assertEqual(rendered.count(link(self.row)), 1)

    def test_reject_malformed_grants(self):
        for item in [None, [], 3, "unexpected", {"region": [{}], "name": None, "url": "https://["}]:
            self.assertTrue(validate(dict(self.data, grants=[item])))
        for content in [[], None, {}, {"grants": []}]:
            self.assertTrue(validate(content))

    def test_dates_and_requirements(self):
        for field, value in [("closes", "2027-02-29"), ("verified", "today"),
                             ("application", ""), ("eligibility", " "), ("sources", "url")]:
            self.assertTrue(validate(dict(self.data, grants=[dict(self.row, **{field: value})])))
        self.assertTrue(validate(dict(self.data, total_grants=2)))

    def test_unique_keys_and_normalized_duplicates(self):
        with self.assertRaises(ValueError):
            json.loads('{"deadline": "a", "deadline": "b"}', object_pairs_hook=unique_keys)
        other = dict(self.row, name=self.row["name"].upper(), url=self.row["url"].rstrip("/") + "/")
        errors = validate(dict(self.data, grants=[self.row, other], total_grants=2))
        self.assertEqual(len(errors), 2)

    def test_support_and_tags(self):
        for labels in ([], ["Money"], ["Cash", "Cash"], [["Cash"]], None):
            self.row["support"] = labels
            self.assertTrue(validate(self.data))

    def test_source_links(self):
        for url in ("http://example.org", "https://", "https://a b.org", "javascript:alert(1)",
                    "https://example.org:bad", "https://u@a.co", "https://a.co/?utm_source=a"):
            self.assertFalse(valid_url(url))
        self.assertTrue(valid_url("https://example.org/programme?year=2027"))

    def test_text_is_inert_and_calendar_respects_dates(self):
        self.row.update(name="<i>Test</i> | {{ site.url }} [a]", url="https://example.org/f(a)")
        value = link(self.row)
        for raw in ("<i>", "{{", "|", "[a]", "f(a)"):
            self.assertNotIn(raw, value)
        self.assertNotIn(value, calendar([{k: v for k, v in self.row.items() if k != "closes"}]))
        self.assertIn(value, calendar([dict(self.row, closes="2027-02-28")]))
        with self.assertRaises(ValueError):
            readme("missing markers", self.data)

    def test_review_queue(self):
        row = dict(self.row, verified="2026-12-10", closes="2026-12-26")
        today = date(2026, 12, 12)
        self.assertEqual(1, len(list(review_queue([row], today))))
        row["closes"] = "2026-12-27"
        self.assertFalse(list(review_queue([row], today)))
        row["verified"] = "2025-10-12"
        self.assertEqual(1, len(list(review_queue([row], today))))

    def test_report_consistency(self):
        report = json.loads(REPORT.read_text())
        self.assertEqual([], validate_report(self.live, report))
        next(iter(report["sources"].values()))["count"] += 1
        self.assertTrue(validate_report(self.live, report))
