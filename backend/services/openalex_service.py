"""OpenAlex paper discovery and metadata normalization."""

import time
import re
from typing import Any

import requests

OPENALEX_WORKS_URL = "https://api.openalex.org/works"
OPENALEX_FIELDS = (
    "id,title,authorships,abstract_inverted_index,publication_year,"
    "publication_date,primary_location,primary_topic,doi,cited_by_count,"
    "referenced_works_count,open_access,best_oa_location,type"
)
MAX_RESULT_LIMIT = 200
REQUEST_TIMEOUT_SECONDS = 10
MAX_RATE_LIMIT_ATTEMPTS = 3
BACKOFF_BASE_SECONDS = 0.5


class OpenAlexError(RuntimeError):
    """Base error for OpenAlex discovery failures."""


class OpenAlexTimeoutError(OpenAlexError):
    """Raised when an OpenAlex request times out."""


class OpenAlexRateLimitError(OpenAlexError):
    """Raised when OpenAlex continues rate limiting after retries."""


class OpenAlexAPIError(OpenAlexError):
    """Raised when OpenAlex returns an invalid response or request failure."""


def reconstruct_abstract(inverted_index: Any) -> str | None:
    """Reconstruct an abstract from OpenAlex's token-to-position mapping."""
    if not isinstance(inverted_index, dict) or not inverted_index:
        return None

    positioned_tokens: dict[int, list[str]] = {}
    for token, positions in inverted_index.items():
        if not isinstance(token, str) or not isinstance(positions, list):
            continue
        for position in positions:
            if isinstance(position, int) and not isinstance(position, bool) and position >= 0:
                positioned_tokens.setdefault(position, []).append(token)

    if not positioned_tokens:
        return None

    return " ".join(
        token
        for position in sorted(positioned_tokens)
        for token in positioned_tokens[position]
    ) or None


def _normalize_location(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None

    source = value.get("source")
    normalized_source = None
    if isinstance(source, dict):
        normalized_source = {
            "id": source.get("id"),
            "display_name": source.get("display_name"),
            "type": source.get("type"),
        }
    return {
        "id": value.get("id"),
        "landing_page_url": value.get("landing_page_url"),
        "pdf_url": value.get("pdf_url"),
        "source": normalized_source,
    }


def _normalize_topic(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    return {
        "id": value.get("id"),
        "display_name": value.get("display_name"),
        "score": value.get("score"),
        "subfield": value.get("subfield"),
        "field": value.get("field"),
        "domain": value.get("domain"),
    }


def _normalize_authorships(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []

    authorships = []
    for authorship in value:
        if not isinstance(authorship, dict):
            continue
        author = authorship.get("author")
        author_data = None
        if isinstance(author, dict):
            author_data = {
                "id": author.get("id"),
                "display_name": author.get("display_name"),
            }
        institutions = authorship.get("institutions")
        normalized_institutions = [
            {"id": institution.get("id"), "display_name": institution.get("display_name")}
            for institution in institutions
            if isinstance(institution, dict)
        ] if isinstance(institutions, list) else []
        authorships.append(
            {
                "author": author_data,
                "author_position": authorship.get("author_position"),
                "institutions": normalized_institutions,
            }
        )
    return authorships


def normalize_paper(work: dict[str, Any]) -> dict[str, Any]:
    """Normalize an OpenAlex work while retaining unavailable metadata as null."""
    inverted_index = work.get("abstract_inverted_index")
    return {
        "id": work.get("id"),
        "title": work.get("title"),
        "authorships": _normalize_authorships(work.get("authorships")),
        "abstract": reconstruct_abstract(inverted_index),
        "abstract_inverted_index": inverted_index if isinstance(inverted_index, dict) else None,
        "publication_year": work.get("publication_year"),
        "publication_date": work.get("publication_date"),
        "primary_location": _normalize_location(work.get("primary_location")),
        "primary_topic": _normalize_topic(work.get("primary_topic")),
        "doi": work.get("doi"),
        "cited_by_count": work.get("cited_by_count"),
        "referenced_works_count": work.get("referenced_works_count"),
        "open_access": work.get("open_access") if isinstance(work.get("open_access"), dict) else None,
        "best_oa_location": _normalize_location(work.get("best_oa_location")),
        "type": work.get("type"),
    }


def _paper_identities(paper: dict[str, Any]) -> set[str]:
    identities = set()
    openalex_id = paper.get("id")
    if isinstance(openalex_id, str) and openalex_id.strip():
        identities.add(f"id:{openalex_id.strip().lower()}")
    doi = paper.get("doi")
    if isinstance(doi, str) and doi.strip():
        normalized_doi = doi.strip().lower()
        for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
            normalized_doi = normalized_doi.removeprefix(prefix)
        identities.add(f"doi:{normalized_doi}")
    title = paper.get("title")
    year = paper.get("publication_year")
    has_doi = any(identity.startswith("doi:") for identity in identities)
    if not has_doi and isinstance(title, str) and title.strip() and year is not None:
        identities.add(f"title-year:{title.strip().casefold()}:{year}")
    return identities


def _request_page(
    *,
    search_term: str,
    start_year: int,
    end_year: int,
    per_page: int,
    cursor: str,
    timeout: float,
) -> dict[str, Any]:
    params = {
        "search": search_term,
        "filter": f"publication_year:{start_year}-{end_year}",
        "per-page": per_page,
        "cursor": cursor,
        "select": OPENALEX_FIELDS,
    }
    for attempt in range(MAX_RATE_LIMIT_ATTEMPTS):
        try:
            response = requests.get(
                OPENALEX_WORKS_URL,
                params=params,
                timeout=timeout,
            )
        except requests.Timeout as exc:
            raise OpenAlexTimeoutError("OpenAlex request timed out.") from exc
        except requests.RequestException as exc:
            raise OpenAlexAPIError("Could not reach the OpenAlex API.") from exc

        if response.status_code == 429:
            if attempt + 1 == MAX_RATE_LIMIT_ATTEMPTS:
                raise OpenAlexRateLimitError(
                    "OpenAlex rate limit persisted after retrying."
                )
            time.sleep(BACKOFF_BASE_SECONDS * (2**attempt))
            continue
        if not 200 <= response.status_code < 300:
            raise OpenAlexAPIError(
                f"OpenAlex returned HTTP status {response.status_code}."
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise OpenAlexAPIError("OpenAlex returned invalid JSON.") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
            raise OpenAlexAPIError("OpenAlex returned an invalid works response.")
        return payload

    raise OpenAlexRateLimitError("OpenAlex rate limit persisted after retrying.")


def discover_papers(
    *,
    research_topic: str,
    search_queries: list[dict[str, Any]],
    start_year: int,
    end_year: int,
    result_limit: int,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
) -> list[dict[str, Any]]:
    """Search OpenAlex using a research topic and generated queries with cursor paging."""
    if not 1 <= result_limit <= MAX_RESULT_LIMIT:
        raise ValueError(f"result_limit must be between 1 and {MAX_RESULT_LIMIT}.")

    search_terms = [research_topic]
    for item in search_queries:
        query = item.get("query") if isinstance(item, dict) else None
        if isinstance(query, str) and query.strip():
            search_terms.append(query.strip())

    unique_terms = list(dict.fromkeys(term.strip() for term in search_terms if term.strip()))
    papers: list[dict[str, Any]] = []
    seen: set[str] = set()

    for search_term in unique_terms:
        cursor = "*"
        while len(papers) < result_limit:
            payload = _request_page(
                search_term=search_term,
                start_year=start_year,
                end_year=end_year,
                per_page=min(result_limit - len(papers), MAX_RESULT_LIMIT),
                cursor=cursor,
                timeout=timeout,
            )
            for work in payload["results"]:
                if not isinstance(work, dict):
                    continue
                paper = normalize_paper(work)
                identities = _paper_identities(paper)
                if identities.intersection(seen):
                    continue
                seen.update(identities)
                papers.append(paper)
                if len(papers) == result_limit:
                    break

            metadata = payload.get("meta")
            next_cursor = metadata.get("next_cursor") if isinstance(metadata, dict) else None
            if (
                len(papers) >= result_limit
                or not isinstance(next_cursor, str)
                or not next_cursor
                or next_cursor == cursor
            ):
                break
            cursor = next_cursor

    return papers


def score_paper_relevance(
    paper: dict[str, Any],
    research_topic: str,
    keywords: list[str] | None = None,
) -> int:
    """Score the percentage of distinct research keywords found in the paper text."""
    terms = [research_topic, *(keywords or [])]
    query_words = {
        word.casefold()
        for term in terms
        if isinstance(term, str)
        for word in re.findall(r"[a-z0-9]+", term.casefold())
        if len(word) > 1
    }
    if not query_words:
        return 0

    paper_text = " ".join(
        value
        for value in (paper.get("title"), paper.get("abstract"))
        if isinstance(value, str)
    )
    paper_words = {
        word.casefold()
        for word in re.findall(r"[a-z0-9]+", paper_text.casefold())
    }
    return round(100 * len(query_words & paper_words) / len(query_words))
