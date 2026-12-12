import asyncio
import json
import logging
import re
from tavily import AsyncTavilyClient
from urllib.parse import urlsplit, urlunsplit
from app.config import settings
from app.exceptions import ApplicationError
from app.schemas import WebsiteContent

logger = logging.getLogger(__name__)


def normalize_url(url: str) -> str:
    """Normalize a URL for duplicate detection."""

    parsed = urlsplit(url)

    return urlunsplit((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        parsed.path.rstrip("/"),
        parsed.query,
        "",
    ))


class TavilyConfigurationError(ApplicationError):
    """Raised when Tavily is not configured correctly."""


class TavilySearchError(ApplicationError):
    """Raised when Tavily search fails."""


def build_research_queries(
    website_data: WebsiteContent | None = None,
    *,
    url: str | None = None,
) -> list[str]:
    """
    Generate complementary competitor research queries.

    Normal mode:
        Uses extracted website metadata.

        Fallback mode:
            Uses the submitted URL when website extraction fails.
            """

    # Fallback mode: use the submitted URL.
    if website_data is None:
        if not url:
            raise ValueError(
                "Either website_data or url must be provided."
            )

        parsed_url = urlsplit(url)
        hostname = (parsed_url.hostname or "").lower()
        hostname = hostname.removeprefix("www.")

        if not hostname:
            return []

        brand = hostname.split(".")[0]

        queries = [
            (
                f'"{brand}" "{hostname}" '
                "company business overview products services"
            ),
            (
                f'"{brand}" competitors and direct alternatives '
                f'"{hostname}"'
            ),
            (
                f'"{brand}" similar companies products services '
                "market alternatives"
            ),
        ]

        logger.info(
            "Generated URL-only research queries | "
            "Hostname: %s | Queries: %s",
            hostname,
            queries,
        )

        return queries

    # Normal mode: use extracted website metadata.
    title = (website_data.title or "").strip()

    description = " ".join(
        (website_data.meta_description or "").split()
    )[:180].strip()

    # Extract the likely brand from the page title.
    brand = ""

    if title:
        separators = ["|", " - ", " — ", " – ", ":"]

        for separator in separators:
            if separator in title:
                parts = [
                    part.strip()
                    for part in title.split(separator)
                    if part.strip()
                ]

                if len(parts) >= 2:
                    brand = min(parts, key=len)
                    break

        if not brand:
            brand = title

    # Clean and deduplicate headings.
    headings = [
        " ".join(heading.split())
        for heading in website_data.headings
        if heading and heading.strip()
    ]

    headings = list(dict.fromkeys(headings))[:4]

    # Use the hostname only when other meaningful context exists.
    if not brand and (description or headings):
        hostname = (
            urlsplit(website_data.url).hostname or ""
        ).lower()

        brand = hostname.removeprefix("www.").split(".")[0]

    if not brand:
        logger.warning(
            "Unable to identify a brand for competitor research."
        )
        return []

    # Build business context from available metadata.
    if description:
        context = description
    elif headings:
        context = " ".join(headings)
    else:
        context = title

    if not context:
        return []

    queries = [
        f'"{brand}" competitors and alternatives "{context}"',
        (
            f'"{brand}" alternatives similar products services '
            f'"{context}"'
        ),
    ]

    logger.info(
        "Generated competitor research queries | "
        "Brand: %s | Context: %s | Queries: %s",
        brand,
        context,
        queries,
    )

    return queries


async def search_web(query: str, max_results: int = 5) -> list[dict]:
    """
    Search the web using Tavily and return relevant results.
    """

    if not settings.tavily_api_key:
        raise TavilyConfigurationError(
            "Tavily API key is not configured."
        )

    api_key = settings.tavily_api_key.get_secret_value()

    try:
        client = AsyncTavilyClient(api_key=api_key)

        response = await client.search(
            query=query,
            search_depth="basic",
            max_results=max_results,
            include_answer=False,
            include_raw_content=False,
        )

        results = response.get("results", [])

        return [
            {
                "title": result.get("title", ""),
                "url": result.get("url", ""),
                "content": result.get("content", ""),
                "score": result.get("score", 0.0),
            }
            for result in results
        ]

    except Exception as exc:
        logger.exception("Tavily search failed.")
        raise TavilySearchError(
            "Unable to retrieve web search results."
        ) from exc


async def research_competitors(
    website_data: WebsiteContent | None = None,
    max_results_per_query: int = 5,
    max_total_results: int = 8,
    *,
    url: str | None = None,
) -> list[dict]:
    """
    Execute competitor research using multiple Tavily queries.

    Supports both extracted website content and URL-only fallback.

    Searches run concurrently. Partial search failures do not
    prevent successful results from being returned.
    """

    queries = build_research_queries(
        website_data,
        url=url,
    )

    if not queries:
        logger.warning(
            "Unable to generate competitor research queries."
        )
        return []

    search_tasks = [
        search_web(
            query,
            max_results=max_results_per_query,
        )
        for query in queries
    ]

    search_responses = await asyncio.gather(
        *search_tasks,
        return_exceptions=True,
    )

    combined_results = []

    for response in search_responses:
        if isinstance(response, Exception):
            logger.warning(
                "A competitor research query failed: %s",
                response,
            )
            continue

        combined_results.extend(response)

        logger.info(
            "TAVILY RESULTS:\n%s",
            json.dumps(
                response,
                indent=2,
                ensure_ascii=False,
            ),
        )

    # Deduplicate results by normalized URL.
    unique_results = {}

    for result in combined_results:
        result_url = (result.get("url") or "").strip()

        if not result_url:
            continue

        normalized_url = normalize_url(result_url)

        if normalized_url not in unique_results:
            unique_results[normalized_url] = result

        elif (
            result.get("score", 0)
            > unique_results[normalized_url].get("score", 0)
        ):
            unique_results[normalized_url] = result

    # Sort by Tavily relevance score.
    sorted_results = sorted(
        unique_results.values(),
        key=lambda result: result.get("score", 0),
        reverse=True,
    )

    return sorted_results[:max_total_results]


async def discover_competitor_website(
    competitor_name: str,
    competitor_context: str = "",
    target_market: list[str] | None = None,
) -> str | None:
    """
    Discover and corroborate a competitor's probable official website.

    Stage 1: Extract candidate websites from Tavily company information.
    Stage 2: Check whether pages on each candidate domain match both
    the competitor's name and its business/product context.

    Returns None when the candidate identity is ambiguous.
    """
    competitor_name = " ".join(competitor_name.split()).strip()
    competitor_context = " ".join(competitor_context.split()).strip()

    target_market = target_market or []
    market_context = " ".join(
        market.strip()
        for market in target_market
        if market and market.strip()
    )

    if not competitor_name or not competitor_context:
        return None

    ignored_tokens = {
        "inc", "llc", "ltd", "limited", "corp",
        "corporation", "company", "co", "group",
        "the", "and", "for", "with", "from",
        "that", "this", "its", "their", "which",
        "into", "they", "them", "are", "was",
        "has", "have", "been", "being", "offers",
        "offering", "provides", "provider", "known",
        "focused", "focus", "based", "designed",
        "developed", "serves", "serving",
    }

    name_tokens = [
        token
        for token in re.findall(
            r"[a-z0-9]+",
            competitor_name.casefold(),
        )
        if token not in ignored_tokens
    ]

    context_tokens = {
        token
        for token in re.findall(
            r"[a-z0-9]+",
            competitor_context.casefold(),
        )
        if len(token) >= 4 and token not in ignored_tokens
    }

    # Avoid making a domain decision without useful context.
    if not name_tokens or len(context_tokens) < 2:
        logger.info(
            "Insufficient identity context for: %s",
            competitor_name,
        )
        return None

    # Stage 1: Discover candidate domains.
    query = (
        f'"{competitor_name}" official website '
        f'{market_context} '
        f'{competitor_context[:200]}'
    )

    try:
        results = await search_web(query, max_results=5)
    except TavilySearchError:
        logger.warning(
            "Website discovery failed for: %s",
            competitor_name,
        )
        return None

    logger.info(
        "WEBSITE DISCOVERY RESULTS | Competitor: %s | Results: %s",
        competitor_name,
        json.dumps(results, indent=2, ensure_ascii=False),
    )


    candidate_urls = []

    for result in results:
        content = result.get("content", "") or ""
        title = result.get("title", "") or ""
        result_url = result.get("url", "") or ""

        # Pattern 1: Website: example.com
        # Also handles:
        # - Website: example.com
        # - Website
        #   example.com
        website_pattern = (
            r"^\s*[-*•]?\s*Website\s*:?\s*"
            r"(https?://\S+|[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+)"
        )

        # Pattern 2: | Official Language Site | example.com
        language_site_pattern = (
            r"^\s*\|\s*Official Language Site\s*\|\s*(\S+)"
        )

        # Pattern 3: The official website of Competitor is example.com
        official_website_pattern = (
            r"official website\s+(?:of\s+[^.\n]{1,100}?\s+)?"
            r"(?:is|:)\s*(https?://[^\s]+|[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})"
        )

        # Pattern 4: Bare domains mentioned in prose
        domain_pattern = (
            r"(?<![@\w-])"
            r"(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}"
            r"(?![\w-])"
        )

        for pattern in (
            website_pattern,
            language_site_pattern,
            official_website_pattern,
            domain_pattern,
        ):
            matches = re.findall(
                pattern,
                content,
                flags=re.IGNORECASE | re.MULTILINE,
            )

            logger.info(
                "DOMAIN EXTRACTION DEBUG | Competitor: %s | Pattern: %s | Matches: %s",
                competitor_name,
                pattern,
                matches,
            )

            for candidate in matches:
                candidate = candidate.strip().rstrip(".,;)")

                if not candidate.startswith(("http://", "https://")):
                    candidate = f"https://{candidate}"

                parsed = urlsplit(candidate)

                if (
                    parsed.scheme not in {"http", "https"}
                    or not parsed.hostname
                    or parsed.username
                    or parsed.password
                ):
                    continue

                hostname = parsed.hostname.lower().removeprefix("www.")
                compact_hostname = re.sub(r"[^a-z0-9]", "", hostname)

                logger.info(
                    "DOMAIN VALIDATION DEBUG | Competitor: %s | "
                    "Candidate: %s | Hostname: %s | Tokens: %s",
                    competitor_name,
                    candidate,
                    compact_hostname,
                    name_tokens,
                )

                if all(token in compact_hostname for token in name_tokens):
                    candidate_urls.append(f"https://{hostname}")

        # Also consider a direct result URL when its title identifies
        # the competitor. Stage 2 will still need to corroborate it.
        title_lower = title.casefold()

        if all(token in title_lower for token in name_tokens) and result_url:
            parsed = urlsplit(result_url)

            if (
                parsed.scheme in {"http", "https"}
                and parsed.hostname
                and not parsed.username
                and not parsed.password
            ):
                hostname = parsed.hostname.lower().removeprefix("www.")
                compact_hostname = re.sub(r"[^a-z0-9]", "", hostname)

                if all(token in compact_hostname for token in name_tokens):
                    candidate_urls.append(f"https://{hostname}")

    # Remove duplicate candidates while preserving order.
    candidate_urls = list(dict.fromkeys(candidate_urls))

    # Prefer consumer-facing domains over corporate/investor subdomains.
    # Root domains naturally rank ahead of subdomains, while legitimate
    # regional/storefront subdomains remain eligible for Stage 2 checks.
    corporate_subdomain_labels = {
        "corp",
        "corporate",
        "company",
        "investor",
        "investors",
        "ir",
        "press",
        "media",
        "newsroom",
    }

    def candidate_priority(candidate_url: str) -> tuple[int, int]:
        hostname = (urlsplit(candidate_url).hostname or "").lower()
        labels = hostname.split(".")
        is_corporate_subdomain = any(
            label in corporate_subdomain_labels
            for label in labels[:-2]
        )

        # Non-corporate domains first; within each group, prefer fewer
        # subdomain levels. Stable sorting preserves discovery order on ties.
        return (int(is_corporate_subdomain), len(labels))

    candidate_urls.sort(key=candidate_priority)

    async def corroborate_candidates(
        candidates: list[str],
    ) -> str | None:
        for candidate_url in candidates:
            candidate_host = urlsplit(candidate_url).hostname

            try:
                corroboration_results = await search_web(
                    f'site:{candidate_host} "{competitor_name}" '
                    f'{market_context} {competitor_context[:200]}',
                    max_results=5,
                )
            except TavilySearchError:
                logger.warning(
                    "Website corroboration failed for: %s | Candidate: %s",
                    competitor_name,
                    candidate_url,
                )
                continue

            for result in corroboration_results:
                result_url = (result.get("url") or "").strip()

                logger.info(
                    "STAGE 2 DEBUG | Competitor: %s | "
                    "Candidate: %s | Result URL: %s | Title: %s",
                    competitor_name,
                    candidate_url,
                    result_url,
                    result.get("title", ""),
                )

                if not result_url:
                    continue

                parsed_result = urlsplit(result_url)

                if not parsed_result.hostname:
                    continue

                result_host = (
                    parsed_result.hostname.lower().removeprefix("www.")
                )

                logger.info(
                    "STAGE 2 HOST DEBUG | Candidate host: %s | "
                    "Result host: %s",
                    candidate_host,
                    result_host,
                )

                if result_host != candidate_host:
                    continue

                result_text = " ".join([
                    result.get("title") or "",
                    result.get("content") or "",
                ]).casefold()

                logger.info(
                    "STAGE 2 NAME DEBUG | Competitor: %s | "
                    "Name tokens: %s | Result text contains tokens: %s",
                    competitor_name,
                    name_tokens,
                    {
                        token: token in result_text
                        for token in name_tokens
                    },
                )

                if not all(
                    token in result_text
                    for token in name_tokens
                ):
                    continue

                context_matches = {
                    token
                    for token in context_tokens
                    if token in result_text
                }

                logger.info(
                    "STAGE 2 CONTEXT DEBUG | Competitor: %s | "
                    "Candidate: %s | Matched tokens: %s | Required: 2",
                    competitor_name,
                    candidate_url,
                    sorted(context_matches),
                )

                if len(context_matches) < 2:
                    continue

                logger.info(
                    "Competitor website corroborated | "
                    "Competitor: %s | Website: %s | "
                    "Context matches: %s",
                    competitor_name,
                    candidate_url,
                    sorted(context_matches),
                )

                return candidate_url

        return None

    # First attempt: verify candidates from the initial search.
    verified_url = await corroborate_candidates(candidate_urls)

    if verified_url:
        return verified_url

    logger.info(
        "Initial candidates failed corroboration. "
        "Trying fallback search for: %s",
        competitor_name,
    )

    # Second attempt: fallback search.
    fallback_query = (
        f'"{competitor_name}" official website '
        f'{market_context}'
    )

    try:
        fallback_results = await search_web(
            fallback_query,
            max_results=5,
        )
    except TavilySearchError:
        logger.warning(
            "Fallback website search failed for: %s",
            competitor_name,
        )
        fallback_results = []

    fallback_candidate_urls = []

    for result in fallback_results:
        title = (result.get("title") or "").casefold()
        result_url = (result.get("url") or "").strip()

        if not result_url:
            continue

        if not all(token in title for token in name_tokens):
            continue

        parsed = urlsplit(result_url)

        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username
            or parsed.password
        ):
            continue

        hostname = parsed.hostname.lower().removeprefix("www.")
        compact_hostname = re.sub(r"[^a-z0-9]", "", hostname)

        if all(token in compact_hostname for token in name_tokens):
            fallback_candidate_urls.append(f"https://{hostname}")

    fallback_candidate_urls = list(
        dict.fromkeys(fallback_candidate_urls)
    )

    # Do not repeat candidates already checked in the initial attempt.
    fallback_candidate_urls = [
        url for url in fallback_candidate_urls
        if url not in candidate_urls
    ]

    fallback_candidate_urls.sort(key=candidate_priority)

    logger.info(
        "FALLBACK WEBSITE CANDIDATES | Competitor: %s | Candidates: %s",
        competitor_name,
        fallback_candidate_urls,
    )

    verified_url = await corroborate_candidates(fallback_candidate_urls)

    if verified_url:
        return verified_url

    logger.info(
        "No sufficiently corroborated website found for: %s",
        competitor_name,
    )

    return None