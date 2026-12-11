"""Tests for basic Crossref DOI metadata verification."""

import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from services.crossref_service import verify_paper_with_crossref


class CrossrefVerificationTests(unittest.TestCase):
    def setUp(self):
        self.paper = {
            "doi": "https://doi.org/10.1234/example",
            "title": "A study of clinical decision support",
            "publication_year": 2024,
            "authorships": [
                {"author": {"display_name": "Ada Researcher"}},
            ],
        }
        self.message = {
            "DOI": "10.1234/example",
            "title": ["A study of clinical decision support"],
            "author": [{"given": "Ada", "family": "Researcher"}],
            "published-print": {"date-parts": [[2024, 5, 1]]},
        }

    def test_matching_doi_title_author_and_year_are_verified(self):
        response = Mock(status_code=200)
        response.json.return_value = {"message": self.message}
        with patch("services.crossref_service.requests.get", return_value=response):
            verification = verify_paper_with_crossref(self.paper)

        self.assertEqual(verification["status"], "Verified")
        self.assertIn("first author", verification["details"])

    def test_metadata_mismatch_is_reported(self):
        response = Mock(status_code=200)
        response.json.return_value = {
            "message": {**self.message, "title": ["Different title"]}
        }
        with patch("services.crossref_service.requests.get", return_value=response):
            verification = verify_paper_with_crossref(self.paper)

        self.assertEqual(verification["status"], "Mismatch")
        self.assertIn("title", verification["details"])

    def test_unicode_author_names_are_compared_without_crashing(self):
        response = Mock(status_code=200)
        response.json.return_value = {
            "message": {
                **self.message,
                "author": [{"family": "Иванов"}],
            }
        }
        paper = {
            **self.paper,
            "authorships": [
                {"author": {"display_name": "Алексей Иванов"}},
            ],
        }
        with patch("services.crossref_service.requests.get", return_value=response):
            verification = verify_paper_with_crossref(paper)

        self.assertEqual(verification["status"], "Verified")
        self.assertIn("first author", verification["details"])

    def test_missing_doi_is_not_treated_as_fake(self):
        with patch("services.crossref_service.requests.get") as mock_get:
            verification = verify_paper_with_crossref({"title": "No DOI"})

        self.assertEqual(verification["status"], "Unable to Verify")
        self.assertIn("does not mean", verification["details"])
        mock_get.assert_not_called()

    def test_empty_crossref_record_is_unable_to_verify(self):
        response = Mock(status_code=200)
        response.json.return_value = {"message": {}}
        with patch("services.crossref_service.requests.get", return_value=response):
            verification = verify_paper_with_crossref(self.paper)

        self.assertEqual(verification["status"], "Unable to Verify")
        self.assertIn("no comparable", verification["details"])

    def test_crossref_network_failure_is_unable_to_verify(self):
        import requests

        with patch(
            "services.crossref_service.requests.get",
            side_effect=requests.Timeout,
        ):
            verification = verify_paper_with_crossref(self.paper)

        self.assertEqual(verification["status"], "Unable to Verify")


if __name__ == "__main__":
    unittest.main()
