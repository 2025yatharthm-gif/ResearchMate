"""Tests for persisted research conversations and grounded report generation."""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app
from config import Config
from services.ai_errors import AIServiceError
from services.groq_client import generate_structured_json_groq
from services.research_classifier import ResearchClassificationSchema
from services.query_generator import BooleanQueryItem
from services.research_report import (
    ClaimAnalysisSchema,
    REPORT_SECTIONS,
    ResearchReportSchema,
    generate_research_report,
)
from services.session_store import (
    create_research_session,
    get_research_session,
)


SAMPLE_PAPER = {
    "id": "https://openalex.org/W123",
    "citation_id": "P1",
    "title": "Machine learning for early disease detection",
    "authorships": [
        {"author": {"display_name": "A. Researcher"}},
    ],
    "abstract": "The study reports improved early detection using machine learning.",
    "publication_year": 2024,
    "publication_date": "2024-02-01",
    "primary_location": {
        "source": {"display_name": "Journal of Clinical Research"},
    },
    "doi": "https://doi.org/10.0000/example",
    "cited_by_count": 5,
    "relevance_score": 90,
    "crossref_verification": {"status": "Verified", "details": "Metadata matched."},
}

SAMPLE_CLASSIFICATION = ResearchClassificationSchema(
    research_domain="Medicine & Health",
    research_subdomain="Clinical machine learning",
    research_type="Literature Review",
    research_objectives=["Summarize evidence for early detection."],
    main_research_keywords=["machine learning", "early disease detection"],
    related_concepts=["clinical diagnosis"],
    recommended_search_focus="Studies evaluating diagnostic outcomes.",
    research_complexity="Intermediate",
).model_dump()

SAMPLE_QUERIES = [
    BooleanQueryItem(
        focus=f"Research angle {index}",
        query=f'"machine learning" AND "early disease detection" AND clinical{index}',
        target_scope="Balanced precision",
        rationale="Find relevant clinical research.",
    ).model_dump()
    for index in range(1, 5)
]


def report_payload():
    return {
        "introduction": "Evidence indicates improved early detection [P1].",
        "background": "The reviewed study evaluates clinical machine learning [P1].",
        "existing_research": "The abstract reports improved early detection [P1].",
        "study_comparison": "Only one comparable abstract was retrieved [P1].",
        "common_findings": "A common finding cannot be established from one study [P1].",
        "contradictory_findings": "No contradictory result is reported in the retrieved abstract [P1].",
        "research_gaps": "The retrieved abstract leaves clinical generalizability uncertain [P1].",
        "conclusion": "The abstract supports further study of machine learning [P1].",
        "abstract_limitations": "These findings are based on the abstract, not full text [P1].",
        "cited_paper_ids": ["P1"],
        "references": [
            {
                "citation_id": "P1",
                "title": SAMPLE_PAPER["title"],
                "authors": ["A. Researcher"],
                "publication_year": 2024,
                "journal": "Journal of Clinical Research",
                "doi": SAMPLE_PAPER["doi"],
            }
        ],
    }


def claim_payload(claims=None):
    return ClaimAnalysisSchema.model_validate({"claims": claims or []})


class ResearchChatAPITests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        class TestConfig(Config):
            TESTING = True
            AI_PROVIDER = "groq"
            GROQ_API_KEY = "test-groq-key"
            GROQ_MODEL = "openai/gpt-oss-120b"

        TestConfig.SESSION_STORE_PATH = Path(self.temp_dir.name) / "sessions.json"
        self.config_class = TestConfig
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()

    def create_session(self):
        response = self.client.post("/api/sessions", json={})
        self.assertEqual(response.status_code, 201)
        return response.get_json()

    def patch_initial_research(self, *, report=None):
        return (
            patch(
                "routes.research.classify_research_topic",
                return_value=SAMPLE_CLASSIFICATION,
            ),
            patch(
                "routes.research.generate_boolean_queries",
                return_value=SAMPLE_QUERIES,
            ),
            patch(
                "routes.research._retrieve_papers",
                return_value=[SAMPLE_PAPER],
            ),
            patch(
                "routes.research.generate_research_report",
                return_value=report or report_payload(),
            ),
        )

    def test_create_and_reload_session_with_persisted_messages(self):
        session = self.create_session()
        with (
            self.patch_initial_research()[0],
            self.patch_initial_research()[1],
            self.patch_initial_research()[2],
            self.patch_initial_research()[3],
        ):
            response = self.client.post(
                f"/api/sessions/{session['session_id']}/messages",
                json={"message": "Review machine learning for early disease detection."},
            )
        self.assertEqual(response.status_code, 200)

        reopened_app = create_app(self.config_class)
        reopened = reopened_app.test_client().get(
            f"/api/sessions/{session['session_id']}"
        )
        self.assertEqual(reopened.status_code, 200)
        saved = reopened.get_json()
        self.assertEqual(saved["title"], "Review machine learning for early disease detection.")
        self.assertEqual([message["role"] for message in saved["messages"]], ["user", "assistant"])
        self.assertEqual(saved["papers"][0]["citation_id"], "P1")
        self.assertEqual(saved["report"]["references"][0]["citation_id"], "P1")
        self.assertEqual(len(saved["tool_recommendations"]["tool_scores"]), 8)
        self.assertEqual(
            saved["messages"][-1]["tool_recommendations"]["identified_discipline"],
            "Medicine & Health",
        )
        self.assertNotIn("recommended_tools", saved)

    def test_search_rename_pin_and_delete_conversations(self):
        first = self.create_session()
        second = self.create_session()
        rename = self.client.patch(
            f"/api/sessions/{first['session_id']}",
            json={"title": "Healthcare review"},
        )
        pin = self.client.patch(
            f"/api/sessions/{first['session_id']}",
            json={"is_pinned": True},
        )
        self.assertEqual(rename.status_code, 200)
        self.assertEqual(pin.get_json()["is_pinned"], True)

        results = self.client.get("/api/sessions?q=healthcare").get_json()["sessions"]
        self.assertEqual([item["session_id"] for item in results], [first["session_id"]])
        self.assertEqual(self.client.get("/api/sessions").get_json()["sessions"][0]["session_id"], first["session_id"])

        deleted = self.client.delete(f"/api/sessions/{first['session_id']}")
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(self.client.get(f"/api/sessions/{first['session_id']}").status_code, 404)
        self.assertEqual(self.client.get(f"/api/sessions/{second['session_id']}").status_code, 200)

    def test_chat_generates_plan_retrieves_papers_and_returns_grounded_report(self):
        session = self.create_session()
        with (
            patch(
                "routes.research.classify_research_topic",
                return_value=SAMPLE_CLASSIFICATION,
            ) as classify,
            patch(
                "routes.research.generate_boolean_queries",
                return_value=SAMPLE_QUERIES,
            ) as generate_queries,
            patch(
                "routes.research._retrieve_papers",
                return_value=[SAMPLE_PAPER],
            ) as retrieve,
            patch(
                "routes.research.generate_research_report",
                return_value=report_payload(),
            ) as generate_report,
        ):
            response = self.client.post(
                f"/api/sessions/{session['session_id']}/messages",
                json={"message": "Prepare a literature review on early disease detection."},
            )

        self.assertEqual(response.status_code, 200)
        saved = response.get_json()
        self.assertEqual(len(saved["boolean_queries"]), 4)
        self.assertEqual(saved["papers"][0]["crossref_verification"]["status"], "Verified")
        self.assertEqual(saved["messages"][-1]["report"]["references"][0]["citation_id"], "P1")
        self.assertEqual(classify.call_args.kwargs["provider"], "groq")
        self.assertEqual(generate_queries.call_count, 1)
        self.assertEqual(retrieve.call_count, 1)
        self.assertEqual(generate_report.call_args.kwargs["question"], saved["messages"][0]["content"])

    def test_follow_up_uses_previous_messages_and_reuses_retrieved_papers(self):
        session = self.create_session()
        first_report = report_payload()
        with self.patch_initial_research(report=first_report)[0], \
             self.patch_initial_research(report=first_report)[1], \
             self.patch_initial_research(report=first_report)[2], \
             self.patch_initial_research(report=first_report)[3]:
            first = self.client.post(
                f"/api/sessions/{session['session_id']}/messages",
                json={"message": "Review early disease detection with machine learning."},
            )
        self.assertEqual(first.status_code, 200)

        with (
            patch("routes.research.classify_research_topic") as classify,
            patch("routes.research.generate_boolean_queries") as generate_queries,
            patch("routes.research._retrieve_papers") as retrieve,
            patch(
                "routes.research.generate_research_report",
                return_value=report_payload(),
            ) as generate_report,
        ):
            follow_up = self.client.post(
                f"/api/sessions/{session['session_id']}/messages",
                json={"message": "Which findings are shared across the studies?"},
            )

        self.assertEqual(follow_up.status_code, 200)
        self.assertEqual(classify.call_count, 0)
        self.assertEqual(generate_queries.call_count, 0)
        self.assertEqual(retrieve.call_count, 0)
        context = generate_report.call_args.kwargs["conversation_history"]
        self.assertEqual(context[0]["content"], "Review early disease detection with machine learning.")
        self.assertIn("early detection", context[1]["content"])
        self.assertEqual(follow_up.get_json()["messages"][-2]["content"], "Which findings are shared across the studies?")

    def test_no_retrieved_papers_produces_no_report_or_references(self):
        session = self.create_session()
        with (
            patch("routes.research.classify_research_topic", return_value=SAMPLE_CLASSIFICATION),
            patch("routes.research.generate_boolean_queries", return_value=SAMPLE_QUERIES),
            patch("routes.research._retrieve_papers", return_value=[]),
            patch("routes.research.generate_research_report") as report,
        ):
            response = self.client.post(
                f"/api/sessions/{session['session_id']}/messages",
                json={"message": "Review a topic with no matching sources."},
            )
        self.assertEqual(response.status_code, 200)
        saved = response.get_json()
        self.assertIn("can’t produce evidence-based findings", saved["messages"][-1]["content"])
        self.assertEqual(len(saved["messages"][-1]["tool_recommendations"]["tool_scores"]), 8)
        self.assertEqual(
            saved["messages"][-1]["classification"]["research_domain"],
            "Medicine & Health",
        )
        report.assert_not_called()

    def test_validation_and_tool_comparison_endpoint(self):
        session = self.create_session()
        invalid = self.client.post(
            f"/api/sessions/{session['session_id']}/messages",
            json={"message": " "},
        )
        self.assertEqual(invalid.status_code, 400)
        tools = self.client.get("/api/tools")
        self.assertEqual(tools.status_code, 200)
        self.assertEqual(tools.get_json()["count"], 8)
        self.assertNotIn("scoring_profile", tools.get_json()["tools"][0])
        self.assertEqual(self.client.post("/api/recommend-tools", json={}).status_code, 404)

    def test_all_three_prompt_versions_remain_selectable(self):
        prompts = self.client.get("/api/prompts").get_json()["prompts"]
        self.assertEqual(len(prompts), 3)
        with patch(
            "routes.research.classify_research_topic",
            return_value=SAMPLE_CLASSIFICATION,
        ) as classify:
            for prompt in prompts:
                response = self.client.post(
                    "/api/classify",
                    json={
                        "research_topic": "Machine learning for disease detection",
                        "prompt_version": prompt["id"],
                    },
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.get_json()["prompt_version"], prompt["id"])
        self.assertEqual(
            [call.kwargs["prompt_version"] for call in classify.call_args_list],
            [prompt["id"] for prompt in prompts],
        )


class GroundedResearchReportTests(unittest.TestCase):
    def test_report_only_accepts_references_to_retrieved_publications(self):
        report = ResearchReportSchema.model_validate(report_payload())
        with patch(
            "services.research_report.generate_structured_json",
            side_effect=[report, claim_payload()],
        ) as generate:
            result = generate_research_report(
                question="Summarize early disease detection.",
                conversation_history=[],
                classification=SAMPLE_CLASSIFICATION,
                papers=[SAMPLE_PAPER],
                api_key="test-key",
                model="openai/gpt-oss-120b",
            )

        self.assertEqual(result["references"][0]["title"], SAMPLE_PAPER["title"])
        self.assertEqual(result["references"][0]["doi"], SAMPLE_PAPER["doi"])
        prompt = generate.call_args_list[0].kwargs["user_prompt"]
        self.assertIn(SAMPLE_PAPER["abstract"], prompt)
        self.assertIn("only allowed evidence", prompt)
        self.assertIn("not full-text access", generate.call_args_list[0].kwargs["system_instruction"])
        self.assertEqual(result["claims"], [])
        self.assertEqual(generate.call_count, 2)

    def test_unknown_inline_citation_is_rejected(self):
        invalid_payload = report_payload()
        invalid_payload["conclusion"] = "Unsupported claim [P99]."
        result = ResearchReportSchema.model_validate(invalid_payload)
        with patch(
            "services.research_report.generate_structured_json",
            return_value=result,
        ):
            with self.assertRaises(AIServiceError):
                generate_research_report(
                    question="Summarize early disease detection.",
                    conversation_history=[],
                    classification=SAMPLE_CLASSIFICATION,
                    papers=[SAMPLE_PAPER],
                    api_key="test-key",
                    model="openai/gpt-oss-120b",
                )

    def test_uncited_sections_do_not_inherit_model_declared_citations(self):
        incomplete_payload = report_payload()
        incomplete_payload["study_comparison"] = "The studies report different metrics."
        incomplete_payload["contradictory_findings"] = "No direct contradictions were found."
        result = ResearchReportSchema.model_validate(incomplete_payload)
        with patch(
            "services.research_report.generate_structured_json",
            side_effect=[result, claim_payload()],
        ) as generate:
            report = generate_research_report(
                question="Compare the studies.",
                conversation_history=[],
                classification=SAMPLE_CLASSIFICATION,
                papers=[SAMPLE_PAPER],
                api_key="test-key",
                model="openai/gpt-oss-120b",
            )

        self.assertNotIn("[P1]", report["study_comparison"])
        self.assertEqual(generate.call_count, 2)

    def test_claim_analysis_classifies_evidence_and_maps_only_retrieved_papers(self):
        second_paper = {
            **SAMPLE_PAPER,
            "id": "https://openalex.org/W124",
            "citation_id": "P2",
            "abstract": "The study reports no improvement in early detection using machine learning.",
        }
        third_paper = {
            **SAMPLE_PAPER,
            "id": "https://openalex.org/W125",
            "citation_id": "P3",
            "abstract": "The study reports improved early detection using machine learning in an independent clinical cohort.",
        }
        report_data = report_payload()
        report_data["introduction"] = "Machine learning improves early disease detection [P1]."
        report_data["background"] = (
            "Machine learning improves early detection across every clinical setting [P1][P3]."
        )
        report_data["existing_research"] = (
            "Machine learning failed to improve early detection [P2]."
        )
        report_data["study_comparison"] = "The intervention reduced mortality by 30%."
        generated_report = ResearchReportSchema.model_validate(report_data)
        claim_result = claim_payload(
            [
                {
                    "section": "introduction",
                    "claim_text": "Machine learning improves early disease detection [P1].",
                    "evidence_status": "SUPPORTED",
                    "supporting_paper_ids": ["P1"],
                    "contradicting_paper_ids": [],
                    "explanation": "The abstract reports improved early detection using machine learning.",
                    "evidence_excerpts": [
                        {
                            "citation_id": "P1",
                            "relation": "supporting",
                            "excerpt": SAMPLE_PAPER["abstract"],
                        }
                    ],
                },
                {
                    "section": "background",
                    "claim_text": "Machine learning improves early detection across every clinical setting [P1][P3].",
                    "evidence_status": "PARTIALLY_SUPPORTED",
                    "supporting_paper_ids": ["P1", "P3"],
                    "contradicting_paper_ids": [],
                    "explanation": "Both abstracts report improvement, but neither establishes that this applies in every clinical setting.",
                    "evidence_excerpts": [
                        {
                            "citation_id": "P1",
                            "relation": "supporting",
                            "excerpt": SAMPLE_PAPER["abstract"],
                        },
                        {
                            "citation_id": "P3",
                            "relation": "supporting",
                            "excerpt": third_paper["abstract"],
                        },
                    ],
                },
                {
                    "section": "study_comparison",
                    "claim_text": "The intervention reduced mortality by 30%.",
                    "evidence_status": "INSUFFICIENT_EVIDENCE",
                    "supporting_paper_ids": [],
                    "contradicting_paper_ids": [],
                    "explanation": "None of the retrieved abstracts reports a mortality outcome.",
                    "evidence_excerpts": [],
                },
                {
                    "section": "existing_research",
                    "claim_text": "Machine learning failed to improve early detection [P2].",
                    "evidence_status": "CONTRADICTED",
                    "supporting_paper_ids": [],
                    "contradicting_paper_ids": ["P2"],
                    "explanation": "The abstract reports no improvement, contradicting the report's positive finding.",
                    "evidence_excerpts": [
                        {
                            "citation_id": "P2",
                            "relation": "contradicting",
                            "excerpt": second_paper["abstract"],
                        }
                    ],
                },
            ]
        )
        with patch(
            "services.research_report.generate_structured_json",
            side_effect=[generated_report, claim_result],
        ):
            result = generate_research_report(
                question="Summarize early disease detection.",
                conversation_history=[],
                classification=SAMPLE_CLASSIFICATION,
                papers=[SAMPLE_PAPER, second_paper, third_paper],
                api_key="test-key",
                model="openai/gpt-oss-120b",
            )

        self.assertEqual(
            [claim["evidence_status"] for claim in result["claims"]],
            ["SUPPORTED", "PARTIALLY_SUPPORTED", "INSUFFICIENT_EVIDENCE", "CONTRADICTED"],
        )
        self.assertEqual(result["claims"][0]["claim_id"], "C1")
        self.assertEqual(result["claims"][1]["supporting_paper_ids"], ["P1", "P3"])
        self.assertEqual(result["claims"][2]["supporting_paper_ids"], [])
        self.assertEqual(result["claims"][3]["contradicting_paper_ids"], ["P2"])
        self.assertEqual(set(result["cited_paper_ids"]), {"P1", "P2", "P3"})
        self.assertTrue(set(result["cited_paper_ids"]).issubset({paper["citation_id"] for paper in [SAMPLE_PAPER, second_paper, third_paper]}))

    def test_claim_analysis_rejects_unknown_publication_ids(self):
        generated_report = ResearchReportSchema.model_validate(report_payload())
        claim_result = claim_payload(
            [
                {
                    "section": "introduction",
                    "claim_text": "Evidence indicates improved early detection [P1].",
                    "evidence_status": "SUPPORTED",
                    "supporting_paper_ids": ["P99"],
                    "contradicting_paper_ids": [],
                    "explanation": "This claim is supported.",
                    "evidence_excerpts": [
                        {
                            "citation_id": "P99",
                            "relation": "supporting",
                            "excerpt": "A fabricated excerpt.",
                        }
                    ],
                }
            ]
        )
        with patch(
            "services.research_report.generate_structured_json",
            side_effect=[generated_report, claim_result],
        ):
            with self.assertRaisesRegex(AIServiceError, "retrieved publications"):
                generate_research_report(
                    question="Summarize early disease detection.",
                    conversation_history=[],
                    classification=SAMPLE_CLASSIFICATION,
                    papers=[SAMPLE_PAPER],
                    api_key="test-key",
                    model="openai/gpt-oss-120b",
                )

    def test_claim_analysis_rejects_nonverbatim_abstract_excerpts(self):
        generated_report = ResearchReportSchema.model_validate(report_payload())
        claim_result = claim_payload(
            [
                {
                    "section": "introduction",
                    "claim_text": "Evidence indicates improved early detection [P1].",
                    "evidence_status": "SUPPORTED",
                    "supporting_paper_ids": ["P1"],
                    "contradicting_paper_ids": [],
                    "explanation": "The abstract supports this claim.",
                    "evidence_excerpts": [
                        {
                            "citation_id": "P1",
                            "relation": "supporting",
                            "excerpt": "The paper proves that machine learning cures disease.",
                        }
                    ],
                }
            ]
        )
        with patch(
            "services.research_report.generate_structured_json",
            side_effect=[generated_report, claim_result],
        ):
            with self.assertRaisesRegex(AIServiceError, "does not match the retrieved abstract"):
                generate_research_report(
                    question="Summarize early disease detection.",
                    conversation_history=[],
                    classification=SAMPLE_CLASSIFICATION,
                    papers=[SAMPLE_PAPER],
                    api_key="test-key",
                    model="openai/gpt-oss-120b",
                )

    def test_claim_analysis_requires_abstract_evidence_for_supported_status(self):
        generated_report = ResearchReportSchema.model_validate(report_payload())
        claim_result = claim_payload(
            [
                {
                    "section": "introduction",
                    "claim_text": "Evidence indicates improved early detection [P1].",
                    "evidence_status": "SUPPORTED",
                    "supporting_paper_ids": ["P1"],
                    "contradicting_paper_ids": [],
                    "explanation": "The publication title is relevant to the claim.",
                    "evidence_excerpts": [],
                }
            ]
        )
        with patch(
            "services.research_report.generate_structured_json",
            side_effect=[generated_report, claim_result],
        ):
            with self.assertRaisesRegex(AIServiceError, "without a matching abstract excerpt"):
                generate_research_report(
                    question="Summarize early disease detection.",
                    conversation_history=[],
                    classification=SAMPLE_CLASSIFICATION,
                    papers=[SAMPLE_PAPER],
                    api_key="test-key",
                    model="openai/gpt-oss-120b",
                )

    def test_malformed_claim_analysis_response_surfaces_ai_service_error(self):
        generated_report = ResearchReportSchema.model_validate(report_payload())
        with patch(
            "services.research_report.generate_structured_json",
            side_effect=[
                generated_report,
                AIServiceError("Groq returned invalid claim-analysis JSON."),
            ],
        ):
            with self.assertRaisesRegex(AIServiceError, "invalid claim-analysis JSON"):
                generate_research_report(
                    question="Summarize early disease detection.",
                    conversation_history=[],
                    classification=SAMPLE_CLASSIFICATION,
                    papers=[SAMPLE_PAPER],
                    api_key="test-key",
                    model="openai/gpt-oss-120b",
                )

    def test_groq_rejects_malformed_claim_analysis_json(self):
        completion = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content='{"claims":[{"unexpected":"field"}]}')
                )
            ]
        )
        client = SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(create=Mock(return_value=completion))
            )
        )
        with patch("services.groq_client.get_groq_client", return_value=client):
            with self.assertRaisesRegex(AIServiceError, "did not match expected schema"):
                generate_structured_json_groq(
                    system_instruction="Assess research claims.",
                    user_prompt="Return a claim analysis.",
                    response_schema=ClaimAnalysisSchema,
                    api_key="test-key",
                    model="openai/gpt-oss-120b",
                )


if __name__ == "__main__":
    unittest.main()
