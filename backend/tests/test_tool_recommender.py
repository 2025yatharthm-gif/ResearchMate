"""Tests for the restored research-tool comparison and suitability scoring."""

import sys
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from data.research_test_cases import RESEARCH_TEST_CASES
from data.tool_database import get_all_tools
from services.tool_recommender import recommend_research_tools


class ResearchToolRecommendationTests(unittest.TestCase):
    def test_public_database_contains_eight_tools_and_comparison_capabilities(self):
        tools = get_all_tools()

        self.assertEqual(len(tools), 8)
        self.assertTrue(all(tool["supported_research_activities"] for tool in tools))
        self.assertTrue(all("scoring_profile" not in tool for tool in tools))
        self.assertTrue(all("supports_boolean_queries" in tool for tool in tools))

    def test_systematic_review_recommendations_are_ranked_and_explainable(self):
        recommendations = recommend_research_tools(
            {
                "research_topic": "Machine learning for early disease detection",
                "academic_discipline": "Medicine & Health",
                "paper_count": 50,
                "output_format": "Literature Review",
            },
            {
                "research_domain": "Medicine & Health",
                "research_type": "Systematic Review",
            },
        )

        self.assertIn("Literature Screening", recommendations["research_activities"])
        self.assertEqual(len(recommendations["tool_scores"]), 8)
        scores = [
            item["suitability_score"] for item in recommendations["tool_scores"]
        ]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(all(0 <= score <= 100 for score in scores))
        self.assertIn("elicit", [
            item["tool_id"] for item in recommendations["recommendations"]
        ])
        self.assertTrue(
            all(item["reasons"] and item["score_breakdown"] for item in recommendations["tool_scores"])
        )

    def test_demo_cases_cover_five_distinct_academic_disciplines(self):
        self.assertEqual(len(RESEARCH_TEST_CASES), 5)
        self.assertEqual(
            len({case["academic_discipline"] for case in RESEARCH_TEST_CASES}),
            5,
        )


if __name__ == "__main__":
    unittest.main()
