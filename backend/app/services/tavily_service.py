import asyncio
import logging
from urllib.parse import urlsplit, urlunsplit
from tavily import AsyncTavilyClient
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


def build_research_queries(website_data: WebsiteContent) -> list[str]:
    """
    Generate concise, complementary search queries for competitor research.
    """

    title = (website_data.title or "").strip()
    description = (website_data.meta_description or "").strip()

    headings = [
        heading.strip()
        for heading in website_data.headings[:3]
        if heading and heading.strip()
    ]

    # Extract a likely brand name from the page title.
    # Example: "The AI workspace that works for you. | Notion"
    brand = title.split("|")[-1].strip() if "|" in title else title

    # Use the description and headings as product context.
    context_parts = [description, *headings]
    context = " ".join(context_parts)

    # Remove excessive whitespace and limit the context.
    context = " ".join(context.split())[:120].strip()

    if not brand and not context:
        return []

    if not brand:
        brand = context[:80]
        context = context[80:].strip()

    return [
        f'"{brand}" competitors and alternatives AI software tools',
        f'"{brand}" alternatives similar products services'
    ]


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
    website_data: WebsiteContent,
    max_results_per_query: int = 5,
    max_total_results: int = 8,
) -> list[dict]:
    """
    Execute competitor research using multiple Tavily queries.

    Searches run concurrently. Partial search failures do not
    prevent successful results from being returned.
    """

    queries = build_research_queries(website_data)

    if not queries:
        logger.warning(
            "Unable to generate competitor research queries."
        )
        return []

    search_tasks = [
        search_web(query, max_results=max_results_per_query)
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

    # Remove duplicate URLs.
    unique_results = {}

    for result in combined_results:
        url = result.get("url", "").strip()

        if not url:
            continue

        normalized_url = normalize_url(url)

        if normalized_url not in unique_results:
            unique_results[normalized_url] = result
        elif result.get("score", 0) > unique_results[normalized_url].get("score", 0):
            unique_results[normalized_url] = result

    # Sort by Tavily relevance score.
    sorted_results = sorted(
        unique_results.values(),
        key=lambda result: result.get("score", 0),
        reverse=True,
    )

    return sorted_results[:max_total_results]