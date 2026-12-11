"""Tests for Phase 3 OpenAlex paper discovery."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from services.openalex_service import (
    OpenAlexRateLimitError,
    OpenAlexTimeoutError,
    discover_papers,
    normalize_paper,
    reconstruct_abstract,
    score_paper_relevance,
)

SAMPLE_WORK = {
    "id": "https://openalex.org/W123",
    "title": "Retrieval augmented clinical decision support",
    "authorships": [
        {
            "author": {"id": "https://openalex.org/A1", "display_name": "A. Researcher"},
            "author_position": "first",
            "institutions": [{"id": "https://openalex.org/I1", "display_name": "Example University"}],
        }
    ],
    "abstract_inverted_index": {
        "Clinical": [0],
        "decision": [1],
        "support": [2],
        "improves": [3],
        "evidence": [4],
    },
    "publication_year": 2024,
    "publication_date": "2024-02-01",
    "primary_location": {
        "landing_page_url": "https://example.test/paper",
        "pdf_url": "https://example.test/paper.pdf",
        "source": {"id": "https://openalex.org/S1", "display_name": "Example Journal", "type": "journal"},
    },
    "primary_topic": {"id": "https://openalex.org/T1", "display_name": "Clinical Medicine", "score": 0.9},
    "doi": "https://doi.org/10.0000/example",
    "cited_by_count": 5,
    "referenced_works_count": 12,
    "open_access": {"is_oa": True, "oa_status": "gold", "oa_url": "https://example.test/paper.pdf"},
    "best_oa_location": None,
    "type": "article",
}


def api_response(results, *, next_cursor=None, status_code=200):
    class Response:
        def __init__(self):
            self.status_code = status_code

        def json(self):
            return {"meta": {"count": len(results), "next_cursor": next_cursor}, "results": results}

    return Response()


class OpenAlexServiceTests(unittest.TestCase):
    def test_successful_discovery_uses_public_api_with_topic_queries_and_years(self):
        response = api_response([SAMPLE_WORK])
        with patch("services.openalex_service.requests.get", return_value=response) as mock_get:
            papers = discover_papers(
                research_topic="clinical decision support",
                search_queries=[{"query": '"clinical decision" AND evidence'}],
                start_year=2020,
                end_year=2025,
                result_limit=5,
            )

        self.assertEqual(len(papers), 1)
        self.assertEqual(papers[0]["id"], SAMPLE_WORK["id"])
        self.assertEqual(papers[0]["publication_year"], 2024)
        self.assertEqual(mock_get.call_count, 2)
        self.assertNotIn("headers", mock_get.call_args.kwargs)
        first_params = mock_get.call_args_list[0].kwargs["params"]
        second_params = mock_get.call_args_list[1].kwargs["params"]
        self.assertEqual(first_params["search"], "clinical decision support")
        self.assertEqual(second_params["search"], '"clinical decision" AND evidence')
        self.assertEqual(first_params["filter"], "publication_year:2020-2025")
        self.assertIn("abstract_inverted_index", first_params["select"])

    def test_openalex_public_access_does_not_send_an_authorization_header(self):
        with patch(
            "services.openalex_service.requests.get",
            return_value=api_response([SAMPLE_WORK]),
        ) as mock_get:
            papers = discover_papers(
                research_topic="clinical decision support",
                search_queries=[],
                start_year=2020,
                end_year=2025,
                result_limit=1,
            )

        self.assertEqual(len(papers), 1)
        self.assertNotIn("headers", mock_get.call_args.kwargs)

    def test_relevance_score_is_keyword_overlap_percentage(self):
        paper = {
            "title": "Clinical decision support",
            "abstract": "Evidence improves treatment",
        }

        self.assertEqual(
            score_paper_relevance(
                paper,
                "clinical decision support",
                ["evidence"],
            ),
            100,
        )
        self.assertEqual(score_paper_relevance(paper, "clinical decision support"), 100)
        self.assertEqual(score_paper_relevance(paper, "renewable energy"), 0)

    def test_abstract_is_reconstructed_from_word_positions(self):
        self.assertEqual(
            reconstruct_abstract({"supports": [2], "Evidence": [0], "clinical": [1]}),
            "Evidence clinical supports",
        )

    def test_missing_abstract_and_doi_remain_missing(self):
        paper = normalize_paper({"id": "https://openalex.org/W2", "title": "No abstract"})
        self.assertIsNone(paper["abstract"])
        self.assertIsNone(paper["doi"])
        self.assertIsNone(paper["publication_year"])
        self.assertIsNone(paper["publication_date"])

    def test_duplicate_papers_across_generated_queries_are_removed(self):
        duplicate_with_different_id = dict(SAMPLE_WORK, id="https://openalex.org/W789")
        second_work = dict(
            SAMPLE_WORK,
            id="https://openalex.org/W456",
            title="Another study",
            doi="https://doi.org/10.0000/another",
        )
        with patch(
            "services.openalex_service.requests.get",
            side_effect=[
                api_response([SAMPLE_WORK]),
                api_response([duplicate_with_different_id, second_work]),
            ],
        ) as mock_get:
            papers = discover_papers(
                research_topic="topic",
                search_queries=[{"query": "generated query"}],
                start_year=2020,
                end_year=2025,
                result_limit=5,
            )

        self.assertEqual([paper["id"] for paper in papers], [SAMPLE_WORK["id"], second_work["id"]])
        self.assertEqual(mock_get.call_count, 2)

    def test_pagination_follows_openalex_cursor_until_result_limit(self):
        first_work = dict(SAMPLE_WORK, id="https://openalex.org/W101")
        second_work = dict(
            SAMPLE_WORK,
            id="https://openalex.org/W102",
            title="A second study",
            doi="https://doi.org/10.0000/second",
        )
        with patch(
            "services.openalex_service.requests.get",
            side_effect=[
                api_response([first_work], next_cursor="next-page"),
                api_response([second_work]),
            ],
        ) as mock_get:
            papers = discover_papers(
                research_topic="topic",
                search_queries=[],
                start_year=2020,
                end_year=2025,
                result_limit=2,
            )

        self.assertEqual(len(papers), 2)
        self.assertEqual(mock_get.call_count, 2)
        self.assertEqual(mock_get.call_args_list[0].kwargs["params"]["cursor"], "*")
        self.assertEqual(mock_get.call_args_list[1].kwargs["params"]["cursor"], "next-page")
        self.assertEqual(mock_get.call_args_list[0].kwargs["params"]["per-page"], 2)
        self.assertEqual(mock_get.call_args_list[1].kwargs["params"]["per-page"], 1)

    def test_empty_search_results_return_empty_list(self):
        with patch(
            "services.openalex_service.requests.get",
            return_value=api_response([]),
        ):
            papers = discover_papers(
                research_topic="nothing",
                search_queries=[],
                start_year=2020,
                end_year=2025,
                result_limit=3,
            )
        self.assertEqual(papers, [])

    def test_timeout_is_reported_without_request_details(self):
        with patch(
            "services.openalex_service.requests.get",
            side_effect=requests.Timeout("sensitive request context"),
        ):
            with self.assertRaises(OpenAlexTimeoutError) as error:
                discover_papers(
                    research_topic="topic",
                    search_queries=[],
                    start_year=2020,
                    end_year=2025,
                    result_limit=3,
                )
        self.assertNotIn("sensitive", str(error.exception))

    def test_rate_limit_retries_with_exponential_backoff_then_fails(self):
        responses = [api_response([], status_code=429) for _ in range(3)]
        with (
            patch("services.openalex_service.requests.get", side_effect=responses) as mock_get,
            patch("services.openalex_service.time.sleep") as mock_sleep,
        ):
            with self.assertRaises(OpenAlexRateLimitError):
                discover_papers(
                    research_topic="topic",
                    search_queries=[],
                    start_year=2020,
                    end_year=2025,
                    result_limit=3,
                )
        self.assertEqual(mock_get.call_count, 3)
        self.assertEqual([call.args[0] for call in mock_sleep.call_args_list], [0.5, 1.0])


if __name__ == "__main__":
    unittest.main()
