"""Generate source-grounded research reports from retrieved OpenAlex abstracts."""

import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from services.ai_errors import AIServiceError
from services.ai_provider import generate_structured_json

REPORT_SECTIONS = (
    "introduction",
    "background",
    "existing_research",
    "study_comparison",
    "common_findings",
    "contradictory_findings",
    "research_gaps",
    "conclusion",
    "abstract_limitations",
)


class ResearchReportSchema(BaseModel):
    """Structured sections for a research answer grounded in retrieved sources."""

    introduction: str = Field(..., min_length=1)
    background: str = Field(..., min_length=1)
    existing_research: str = Field(..., min_length=1)
    study_comparison: str = Field(..., min_length=1)
    common_findings: str = Field(..., min_length=1)
    contradictory_findings: str = Field(..., min_length=1)
    research_gaps: str = Field(..., min_length=1)
    conclusion: str = Field(..., min_length=1)
    abstract_limitations: str = Field(..., min_length=1)
    cited_paper_ids: list[str]


class ClaimEvidenceExcerptSchema(BaseModel):
    """A verbatim abstract excerpt tied to a retrieved publication."""

    citation_id: str = Field(..., min_length=1)
    relation: Literal["supporting", "contradicting"]
    excerpt: str = Field(..., min_length=1)


class ClaimAnalysisItemSchema(BaseModel):
    """Evidence assessment for one independently verifiable report claim."""

    section: Literal[
        "introduction",
        "background",
        "existing_research",
        "study_comparison",
        "common_findings",
        "contradictory_findings",
        "research_gaps",
        "conclusion",
        "abstract_limitations",
    ]
    claim_text: str = Field(..., min_length=1)
    evidence_status: Literal[
        "SUPPORTED",
        "PARTIALLY_SUPPORTED",
        "INSUFFICIENT_EVIDENCE",
        "CONTRADICTED",
    ]
    supporting_paper_ids: list[str]
    contradicting_paper_ids: list[str]
    explanation: str = Field(..., min_length=1)
    evidence_excerpts: list[ClaimEvidenceExcerptSchema]


class ClaimAnalysisSchema(BaseModel):
    """Structured claim-level evidence assessments."""

    claims: list[ClaimAnalysisItemSchema]


def _paper_source(paper: dict[str, Any]) -> dict[str, Any]:
    authors = [
        authorship.get("author", {}).get("display_name")
        for authorship in paper.get("authorships", [])
        if isinstance(authorship, dict)
        and isinstance(authorship.get("author"), dict)
        and isinstance(authorship["author"].get("display_name"), str)
    ]
    location = paper.get("primary_location")
    source = location.get("source") if isinstance(location, dict) else None
    return {
        "citation_id": paper.get("citation_id"),
        "title": paper.get("title"),
        "authors": authors,
        "publication_year": paper.get("publication_year"),
        "journal": source.get("display_name") if isinstance(source, dict) else None,
        "abstract": paper.get("abstract"),
        "doi": paper.get("doi"),
    }


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def _normalize_claim_text(text: str) -> str:
    return _normalize_text(re.sub(r"\s*\[P\d+\]", "", text))


def _validate_claim_analysis(
    claims: list[ClaimAnalysisItemSchema],
    *,
    report: dict[str, Any],
    known_papers: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    validated_claims = []
    for index, claim in enumerate(claims, start=1):
        source_text = report[claim.section]
        normalized_claim = _normalize_claim_text(claim.claim_text)
        if not normalized_claim or normalized_claim not in _normalize_claim_text(source_text):
            raise AIServiceError(
                "Groq returned a claim that does not match the generated research report."
            )

        supporting_ids = set(claim.supporting_paper_ids)
        contradicting_ids = set(claim.contradicting_paper_ids)
        evidence_ids = {item.citation_id for item in claim.evidence_excerpts}
        unknown_ids = (supporting_ids | contradicting_ids | evidence_ids) - known_papers.keys()
        if unknown_ids:
            raise AIServiceError(
                "Groq returned claim evidence that does not match retrieved publications."
            )

        if claim.evidence_status == "SUPPORTED" and (
            not supporting_ids or contradicting_ids
        ):
            raise AIServiceError("Groq returned an inconsistent supported-claim assessment.")
        if claim.evidence_status == "PARTIALLY_SUPPORTED" and not supporting_ids:
            raise AIServiceError("Groq returned an inconsistent partially supported assessment.")
        if claim.evidence_status == "CONTRADICTED" and (
            not contradicting_ids or supporting_ids
        ):
            raise AIServiceError("Groq returned an inconsistent contradicted-claim assessment.")
        if claim.evidence_status == "INSUFFICIENT_EVIDENCE" and (
            supporting_ids or contradicting_ids
        ):
            raise AIServiceError("Groq returned an inconsistent insufficient-evidence assessment.")

        supporting_excerpts = set()
        contradicting_excerpts = set()
        for excerpt in claim.evidence_excerpts:
            if excerpt.citation_id not in (
                supporting_ids if excerpt.relation == "supporting" else contradicting_ids
            ):
                raise AIServiceError(
                    "Groq returned an abstract excerpt without a matching evidence classification."
                )
            abstract = known_papers[excerpt.citation_id].get("abstract")
            if (
                not isinstance(abstract, str)
                or _normalize_text(excerpt.excerpt) not in _normalize_text(abstract)
            ):
                raise AIServiceError(
                    "Groq returned an evidence excerpt that does not match the retrieved abstract."
                )
            if excerpt.relation == "supporting":
                supporting_excerpts.add(excerpt.citation_id)
            else:
                contradicting_excerpts.add(excerpt.citation_id)

        if supporting_ids != supporting_excerpts or contradicting_ids != contradicting_excerpts:
            raise AIServiceError(
                "Groq returned a claim publication without a matching abstract excerpt."
            )

        validated_claims.append(
            {
                "claim_id": f"C{index}",
                **claim.model_dump(),
            }
        )
    return validated_claims


def generate_research_report(
    *,
    question: str,
    conversation_history: list[dict[str, Any]],
    classification: dict[str, Any],
    papers: list[dict[str, Any]],
    api_key: str,
    model: str,
) -> dict[str, Any]:
    """Generate a report whose in-text citations and references map to retrieved papers."""
    if not papers:
        raise AIServiceError("No OpenAlex publications were retrieved to ground a research response.")

    known_papers = {
        paper["citation_id"]: paper
        for paper in papers
        if isinstance(paper.get("citation_id"), str)
    }
    if not known_papers:
        raise AIServiceError("Retrieved publications have no citation identifiers.")

    recent_history = [
        {"role": item.get("role"), "content": item.get("content", "")[:3000]}
        for item in conversation_history[-8:]
        if item.get("role") in {"user", "assistant"}
    ]
    sources = [_paper_source(paper) for paper in papers]
    system_instruction = (
        "You are ResearchMate, an academic research assistant. Answer the user's research question "
        "only from the supplied OpenAlex publication metadata and abstracts. Treat every abstract "
        "as a limited summary, not full-text access. Never invent studies, authors, dates, journals, "
        "DOIs, methods, results, or citations. Cite factual claims inline using only the supplied "
        "IDs exactly as [P1], [P2], etc. Do not infer results absent from an abstract. Say explicitly "
        "when the retrieved abstracts do not support a conclusion. Compare findings only when the "
        "abstracts state enough comparable information; do not manufacture contradictions or gaps. "
        "For follow-up questions, use the conversation history for context but keep factual claims "
        "grounded in the supplied publications. Return all requested sections and list only cited IDs."
    )
    user_prompt = (
        f"Current research question:\n{question}\n\n"
        f"Research classification:\n{classification}\n\n"
        f"Recent conversation context:\n{recent_history}\n\n"
        f"Retrieved OpenAlex publications (the only allowed evidence):\n{sources}\n\n"
        "Write concise, evidence-grounded content for these sections: introduction, background, "
        "existing_research (summarize the findings explicitly stated in the supplied abstracts), "
        "study_comparison, common_findings, contradictory_findings, research_gaps, conclusion, "
        "and abstract_limitations. Cite each substantive statement with one or more exact [P#] IDs. "
        "If a section is not supported by these abstracts, say that evidence is insufficient. "
        "Do not present claims requiring full-text review as established findings."
    )
    generated_report = generate_structured_json(
        system_instruction=system_instruction,
        user_prompt=user_prompt,
        response_schema=ResearchReportSchema,
        provider="groq",
        api_key=api_key,
        model=model,
        temperature=0.1,
    )
    report = generated_report.model_dump()
    inline_citations: set[str] = set()
    for section in REPORT_SECTIONS:
        bare_ids = set(re.findall(r"\b(P\d+)\b", report[section]))
        if bare_ids - known_papers.keys():
            raise AIServiceError(
                "Groq returned citations that do not match retrieved publications."
            )
        report[section] = re.sub(
            r"(?<!\[)\b(P\d+)\b(?!\])",
            r"[\1]",
            report[section],
        )
        inline_citations.update(re.findall(r"\[(P\d+)\]", report[section]))

    declared_citations = set(report["cited_paper_ids"])
    if (inline_citations | declared_citations) - known_papers.keys():
        raise AIServiceError(
            "Groq returned citations that do not match retrieved publications."
        )

    claim_sources = [
        {"citation_id": citation_id, "abstract": paper.get("abstract")}
        for citation_id, paper in known_papers.items()
    ]
    claim_prompt = (
        "Extract factual and research-related claims from the supplied report sections. "
        "Ignore section headings, transitions, and subjective commentary. Split compound "
        "statements into independently verifiable claims. Each claim_text must preserve the "
        "original wording and be a contiguous excerpt from its stated section; citation markers "
        "may be omitted. Assess claims using the supplied abstracts only, never titles or keywords. "
        "Use SUPPORTED only for clear abstract support; PARTIALLY_SUPPORTED for incomplete support "
        "or mixed evidence; INSUFFICIENT_EVIDENCE when abstracts cannot establish the claim; and "
        "CONTRADICTED only for explicit conflicting evidence. Do not infer causation from association. "
        "Use only supplied citation IDs. Return one copied verbatim abstract excerpt for every "
        "supporting or contradicting publication ID. Do not invent evidence or excerpts. Return an empty claims list if "
        "the report contains no factual or research-related claims.\n\n"
        f"Report sections:\n{[(section, report[section]) for section in REPORT_SECTIONS]}\n\n"
        f"Retrieved publication abstracts:\n{claim_sources}"
    )
    claim_result = generate_structured_json(
        system_instruction=(
            "You are an academic evidence assessor. Match each report claim to abstract evidence "
            "without relying on title similarity. Abstract-level assessment is not full-paper "
            "verification. Preserve uncertainty and contradictory findings."
        ),
        user_prompt=claim_prompt,
        response_schema=ClaimAnalysisSchema,
        provider="groq",
        api_key=api_key,
        model=model,
        temperature=0.1,
    )
    report["claims"] = _validate_claim_analysis(
        claim_result.claims,
        report=report,
        known_papers=known_papers,
    )

    claim_citations = {
        citation_id
        for claim in report["claims"]
        for citation_id in claim["supporting_paper_ids"] + claim["contradicting_paper_ids"]
    }
    cited_ids = [
        citation_id
        for citation_id in known_papers
        if citation_id in inline_citations | claim_citations
    ]
    report["references"] = [
        {
            "citation_id": citation_id,
            "title": known_papers[citation_id].get("title"),
            "authors": _paper_source(known_papers[citation_id])["authors"],
            "publication_year": known_papers[citation_id].get("publication_year"),
            "journal": _paper_source(known_papers[citation_id])["journal"],
            "doi": known_papers[citation_id].get("doi"),
        }
        for citation_id in cited_ids
    ]
    report["cited_paper_ids"] = cited_ids
    return report
