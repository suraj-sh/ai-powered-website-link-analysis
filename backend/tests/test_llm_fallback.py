import pytest
from unittest.mock import AsyncMock, MagicMock
from app.schemas import (
    BrandInfo,
    CompetitorAnalysis,
    LLMAnalysisOutput,
    SEOImprovements,
    TargetAudience,
    WebsiteAnalysis,
)

from app.exceptions import (
    LLMOutputError,
    LLMProviderError,
)

from app.services import llm_service


def make_fallback_result():
    return LLMAnalysisOutput(
        brand=BrandInfo(
            name="Example Company",
            category="Project Management Software",
            summary="Provides project management software.",
        ),
        analysis=WebsiteAnalysis(
            competitor_analysis=CompetitorAnalysis(
                brand_overview=(
                    "Provides project management software."
                ),
                competitors=[],
            ),
            target_search_queries=[
                {
                    "query": f"example company query {i}",
                    "platforms": [platform],
                    "intent": "Commercial",
                    "business_relevance": "Business discovery",
                    "target_audience": "Potential customers",
                }
                for i, platform in enumerate(
                    [
                        "Google",
                        "Facebook",
                        "Instagram",
                        "LinkedIn",
                        "X",
                    ]
                )
            ],
            seo_improvements=SEOImprovements(
                primary_keyword="project management software",
                secondary_keywords=[],
                long_tail_keywords=[],
                business_keywords=[],
                title_assessment=(
                    "Could not be assessed because website "
                    "content was unavailable."
                ),
                recommended_title=(
                    "Example Company | Project Management Software"
                ),
                title_keyword="Project Management Software",
                title_structure="Brand | Category",
                meta_description_assessment=(
                    "Could not be assessed because website "
                    "content was unavailable."
                ),
                meta_description=(
                    "Explore project management software."
                ),
                supporting_content=[],
            ),
            top_services=[],
            target_audience=TargetAudience(),
        ),
    )


def test_build_fallback_analysis_prompt():
    url = "https://example.com"

    research_results = [
        {
            "title": "Example Company Overview",
            "url": "https://source.com/example",
            "content": (
                "Example Company provides project management software."
            ),
            "score": 0.95,
        }
    ]

    prompt = llm_service.build_fallback_analysis_prompt(
        url,
        research_results,
    )

    prompt_text = str(prompt)

    assert url in prompt_text
    assert "Example Company Overview" in prompt_text
    assert "project management software" in prompt_text
    assert "could not be assessed" in prompt_text.lower()


def test_fallback_prompt_does_not_use_first_party_prompt():
    prompt = llm_service.build_fallback_analysis_prompt(
        "https://example.com",
        [],
    )

    assert prompt is not llm_service.build_analysis_prompt.__globals__.get(
        "ANALYSIS_PROMPT"
    )

    assert "The target website could not be accessed" in str(prompt)


@pytest.mark.asyncio
async def test_analyze_website_from_research_success(monkeypatch):
    expected_result = make_fallback_result()

    mock_structured_llm = MagicMock()
    mock_structured_llm.ainvoke = AsyncMock(
        return_value=expected_result
    )

    monkeypatch.setattr(
        llm_service,
        "get_structured_llm",
        lambda: mock_structured_llm,
    )

    result = await llm_service.analyze_website_from_research(
        url="https://example.com",
        research_results=[
            {
                "title": "Example Company",
                "url": "https://source.com/example",
                "content": "Example Company provides software.",
                "score": 0.95,
            }
        ],
    )

    assert isinstance(result, LLMAnalysisOutput)
    assert result.brand.name == "Example Company"
    assert result.analysis.top_services == []

    mock_structured_llm.ainvoke.assert_awaited_once()


@pytest.mark.asyncio
async def test_analyze_website_from_research_without_results():
    with pytest.raises(LLMOutputError):
        await llm_service.analyze_website_from_research(
            url="https://example.com",
            research_results=[],
        )


@pytest.mark.asyncio
async def test_analyze_website_from_research_provider_failure(
    monkeypatch,
):
    mock_structured_llm = MagicMock()
    mock_structured_llm.ainvoke = AsyncMock(
        side_effect=RuntimeError("Provider unavailable")
    )

    monkeypatch.setattr(
        llm_service,
        "get_structured_llm",
        lambda: mock_structured_llm,
    )

    with pytest.raises(LLMProviderError):
        await llm_service.analyze_website_from_research(
            url="https://example.com",
            research_results=[
                {
                    "title": "Example Company",
                    "url": "https://source.com/example",
                    "content": "Example Company provides software.",
                    "score": 0.95,
                }
            ],
        )


@pytest.mark.asyncio
async def test_analyze_website_from_research_invalid_output(
    monkeypatch,
):
    mock_structured_llm = MagicMock()
    mock_structured_llm.ainvoke = AsyncMock(
        return_value={"unexpected": "response"}
    )

    monkeypatch.setattr(
        llm_service,
        "get_structured_llm",
        lambda: mock_structured_llm,
    )

    with pytest.raises(LLMOutputError):
        await llm_service.analyze_website_from_research(
            url="https://example.com",
            research_results=[
                {
                    "title": "Example Company",
                    "url": "https://source.com/example",
                    "content": "Example Company provides software.",
                    "score": 0.95,
                }
            ],
        )