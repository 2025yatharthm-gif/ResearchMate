"""Prompt engineering versions and structured prompt builders for ResearchMate AI."""

from typing import Any

PROMPT_VERSIONS: dict[str, dict[str, str]] = {
    "v1_basic": {
        "id": "v1_basic",
        "label": "Version 1: Basic Prompt",
        "strategy": "Zero-shot minimal instruction",
        "description": (
            "A concise baseline prompt asking the AI model to classify the research topic "
            "into standard academic metadata fields without extra rubric guidance."
        ),
    },
    "v2_structured": {
        "id": "v2_structured",
        "label": "Version 2: Structured Prompt",
        "strategy": "Explicit taxonomy & field definitions",
        "description": (
            "A detailed prompt specifying explicit classification categories, "
            "field semantics, keyword granularity rules, and complexity criteria."
        ),
    },
    "v3_optimized": {
        "id": "v3_optimized",
        "label": "Version 3: Optimized Prompt",
        "strategy": "Context-aware & goal-aligned instruction",
        "description": (
            "A context-aware prompt incorporating academic discipline, publication "
            "window, target paper count, and desired output format to tailor objectives "
            "and search focus."
        ),
    },
}

DEFAULT_PROMPT_VERSION = "v3_optimized"


def list_prompt_versions() -> list[dict[str, str]]:
    """Return metadata for all supported prompt engineering versions."""
    return list(PROMPT_VERSIONS.values())


def validate_prompt_version(version: str | None) -> str:
    """Validate and normalize a prompt version identifier."""
    selected = (version or DEFAULT_PROMPT_VERSION).strip()
    if selected not in PROMPT_VERSIONS:
        allowed = ", ".join(PROMPT_VERSIONS.keys())
        raise ValueError(f"Unsupported prompt_version '{selected}'. Choose one of: {allowed}.")
    return selected


def build_classification_prompt(
    research_input: dict[str, Any],
    prompt_version: str = DEFAULT_PROMPT_VERSION,
) -> tuple[str, str]:
    """Build (system_instruction, user_prompt) for the requested prompt engineering version."""
    version = validate_prompt_version(prompt_version)
    topic = research_input["research_topic"]
    discipline = research_input["academic_discipline"]
    paper_count = research_input["paper_count"]
    start_year = research_input["start_year"]
    end_year = research_input["end_year"]
    output_format = research_input["output_format"]

    if version == "v1_basic":
        system_instruction = "You are an academic research assistant."
        user_prompt = (
            f"Classify the following research topic and return structured JSON matching the schema.\n\n"
            f"Research Topic: {topic}"
        )
        return system_instruction, user_prompt

    if version == "v2_structured":
        system_instruction = (
            "You are a senior academic research methodologist. Analyze research topics "
            "accurately and return strictly grounded structured JSON."
        )
        user_prompt = (
            "Classify the research topic below using these exact field definitions:\n"
            "- research_domain: Broad academic field (e.g., Computer Science, Biomedical Sciences).\n"
            "- research_subdomain: Specific specialization inside the domain.\n"
            "- research_type: One primary methodological category (e.g., Literature Review, "
            "Systematic Review, Empirical, Theoretical, Comparative, Exploratory, Survey).\n"
            "- research_objectives: 3 to 5 concrete, actionable academic objectives.\n"
            "- main_research_keywords: 5 to 8 precise scholarly search terms.\n"
            "- related_concepts: 4 to 7 adjacent concepts, methodologies, or frameworks.\n"
            "- recommended_search_focus: Concise guidance on what literature and evidence to prioritize.\n"
            "- research_complexity: Exactly one of 'Beginner', 'Intermediate', or 'Advanced'.\n\n"
            f"Research Topic: {topic}"
        )
        return system_instruction, user_prompt

    # v3_optimized
    system_instruction = (
        "You are an expert academic research strategist and information retrieval specialist. "
        "Tailor every classification field to the researcher's discipline, target corpus size, "
        "publication window, and deliverable format. Do not fabricate citations or paper titles."
    )
    user_prompt = (
        "Perform a context-aware academic classification for the research brief below.\n\n"
        "Research Brief:\n"
        f"- Topic: {topic}\n"
        f"- Academic Discipline: {discipline}\n"
        f"- Target Paper Count: {paper_count} papers\n"
        f"- Publication Window: {start_year} to {end_year}\n"
        f"- Desired Output Format: {output_format}\n\n"
        "Classification Guidelines:\n"
        "1. Align research_domain and research_subdomain with the stated academic discipline while "
        "capturing any interdisciplinary intersections present in the topic.\n"
        "2. Select a research_type that fits both the topic and the desired output format.\n"
        "3. Write 3 to 5 specific research_objectives calibrated to the scope of reviewing "
        f"{paper_count} papers published between {start_year} and {end_year} for a {output_format}.\n"
        "4. Provide 6 to 8 high-precision main_research_keywords suitable for academic database indexing.\n"
        "5. Provide 5 to 7 related_concepts useful for query expansion and snowball searching.\n"
        "6. Craft recommended_search_focus explaining which study designs, evaluation metrics, "
        "or temporal shifts within the publication window matter most.\n"
        "7. Assess research_complexity as exactly 'Beginner', 'Intermediate', or 'Advanced' based "
        "on methodological and interdisciplinary depth."
    )
    return system_instruction, user_prompt


def build_boolean_query_prompt(
    research_input: dict[str, Any],
    classification: dict[str, Any],
) -> tuple[str, str]:
    """Build prompt for generating 4–6 clean Boolean academic search queries."""
    system_instruction = (
        "You are an academic information retrieval specialist. Generate clean, practical "
        "Boolean search queries for scholarly databases without excessive nesting or overly "
        "convoluted syntax."
    )

    keywords = ", ".join(classification.get("main_research_keywords", []))
    concepts = ", ".join(classification.get("related_concepts", []))

    user_prompt = (
        "Generate between 4 and 6 optimized Boolean academic search queries for the research project below.\n\n"
        "Project Context:\n"
        f"- Topic: {research_input['research_topic']}\n"
        f"- Academic Discipline: {research_input['academic_discipline']}\n"
        f"- Publication Period: {research_input['start_year']} to {research_input['end_year']}\n"
        f"- Desired Output Format: {research_input['output_format']}\n"
        f"- Domain / Subdomain: {classification.get('research_domain')} / {classification.get('research_subdomain')}\n"
        f"- Main Keywords: {keywords}\n"
        f"- Related Concepts: {concepts}\n"
        f"- Recommended Search Focus: {classification.get('recommended_search_focus')}\n\n"
        "Query Requirements:\n"
        "1. Return 4 to 6 distinct queries covering complementary angles (e.g., broad core, "
        "methodology-focused, application/domain-focused, comparative/evaluation, exclusion of off-topic noise).\n"
        "2. Use standard Boolean operators (AND, OR, and NOT where genuinely helpful to exclude ambiguity).\n"
        "3. Keep parentheses clean and readable (avoid deeply nested 4-level expressions).\n"
        "4. Include quotes around exact multi-word phrases.\n"
        f"5. Specify how each query aligns with the {research_input['academic_discipline']} discipline "
        f"and {research_input['start_year']}–{research_input['end_year']} publication window."
    )
    return system_instruction, user_prompt
