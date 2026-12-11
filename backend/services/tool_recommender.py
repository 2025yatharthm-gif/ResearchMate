"""Explainable research-tool suitability scoring."""

from typing import Any

from data.tool_database import get_tool_records_with_profiles

_RESEARCH_ACTIVITY_MAP = {
    "systematic review": [
        "Literature Discovery",
        "Literature Screening",
        "Evidence Synthesis",
        "Data Extraction",
    ],
    "literature review": [
        "Literature Discovery",
        "Evidence Synthesis",
        "Literature Mapping",
        "Citation Chaining",
        "Reference Exploration",
    ],
    "comparative": [
        "Comparative Analysis",
        "Citation Analysis",
        "Claim Verification",
        "Evidence Synthesis",
    ],
    "comparative analysis": [
        "Comparative Analysis",
        "Citation Analysis",
        "Claim Verification",
        "Evidence Synthesis",
    ],
    "empirical": [
        "Literature Discovery",
        "Evidence Synthesis",
        "Claim Verification",
        "Literature Screening",
    ],
    "exploratory": [
        "Background Scoping",
        "Concept Exploration",
        "Keyword Search",
        "Literature Discovery",
    ],
    "theoretical": [
        "Concept Exploration",
        "Background Scoping",
        "Literature Discovery",
    ],
    "survey": [
        "Literature Discovery",
        "Keyword Search",
        "Evidence Synthesis",
    ],
    "meta-analysis": [
        "Literature Screening",
        "Evidence Synthesis",
        "Data Extraction",
    ],
}

_WEIGHTS = {
    "source_availability": 0.15,
    "citation_support": 0.10,
    "discipline_fit": 0.15,
    "research_type_fit": 0.20,
    "output_format_fit": 0.10,
    "activity_fit": 0.20,
    "boolean_search_fit": 0.05,
    "large_set_fit": 0.05,
}


def _normalized(value: Any) -> str:
    return value.strip().casefold() if isinstance(value, str) else ""


def identify_research_activities(research_type: str) -> list[str]:
    """Map the classified research type to concrete research activities."""
    return list(
        _RESEARCH_ACTIVITY_MAP.get(
            _normalized(research_type),
            ["Literature Discovery", "Keyword Search"],
        )
    )


def recommend_research_tools(
    research_input: dict[str, Any],
    classification: dict[str, Any],
) -> dict[str, Any]:
    """Score and rank all tools using the stored capability and suitability profiles."""
    discipline = (
        classification.get("research_domain")
        or research_input.get("academic_discipline")
        or "Interdisciplinary"
    )
    research_type = classification.get("research_type", "")
    output_format = research_input.get("output_format", "")
    research_activities = identify_research_activities(research_type)
    requested_paper_count = research_input.get("paper_count", 12)

    scores = []
    for tool in get_tool_records_with_profiles():
        profile = tool["scoring_profile"]
        supported_activities = tool["supported_research_activities"]
        matching_activities = [
            activity
            for activity in research_activities
            if any(_normalized(activity) == _normalized(item) for item in supported_activities)
        ]
        supported_disciplines = {
            _normalized(item) for item in profile["disciplines"]
        }
        selected_discipline = _normalized(discipline)
        if selected_discipline in supported_disciplines:
            discipline_fit = 100
        elif "interdisciplinary" in supported_disciplines:
            discipline_fit = 60
        else:
            discipline_fit = 0

        supported_types = {_normalized(item) for item in profile["research_types"]}
        supported_formats = {_normalized(item) for item in profile["output_formats"]}
        activity_fit = round(100 * len(matching_activities) / len(research_activities))
        large_set_fit = (
            100
            if requested_paper_count <= 25 or profile["supports_large_paper_sets"]
            else 0
        )
        breakdown = {
            "source_availability": profile["source_availability_score"],
            "citation_support": profile["citation_support_score"],
            "discipline_fit": discipline_fit,
            "research_type_fit": (
                100 if _normalized(research_type) in supported_types else 0
            ),
            "output_format_fit": (
                100 if _normalized(output_format) in supported_formats else 0
            ),
            "activity_fit": activity_fit,
            "boolean_search_fit": (
                100 if profile["supports_boolean_queries"] else 0
            ),
            "large_set_fit": large_set_fit,
        }
        score = round(
            sum(breakdown[key] * weight for key, weight in _WEIGHTS.items())
        )

        reasons = []
        if discipline_fit:
            reasons.append(f"Supports the {discipline} discipline.")
        if breakdown["research_type_fit"]:
            reasons.append(f"Supports {research_type} research.")
        if breakdown["output_format_fit"]:
            reasons.append(f"Supports the {output_format} output format.")
        if matching_activities:
            reasons.append(
                "Supports these identified activities: "
                + ", ".join(matching_activities)
                + "."
            )
        if profile["supports_boolean_queries"]:
            reasons.append("Supports Boolean search queries.")
        reasons.append(
            "Source availability "
            f"{profile['source_availability_score']}/100; citation support "
            f"{profile['citation_support_score']}/100."
        )

        scores.append(
            {
                "tool_id": tool["id"],
                "name": tool["name"],
                "suitability_score": score,
                "score_breakdown": breakdown,
                "matching_activities": matching_activities,
                "reasons": reasons,
            }
        )

    scores.sort(
        key=lambda item: (-item["suitability_score"], item["name"].casefold())
    )
    return {
        "identified_discipline": discipline,
        "research_type": research_type,
        "research_activities": research_activities,
        "recommendations": scores[:3],
        "tool_scores": scores,
        "scoring_method": (
            "Weighted fit: source availability 15%, citation support 10%, discipline 15%, "
            "research type 20%, output format 10%, activity coverage 20%, Boolean query "
            "support 5%, and large-set support 5%. Each match and capability is scored "
            "from 0 to 100."
        ),
    }
