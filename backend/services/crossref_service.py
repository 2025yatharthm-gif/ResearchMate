"""Basic DOI and metadata verification using the Crossref Works API."""

import re
from typing import Any
from urllib.parse import quote

import requests

CROSSREF_WORKS_URL = "https://api.crossref.org/works"
REQUEST_TIMEOUT_SECONDS = 6


def _normalize_text(value: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", value.casefold(), flags=re.UNICODE))


def _normalize_doi(value: str) -> str:
    doi = value.strip().casefold()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        doi = doi.removeprefix(prefix)
    return doi


def _crossref_year(message: dict[str, Any]) -> int | None:
    for field in ("published-print", "published-online", "issued"):
        date = message.get(field)
        date_parts = date.get("date-parts") if isinstance(date, dict) else None
        if (
            isinstance(date_parts, list)
            and date_parts
            and isinstance(date_parts[0], list)
            and date_parts[0]
            and isinstance(date_parts[0][0], int)
        ):
            return date_parts[0][0]
    return None


def verify_paper_with_crossref(paper: dict[str, Any]) -> dict[str, str]:
    """Compare available OpenAlex metadata with the Crossref record for its DOI."""
    doi_value = paper.get("doi")
    if not isinstance(doi_value, str) or not doi_value.strip():
        return {
            "status": "Unable to Verify",
            "details": "No DOI is available; this does not mean the paper is fabricated.",
        }

    doi = _normalize_doi(doi_value)
    try:
        response = requests.get(
            f"{CROSSREF_WORKS_URL}/{quote(doi, safe='')}",
            headers={"User-Agent": "ResearchMateAI/1.0 (metadata verification)"},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException:
        return {
            "status": "Unable to Verify",
            "details": "Crossref could not be reached to verify this DOI.",
        }

    if response.status_code != 200:
        return {
            "status": "Unable to Verify",
            "details": f"Crossref could not resolve this DOI (HTTP {response.status_code}).",
        }

    try:
        payload = response.json()
    except ValueError:
        return {
            "status": "Unable to Verify",
            "details": "Crossref returned invalid metadata for this DOI.",
        }

    message = payload.get("message") if isinstance(payload, dict) else None
    if not isinstance(message, dict):
        return {
            "status": "Unable to Verify",
            "details": "Crossref returned no work metadata for this DOI.",
        }

    compared: list[str] = []
    mismatches: list[str] = []
    crossref_doi = message.get("DOI")
    if isinstance(crossref_doi, str) and crossref_doi.strip():
        compared.append("DOI")
        if _normalize_doi(crossref_doi) != doi:
            mismatches.append("DOI")

    openalex_title = paper.get("title")
    crossref_titles = message.get("title")
    if (
        isinstance(openalex_title, str)
        and openalex_title.strip()
        and isinstance(crossref_titles, list)
        and crossref_titles
        and isinstance(crossref_titles[0], str)
        and crossref_titles[0].strip()
    ):
        compared.append("title")
        if _normalize_text(openalex_title) != _normalize_text(crossref_titles[0]):
            mismatches.append("title")

    openalex_authorships = paper.get("authorships")
    crossref_authors = message.get("author")
    if isinstance(openalex_authorships, list) and isinstance(crossref_authors, list):
        openalex_first = next(
            (
                authorship.get("author", {}).get("display_name")
                for authorship in openalex_authorships
                if isinstance(authorship, dict)
                and isinstance(authorship.get("author"), dict)
                and isinstance(authorship["author"].get("display_name"), str)
            ),
            None,
        )
        crossref_first = next(
            (
                author.get("family")
                for author in crossref_authors
                if isinstance(author, dict)
                and isinstance(author.get("family"), str)
            ),
            None,
        )
        if openalex_first and crossref_first:
            compared.append("first author")
            openalex_name_parts = _normalize_text(openalex_first).split()
            crossref_family = _normalize_text(crossref_first)
            if openalex_name_parts and crossref_family:
                if openalex_name_parts[-1] != crossref_family:
                    mismatches.append("first author")
            else:
                compared.remove("first author")

    openalex_year = paper.get("publication_year")
    crossref_year = _crossref_year(message)
    if (
        isinstance(openalex_year, int)
        and not isinstance(openalex_year, bool)
        and crossref_year is not None
    ):
        compared.append("publication year")
        if openalex_year != crossref_year:
            mismatches.append("publication year")

    if mismatches:
        return {
            "status": "Mismatch",
            "details": f"Crossref metadata differs for: {', '.join(mismatches)}.",
        }
    if not set(compared).difference({"DOI"}):
        return {
            "status": "Unable to Verify",
            "details": "The DOI resolves, but Crossref has no comparable title, author, or year.",
        }
    return {
        "status": "Verified",
        "details": f"Crossref DOI and available metadata match ({', '.join(compared)}).",
    }
