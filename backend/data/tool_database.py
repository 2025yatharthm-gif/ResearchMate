"""Reference records for the academic research tool comparison matrix."""

from copy import deepcopy
from typing import Any

RESEARCH_TOOLS: list[dict[str, Any]] = [
    {
        "id": "google_scholar",
        "name": "Google Scholar",
        "primary_purpose": "Broad multidisciplinary academic search engine indexing journal articles, conference papers, theses, preprints, and scholarly books.",
        "supported_research_activities": [
            "Literature Discovery",
            "Citation Lookup",
            "Author Profile Tracking",
            "Keyword Search",
            "Citation Export",
        ],
        "source_availability": "Free web search across major publishers, institutional repositories, and preprint servers; links to publisher pages and publicly hosted PDFs when indexed.",
        "citation_capabilities": "Provides total 'Cited by' counts, forward citation lists, 'Related articles' links, and direct BibTeX, EndNote, RefMan, and RefWorks citation exports.",
        "strengths": [
            "Very broad multidisciplinary coverage including theses, books, and grey literature.",
            "Free access with simple keyword and date-range filtering.",
            "Quick citation-count checks and standard bibliographic export formats.",
        ],
        "limitations": [
            "No official public API and limited support for complex structured screening.",
            "Includes non-peer-reviewed items without explicit peer-review filtering.",
            "Does not perform AI synthesis, data extraction, or citation sentiment classification.",
        ],
        "official_website": "https://scholar.google.com",
        "scoring_profile": {
            "disciplines": [
                "Computer Science", "Medicine & Health", "Engineering", "Social Sciences",
                "Natural Sciences", "Business & Economics", "Humanities", "Education",
                "Law & Policy", "Interdisciplinary",
            ],
            "output_formats": [
                "Research Summary", "Literature Review", "Comparative Analysis", "Research Proposal",
            ],
            "research_types": [
                "Literature Review", "Systematic Review", "Exploratory", "Empirical",
                "Theoretical", "Comparative", "Survey",
            ],
            "source_availability_score": 92,
            "citation_support_score": 78,
            "supports_large_paper_sets": True,
            "supports_boolean_queries": True,
        },
    },
    {
        "id": "semantic_scholar",
        "name": "Semantic Scholar",
        "primary_purpose": "AI-assisted scholarly search engine and open Academic Graph developed by the Allen Institute for AI (AI2).",
        "supported_research_activities": [
            "Literature Discovery",
            "Citation Analysis",
            "Keyword Search",
            "Reference Exploration",
            "Metadata Verification",
        ],
        "source_availability": "Free web interface and Academic Graph API covering over 200M+ papers with structured metadata, abstracts, DOIs, and open-access PDF links where available.",
        "citation_capabilities": "Reports citation counts, 'Influential Citations', citing/cited paper lists, citation context snippets where indexed, and single-sentence TLDR summaries.",
        "strengths": [
            "High-quality structured metadata (DOI, authors, year, venue, citation counts).",
            "Identifies influential citations rather than treating all citations equally.",
            "Supports date filters, field-of-study filters, and programmatic API retrieval.",
        ],
        "limitations": [
            "Coverage is strongest in computer science and biomedicine; thinner in niche humanities.",
            "Abstracts or open-access PDFs may be absent for some paywalled publishers.",
            "Does not generate structured multi-paper extraction tables like Elicit.",
        ],
        "official_website": "https://www.semanticscholar.org",
        "scoring_profile": {
            "disciplines": [
                "Computer Science", "Medicine & Health", "Engineering", "Natural Sciences",
                "Interdisciplinary", "Social Sciences", "Business & Economics",
            ],
            "output_formats": [
                "Research Summary", "Literature Review", "Comparative Analysis", "Research Proposal",
            ],
            "research_types": [
                "Literature Review", "Systematic Review", "Empirical", "Comparative",
                "Survey", "Exploratory",
            ],
            "source_availability_score": 95,
            "citation_support_score": 88,
            "supports_large_paper_sets": True,
            "supports_boolean_queries": True,
        },
    },
    {
        "id": "elicit",
        "name": "Elicit",
        "primary_purpose": "AI research assistant tailored for systematic literature reviews, paper screening, and structured data extraction across studies.",
        "supported_research_activities": [
            "Literature Screening",
            "Data Extraction",
            "Evidence Synthesis",
            "Literature Review",
            "Comparative Analysis",
        ],
        "source_availability": "Searches the Semantic Scholar corpus and supports user-uploaded PDFs; offers a free tier with credit limits and paid plans for higher-volume extraction.",
        "citation_capabilities": "Links synthesized summaries and extracted table cells directly to source papers and supporting text passages, displaying publication year and citation counts.",
        "strengths": [
            "Automates structured comparison tables (methods, datasets, outcomes, sample size).",
            "Speeds up screening and synthesis for large paper batches.",
            "Traces extracted fields back to underlying source quotes for verification.",
        ],
        "limitations": [
            "Performs best on empirical studies; weaker on purely theoretical or humanities texts.",
            "Free tier imposes credit limits on large extractions and PDF analysis.",
            "AI-extracted columns still require human verification against full-text papers.",
        ],
        "official_website": "https://elicit.com",
        "scoring_profile": {
            "disciplines": [
                "Medicine & Health", "Social Sciences", "Computer Science", "Education",
                "Business & Economics", "Natural Sciences", "Interdisciplinary",
            ],
            "output_formats": [
                "Literature Review", "Comparative Analysis", "Research Proposal", "Research Summary",
            ],
            "research_types": [
                "Systematic Review", "Literature Review", "Comparative", "Empirical", "Meta-Analysis",
            ],
            "source_availability_score": 82,
            "citation_support_score": 76,
            "supports_large_paper_sets": True,
            "supports_boolean_queries": False,
        },
    },
    {
        "id": "consensus",
        "name": "Consensus",
        "primary_purpose": "AI academic search engine that answers specific scientific questions by surfacing and summarizing peer-reviewed findings.",
        "supported_research_activities": [
            "Evidence Synthesis",
            "Claim Verification",
            "Literature Discovery",
            "Question Answering",
            "Research Summary",
        ],
        "source_availability": "Indexes peer-reviewed literature (drawing on Semantic Scholar and PubMed-linked sources); freemium model with limited AI synthesis credits on the free tier.",
        "citation_capabilities": "Attaches direct study citations, study-design tags (e.g., RCT, meta-analysis), citation counts, and a Consensus Meter indicating agreement across retrieved studies.",
        "strengths": [
            "Surfaces empirical agreement or disagreement across peer-reviewed studies.",
            "Highlights study methodology quality badges to aid rapid evidence appraisal.",
            "Produces concise claim-level summaries tied directly to citations.",
        ],
        "limitations": [
            "Optimized for question-style empirical queries rather than Boolean search strings.",
            "Less effective for exploratory citation mapping or non-empirical humanities topics.",
            "Advanced synthesis and higher query volume require a paid subscription.",
        ],
        "official_website": "https://consensus.app",
        "scoring_profile": {
            "disciplines": [
                "Medicine & Health", "Social Sciences", "Education", "Natural Sciences",
                "Business & Economics", "Interdisciplinary",
            ],
            "output_formats": ["Research Summary", "Comparative Analysis", "Literature Review"],
            "research_types": [
                "Empirical", "Meta-Analysis", "Comparative", "Systematic Review", "Literature Review",
            ],
            "source_availability_score": 80,
            "citation_support_score": 79,
            "supports_large_paper_sets": False,
            "supports_boolean_queries": False,
        },
    },
    {
        "id": "researchrabbit",
        "name": "ResearchRabbit",
        "primary_purpose": "Citation-based discovery and visual literature mapping platform built around collections of seed papers.",
        "supported_research_activities": [
            "Citation Chaining",
            "Literature Mapping",
            "Related Work Discovery",
            "Reference Exploration",
            "Collection Monitoring",
        ],
        "source_availability": "Free to use for researchers; draws metadata from open scholarly indexes (such as Semantic Scholar, OpenAlex, and PubMed) with Zotero integration.",
        "citation_capabilities": "Builds interactive citation networks showing 'Earlier Work', 'Later Work', 'Similar Work', and author collaboration graphs from seed collections.",
        "strengths": [
            "Ideal for snowball sampling once a few relevant seed papers are identified.",
            "Interactive visual networks reveal research clusters and author lineages.",
            "Free access with ongoing alerts when new related papers are published.",
        ],
        "limitations": [
            "Not designed as a primary Boolean keyword search engine.",
            "Requires curated seed papers to produce useful graph recommendations.",
            "Does not extract structured study variables or summarize full-text arguments.",
        ],
        "official_website": "https://www.researchrabbitapp.com",
        "scoring_profile": {
            "disciplines": [
                "Computer Science", "Medicine & Health", "Natural Sciences", "Engineering",
                "Social Sciences", "Interdisciplinary",
            ],
            "output_formats": ["Literature Review", "Research Proposal", "Comparative Analysis"],
            "research_types": [
                "Literature Review", "Exploratory", "Survey", "Systematic Review", "Theoretical",
            ],
            "source_availability_score": 84,
            "citation_support_score": 90,
            "supports_large_paper_sets": True,
            "supports_boolean_queries": False,
        },
    },
    {
        "id": "connected_papers",
        "name": "Connected Papers",
        "primary_purpose": "Visual discovery tool that constructs a co-citation and bibliographic-coupling similarity graph around a single focal seed paper.",
        "supported_research_activities": [
            "Literature Mapping",
            "Related Work Discovery",
            "Seminal Paper Identification",
            "Citation Chaining",
        ],
        "source_availability": "Built on the Semantic Scholar corpus; provides a limited number of free graphs per month with paid plans for frequent graph creation.",
        "citation_capabilities": "Identifies 'Prior Works' (frequently cited foundational studies) and 'Derivative Works' (recent surveys and follow-up studies) via co-citation similarity.",
        "strengths": [
            "Quickly reveals foundational papers and recent surveys around a focal paper.",
            "Visual clustering helps newcomers grasp subfield structure at a glance.",
            "Requires only a single paper title, DOI, or URL to generate a graph.",
        ],
        "limitations": [
            "Anchored to one seed paper at a time rather than multi-query keyword search.",
            "Monthly free graph quota restricts heavy exploratory workflows.",
            "Does not perform citation sentiment checks or automated full-text synthesis.",
        ],
        "official_website": "https://www.connectedpapers.com",
        "scoring_profile": {
            "disciplines": [
                "Computer Science", "Natural Sciences", "Engineering", "Medicine & Health",
                "Interdisciplinary",
            ],
            "output_formats": ["Literature Review", "Research Proposal", "Research Summary"],
            "research_types": ["Exploratory", "Literature Review", "Survey", "Theoretical"],
            "source_availability_score": 78,
            "citation_support_score": 86,
            "supports_large_paper_sets": False,
            "supports_boolean_queries": False,
        },
    },
    {
        "id": "scite",
        "name": "Scite",
        "primary_purpose": "Smart Citation and research verification platform that classifies whether citing papers support, contrast, or merely mention a cited study.",
        "supported_research_activities": [
            "Citation Verification",
            "Citation Analysis",
            "Claim Verification",
            "Reference Evaluation",
            "Literature Discovery",
        ],
        "source_availability": "Commercial subscription platform (with limited free preview) analyzing full-text papers via publisher agreements and open-access repositories.",
        "citation_capabilities": "Provides Smart Citations showing Supporting, Contrasting, and Mentioning counts alongside exact citing sentence excerpts and paper section context.",
        "strengths": [
            "Evaluates claim reliability by showing if later studies supported or contradicted a paper.",
            "Displays exact citing excerpts without needing to open every citing PDF manually.",
            "Valuable for defending literature credibility in reviews and research proposals.",
        ],
        "limitations": [
            "Full Smart Citation search and dashboards require a paid subscription.",
            "Citation context is limited for journals not covered by indexing agreements.",
            "Less oriented toward broad exploratory mind-mapping than ResearchRabbit.",
        ],
        "official_website": "https://scite.ai",
        "scoring_profile": {
            "disciplines": [
                "Medicine & Health", "Natural Sciences", "Social Sciences", "Computer Science",
                "Engineering", "Business & Economics", "Interdisciplinary",
            ],
            "output_formats": [
                "Literature Review", "Comparative Analysis", "Research Proposal", "Research Summary",
            ],
            "research_types": [
                "Systematic Review", "Empirical", "Comparative", "Literature Review", "Meta-Analysis",
            ],
            "source_availability_score": 74,
            "citation_support_score": 98,
            "supports_large_paper_sets": True,
            "supports_boolean_queries": True,
        },
    },
    {
        "id": "perplexity_ai",
        "name": "Perplexity AI",
        "primary_purpose": "Conversational AI answer engine with live web retrieval and an Academic focus mode for rapid topic orientation and terminology scoping.",
        "supported_research_activities": [
            "Background Scoping",
            "Concept Exploration",
            "Query Brainstorming",
            "Research Summary",
        ],
        "source_availability": "Freemium web platform; standard queries search the live web while Academic focus targets scholarly sources with rate limits on advanced models.",
        "citation_capabilities": "Generates inline numbered source links for synthesized statements, though retrieved sources require manual verification of bibliographic metadata.",
        "strengths": [
            "Very fast for initial topic orientation, keyword discovery, and concept definitions.",
            "Useful when entering an unfamiliar interdisciplinary domain.",
            "Interactive follow-up prompting helps refine research questions quickly.",
        ],
        "limitations": [
            "Not an exhaustive bibliographic database and does not support strict systematic screening.",
            "May blend non-peer-reviewed web sources unless carefully constrained.",
            "Lacks structured citation graphs, Smart Citations, and bulk metadata export.",
        ],
        "official_website": "https://www.perplexity.ai",
        "scoring_profile": {
            "disciplines": [
                "Interdisciplinary", "Computer Science", "Business & Economics", "Law & Policy",
                "Humanities", "Education", "Social Sciences", "Engineering", "Medicine & Health",
                "Natural Sciences",
            ],
            "output_formats": ["Research Summary", "Research Proposal"],
            "research_types": ["Exploratory", "Theoretical", "Survey"],
            "source_availability_score": 76,
            "citation_support_score": 60,
            "supports_large_paper_sets": False,
            "supports_boolean_queries": False,
        },
    },
]


def get_all_tools() -> list[dict[str, Any]]:
    """Return public comparison records without internal scoring profiles."""
    public_fields = {
        "id",
        "name",
        "primary_purpose",
        "supported_research_activities",
        "source_availability",
        "citation_capabilities",
        "strengths",
        "limitations",
        "official_website",
    }
    public_tools = []
    for tool in RESEARCH_TOOLS:
        public_tool = {
            key: value for key, value in tool.items() if key in public_fields
        }
        profile = tool["scoring_profile"]
        public_tool["supports_large_paper_sets"] = profile["supports_large_paper_sets"]
        public_tool["supports_boolean_queries"] = profile["supports_boolean_queries"]
        public_tools.append(public_tool)
    return deepcopy(public_tools)


def get_tool_records_with_profiles() -> list[dict[str, Any]]:
    """Return complete tool records for internal suitability scoring."""
    return deepcopy(RESEARCH_TOOLS)
