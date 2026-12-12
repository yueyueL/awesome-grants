import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from src.link_targets import check_links, report


class ExternalChecks(unittest.TestCase):
    @patch("src.link_targets.subprocess.run")
    def test_http1_transport_and_failed_request(self, run):
        run.return_value = Mock(returncode=28, stdout="000")
        url = "https://example.org/round"
        self.assertEqual(check_links([url]), {url: "curl error 28"})
        self.assertIn("--http1.1", run.call_args.args[0])

    def test_http_errors_are_separate_from_access_restrictions(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "report.md"
            results = {"https://example.org/a": "200", "https://example.org/b": "403",
                       "https://example.org/c": "429"}
            self.assertFalse(report(results, path))
            self.assertIn("2 returned 403 or 429", path.read_text())
            results["https://example.org/missing"] = "404"
            self.assertTrue(report(results, path))
            self.assertIn("404 · <https://example.org/missing>", path.read_text())
