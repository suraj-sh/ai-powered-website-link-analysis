import pytest
from pydantic import SecretStr
from app.config import settings
from app.services import tavily_service
from app.schemas import WebsiteContent
from app.services.tavily_service import build_research_queries
from unittest.mock import AsyncMock, Mock


@pytest.mark.asyncio
async def test_search_web_success(monkeypatch):
    """Verify that successful Tavily results are returned correctly."""

    mock_response = {
        "results": [
            {
                "title": "Example Competitor",
                "url": "https://example.com",
                "content": "Example competitor description.",
                "score": 0.95,
            }
        ]
    }

    mock_client = Mock()
    mock_client.search = AsyncMock(return_value=mock_response)

    monkeypatch.setattr(
        settings,
        "tavily_api_key",
        SecretStr("test-api-key"),
    )

    monkeypatch.setattr(
        tavily_service,
        "AsyncTavilyClient",
        lambda api_key: mock_client,
    )

    results = await tavily_service.search_web(
        query="competitors of Example Brand"
    )

    assert len(results) == 1
    assert results[0]["title"] == "Example Competitor"
    assert results[0]["url"] == "https://example.com"
    assert results[0]["score"] == 0.95

    mock_client.search.assert_awaited_once()


@pytest.mark.asyncio
async def test_search_web_without_api_key(monkeypatch):
    """Verify that missing Tavily configuration raises an error."""

    monkeypatch.setattr(
        settings,
        "tavily_api_key",
        None,
    )

    with pytest.raises(
        tavily_service.TavilyConfigurationError
    ):
        await tavily_service.search_web(
            query="example search"
        )


@pytest.mark.asyncio
async def test_search_web_api_failure(monkeypatch):
    """Verify that Tavily failures are converted into application errors."""

    mock_client = Mock()
    mock_client.search = AsyncMock(
        side_effect=RuntimeError("Simulated API failure")
    )

    monkeypatch.setattr(
        settings,
        "tavily_api_key",
        SecretStr("test-api-key"),
    )

    monkeypatch.setattr(
        tavily_service,
        "AsyncTavilyClient",
        lambda api_key: mock_client,
    )

    with pytest.raises(tavily_service.TavilySearchError):
        await tavily_service.search_web(
            query="example search"
        )


def test_build_research_queries_with_complete_metadata():
    website_data = WebsiteContent(
        url="https://example.com",
        title="Project Management Software",
        meta_description="Tools for managing teams and projects.",
        headings=["Task Management", "Team Collaboration"],
        content="Example website content.",
    )

    queries = build_research_queries(website_data)

    assert len(queries) == 2
    assert "Project Management Software" in queries[0]
    assert "competitors and alternatives" in queries[0]
    assert "alternatives similar products services" in queries[1]


def test_build_research_queries_without_title():
    website_data = WebsiteContent(
        url="https://example.com",
        meta_description="Online accounting software for small businesses.",
        content="Example website content.",
    )

    queries = build_research_queries(website_data)

    assert len(queries) == 2
    assert "Online accounting software" in queries[0]


def test_build_research_queries_without_metadata():
    website_data = WebsiteContent(
        url="https://example.com",
        content="Example website content.",
    )

    queries = build_research_queries(website_data)

    assert queries == []


def test_build_research_queries_extracts_brand_from_title():
    website_data = WebsiteContent(
        url="https://notion.so",
        title="The AI workspace that works for you | Notion",
        content="Example website content.",
    )

    queries = build_research_queries(website_data)

    assert len(queries) == 2
    assert '"Notion"' in queries[0]
    assert '"Notion"' in queries[1]


def test_build_research_queries_without_title_or_description():
    website_data = WebsiteContent(
        url="https://example.com",
        headings=[
            "Team Collaboration",
            "Task Management",
            "Project Tracking",
        ],
        content="Example website content.",
    )

    queries = build_research_queries(website_data)

    assert len(queries) == 2
    assert '"Team Collaboration Task Management Project Tracking"' in queries[0]


def test_build_research_queries_with_whitespace_metadata():
    website_data = WebsiteContent(
        url="https://example.com",
        title="   ",
        meta_description="   ",
        headings=["   ", ""],
        content="Example website content.",
    )

    queries = build_research_queries(website_data)

    assert queries == []



@pytest.mark.asyncio
async def test_research_competitors_aggregates_and_ranks_results(monkeypatch):
    website_data = WebsiteContent(
        url="https://example.com",
        title="Example Brand",
        content="Example website content.",
    )

    search_results = [
        [
            {
                "title": "Competitor A",
                "url": "https://competitor-a.com",
                "content": "First result.",
                "score": 0.80,
            },
            {
                "title": "Competitor B",
                "url": "https://competitor-b.com/",
                "content": "Second result.",
                "score": 0.90,
            },
        ],
        [
            {
                "title": "Competitor A Updated",
                "url": "https://competitor-a.com/",
                "content": "Higher scoring duplicate.",
                "score": 0.95,
            },
            {
                "title": "Competitor C",
                "url": "https://competitor-c.com",
                "content": "Third result.",
                "score": 0.70,
            },
        ],
    ]

    mock_search = AsyncMock(side_effect=search_results)
    monkeypatch.setattr(
        tavily_service,
        "search_web",
        mock_search,
    )

    results = await tavily_service.research_competitors(
        website_data,
        max_total_results=2,
    )

    assert len(results) == 2
    assert results[0]["title"] == "Competitor A Updated"
    assert results[0]["score"] == 0.95
    assert results[1]["title"] == "Competitor B"

    mock_search.assert_awaited()
    assert mock_search.await_count == 2



@pytest.mark.asyncio
async def test_research_competitors_handles_partial_search_failure(monkeypatch):
    website_data = WebsiteContent(
        url="https://example.com",
        title="Example Brand",
        content="Example website content.",
    )

    successful_results = [
        {
            "title": "Competitor A",
            "url": "https://competitor-a.com",
            "content": "Competitor description.",
            "score": 0.90,
        }
    ]

    mock_search = AsyncMock(
        side_effect=[
            successful_results,
            tavily_service.TavilySearchError("Search failed"),
        ]
    )

    monkeypatch.setattr(
        tavily_service,
        "search_web",
        mock_search,
    )

    results = await tavily_service.research_competitors(website_data)

    assert len(results) == 1
    assert results[0]["title"] == "Competitor A"



@pytest.mark.asyncio
async def test_research_competitors_without_queries(monkeypatch):
    website_data = WebsiteContent(
        url="https://example.com",
        title=" ",
        meta_description=" ",
        headings=[" "],
        content="Example website content.",
    )

    mock_search = AsyncMock()
    monkeypatch.setattr(
        tavily_service,
        "search_web",
        mock_search,
    )

    results = await tavily_service.research_competitors(website_data)

    assert results == []
    mock_search.assert_not_awaited()


def test_build_research_queries_with_url_only():
    queries = build_research_queries(
        url="https://www.notion.so"
    )

    assert len(queries) == 3

    # Business identification
    assert '"notion"' in queries[0]
    assert "business overview" in queries[0]

    # Competitor discovery
    assert "competitors" in queries[1]
    assert "alternatives" in queries[1]

    # Market discovery
    assert "similar companies" in queries[2]
    assert "market" in queries[2]


def test_build_research_queries_without_website_data_or_url():
    with pytest.raises(ValueError):
        build_research_queries()


def test_build_research_queries_without_website_data():
    queries = build_research_queries(
        url="https://www.example.com/about"
    )

    assert len(queries) == 3
    assert '"example.com"' in queries[0]
    assert '"example"' in queries[1]
    assert "competitors and direct alternatives" in queries[1]


def test_build_research_queries_rejects_missing_inputs():
    with pytest.raises(ValueError):
        build_research_queries()


@pytest.mark.asyncio
async def test_research_competitors_supports_url_only(monkeypatch):
    mock_search = AsyncMock(
        side_effect=[
            [
                {
                    "title": "Example Company Overview",
                    "url": "https://source-one.com/article",
                    "content": "Example company provides software.",
                    "score": 0.95,
                }
            ],
            [
                {
                    "title": "Example Competitors",
                    "url": "https://source-two.com/article",
                    "content": "Alternative software providers.",
                    "score": 0.90,
                }
            ],
            [
                {
                    "title": "Example Market",
                    "url": "https://source-three.com/article",
                    "content": "Companies in the same market.",
                    "score": 0.85,
                }
            ],
        ]
    )

    monkeypatch.setattr(
        tavily_service,
        "search_web",
        mock_search,
    )

    results = await tavily_service.research_competitors(
        url="https://example.com"
    )

    assert len(results) == 3
    assert results[0]["score"] == 0.95
    assert mock_search.await_count == 3