import pytest
from unittest.mock import AsyncMock
from app.schemas import AnalysisResponse, WebsiteContent
from app.services.analysis_service import run_link_analysis
from app.schemas import (BrandInfo, Competitor, CompetitorAnalysis, LLMAnalysisOutput,
                         CompetitorSource, SEOImprovements, ServiceInfo, TargetAudience, WebsiteAnalysis,
)
from app.services.analysis_service import validate_competitor_evidence, validate_service_evidence


def build_test_result(
    service: ServiceInfo,
    competitors: list[Competitor] | None = None,
) -> LLMAnalysisOutput:
    """
    Build a valid LLM response containing the service
    and competitors we want to test.
    """

    return LLMAnalysisOutput(
        brand=BrandInfo(
            name="Test Company",
            category="Software Development",
            summary="A software development company.",
        ),
        analysis=WebsiteAnalysis(
            competitor_analysis=CompetitorAnalysis(
                brand_overview="A software development company.",
                competitors=competitors or [],
            ),
            target_search_queries=[
                {
                    "query": f"software development query {i}",
                    "platforms": [platform],
                    "intent": "Commercial",
                    "business_relevance": "Relevant to the business",
                    "target_audience": "Business owners",
                }
                for i, platform in enumerate(
                    ["Google", "Facebook", "Instagram", "LinkedIn", "X"]
                )
            ],
            seo_improvements=SEOImprovements(
                primary_keyword="software development",
                secondary_keywords=["web development"],
                long_tail_keywords=["custom software development services"],
                business_keywords=["software company"],
                title_assessment=(
                    "The existing title is relevant to the software development business."
                ),
                recommended_title="Test Company | Software Development",
                title_keyword="Software Development",
                title_structure="Brand | Service",
                meta_description_assessment=(
                    "The existing meta description clearly describes the services."
                ),
                meta_description="Software development services.",
                supporting_content=["Case studies", "Service pages"],
            ),
            top_services=[
                service.model_copy(deep=True)
                for _ in range(5)
            ],
            target_audience=TargetAudience(),
        ),
    )

def make_service(
    basis: str,
    evidence: str | None,
) -> ServiceInfo:

    return ServiceInfo(
        service_name="Cloud Migration",
        description="Cloud migration services.",
        target_industry="Technology",
        target_customer="Businesses",
        main_benefit="Scalability",
        identification_basis=basis,
        source_evidence=evidence,
    )


def make_competitor(
    name: str,
    evidence_type: str,
    sources: list[CompetitorSource] | None = None,
) -> Competitor:

    return Competitor(
        name=name,
        website=None,
        overview=f"{name} provides software-related products.",
        strengths=["Established product offering"],
        weaknesses_or_gaps=["Limited differentiation"],
        reason_for_relevance="Targets a similar customer segment.",
        evidence_type=evidence_type,
        sources=sources or [],
    )


def make_competitor_source(
    title: str,
    url: str,
    supporting_evidence: str,
) -> CompetitorSource:

    return CompetitorSource(
        title=title,
        url=url,
        supporting_evidence=supporting_evidence,
    )


def test_valid_explicit_evidence():

    service = make_service(
        basis="explicitly_mentioned",
        evidence="We provide cloud migration services",
    )

    result = build_test_result(service)

    validated = validate_service_evidence(
        result,
        "Our company says: We provide cloud migration services.",
    )

    assert len(validated.analysis.top_services) == 5

    for service in validated.analysis.top_services:
        assert service.identification_basis == "explicitly_mentioned"
        assert service.source_evidence == (
            "We provide cloud migration services"
        )


def test_invalid_explicit_evidence():

    service = make_service(
        basis="explicitly_mentioned",
        evidence="We provide cloud migration services",
    )

    result = build_test_result(service)

    validated = validate_service_evidence(
        result,
        "We provide website design and maintenance.",
    )

    assert len(validated.analysis.top_services) == 5

    for service in validated.analysis.top_services:
        assert service.identification_basis == "inferred"
        assert service.source_evidence is None


def test_inferred_service_clears_evidence():

    service = make_service(
        basis="inferred",
        evidence="Cloud migration services",
    )

    result = build_test_result(service)

    validated = validate_service_evidence(
        result,
        "Cloud migration services are not mentioned here.",
    )

    assert len(validated.analysis.top_services) == 5

    for service in validated.analysis.top_services:
        assert service.identification_basis == "inferred"
        assert service.source_evidence is None


def test_ai_suggested_competitors_remain_unchanged():

    competitors = [
        make_competitor("Competitor A", "ai_suggested"),
    ]

    result = build_test_result(
        make_service("inferred", None),
        competitors,
    )

    validated = validate_competitor_evidence(result)

    validated_competitors = (
        validated.analysis.competitor_analysis.competitors
    )

    assert validated_competitors[0].evidence_type == "ai_suggested"


def test_competitor_details_are_preserved():

    competitor = make_competitor(
        "Competitor A",
        "researched",
    )

    result = build_test_result(
        make_service("inferred", None),
        [competitor],
    )

    validated = validate_competitor_evidence(result)

    validated_competitor = (
        validated.analysis.competitor_analysis.competitors[0]
    )

    assert validated_competitor.name == competitor.name
    assert validated_competitor.overview == competitor.overview
    assert validated_competitor.strengths == competitor.strengths
    assert (
        validated_competitor.weaknesses_or_gaps
        == competitor.weaknesses_or_gaps
    )
    assert (
        validated_competitor.reason_for_relevance
        == competitor.reason_for_relevance
    )
    assert validated_competitor.evidence_type == "ai_suggested"


@pytest.mark.asyncio
async def test_run_link_analysis_applies_both_validations(monkeypatch):

    # Arrange: Create an explicit service with invalid evidence.
    service = make_service(
        basis="explicitly_mentioned",
        evidence="This statement does not exist on the website.",
    )

    # Arrange: Create a competitor incorrectly marked as researched.
    competitor = make_competitor(
        "Competitor A",
        "researched",
    )

    llm_result = build_test_result(
        service,
        [competitor],
    )

    website_data = WebsiteContent(
        url="https://example.com",
        title="Test Company",
        meta_description="Test company website.",
        headings=["About Us"],
        content="We provide website development services.",
    )

    # Mock website extraction and LLM analysis.
    mock_extract = AsyncMock(return_value=website_data)
    mock_analyze = AsyncMock(return_value=llm_result)
    mock_research = AsyncMock(return_value=[])

    monkeypatch.setattr(
        "app.services.analysis_service.extract_website",
        mock_extract,
    )

    monkeypatch.setattr(
        "app.services.analysis_service.analyze_website",
        mock_analyze,
    )

    monkeypatch.setattr(
        "app.services.analysis_service.research_competitors",
        mock_research,
    )

    # Act: Execute the complete analysis workflow.
    response = await run_link_analysis("https://example.com")

    # Assert: Website extraction and LLM analysis were called.
    mock_research.assert_awaited_once_with(website_data)

    mock_analyze.assert_awaited_once_with(
        website_data,
        [],
    )

    # Assert: Service evidence was validated.
    for service in response.analysis.top_services:
        assert service.identification_basis == "inferred"
        assert service.source_evidence is None

    # Assert: Competitor evidence was validated.
    competitors = response.analysis.competitor_analysis.competitors

    assert len(competitors) == 1
    assert competitors[0].evidence_type == "ai_suggested"

    # Assert: Final response has the expected structure.
    assert isinstance(response, AnalysisResponse)
    assert response.success is True
    assert response.website == "https://example.com"


def test_valid_competitor_evidence_is_preserved():

    source = make_competitor_source(
        title="Cloud Services Market Report",
        url="https://example.com/competitor-report",
        supporting_evidence=(
            "The company provides cloud migration "
            "and infrastructure management services."
        ),
    )

    competitor = make_competitor(
        "Competitor A",
        "researched",
        [source],
    )

    result = build_test_result(
        make_service("inferred", None),
        [competitor],
    )

    research_results = [
        {
            "title": "Cloud Services Market Report",
            "url": "https://example.com/competitor-report",
            "content": (
                "The company provides cloud migration "
                "and infrastructure management services. "
                "It also offers consulting."
            ),
            "score": 0.95,
        }
    ]

    validated = validate_competitor_evidence(
        result,
        research_results,
    )

    validated_competitor = (
        validated.analysis.competitor_analysis.competitors[0]
    )

    assert validated_competitor.evidence_type == "researched"
    assert len(validated_competitor.sources) == 1
    assert validated_competitor.sources[0].url == (
        "https://example.com/competitor-report"
    )
    assert validated_competitor.sources[0].title == (
        "Cloud Services Market Report"
    )
    assert validated_competitor.website is None


def test_competitor_with_unknown_source_url_is_ai_suggested():

    source = make_competitor_source(
        title="Unknown Report",
        url="https://unknown.com/report",
        supporting_evidence="The company provides cloud services.",
    )

    competitor = make_competitor(
        "Competitor A",
        "researched",
        [source],
    )

    result = build_test_result(
        make_service("inferred", None),
        [competitor],
    )

    research_results = [
        {
            "title": "Cloud Services Report",
            "url": "https://example.com/report",
            "content": "The company provides cloud services.",
            "score": 0.90,
        }
    ]

    validated = validate_competitor_evidence(
        result,
        research_results,
    )

    validated_competitor = (
        validated.analysis.competitor_analysis.competitors[0]
    )

    assert validated_competitor.evidence_type == "ai_suggested"
    assert validated_competitor.sources == []


def test_competitor_with_invalid_supporting_evidence_is_ai_suggested():

    source = make_competitor_source(
        title="Cloud Services Report",
        url="https://example.com/report",
        supporting_evidence=(
            "The company is the largest cloud provider in India."
        ),
    )

    competitor = make_competitor(
        "Competitor A",
        "researched",
        [source],
    )

    result = build_test_result(
        make_service("inferred", None),
        [competitor],
    )

    research_results = [
        {
            "title": "Cloud Services Report",
            "url": "https://example.com/report",
            "content": "The company provides cloud migration services.",
            "score": 0.90,
        }
    ]

    validated = validate_competitor_evidence(
        result,
        research_results,
    )

    validated_competitor = (
        validated.analysis.competitor_analysis.competitors[0]
    )

    assert validated_competitor.evidence_type == "ai_suggested"
    assert validated_competitor.sources == []


def test_competitor_keeps_only_valid_sources():

    valid_source = make_competitor_source(
        title="Valid Report",
        url="https://example.com/valid",
        supporting_evidence="The company offers cloud migration services.",
    )

    invalid_source = make_competitor_source(
        title="Invalid Report",
        url="https://example.com/invalid",
        supporting_evidence="The company has 90 percent market share.",
    )

    competitor = make_competitor(
        "Competitor A",
        "researched",
        [valid_source, invalid_source],
    )

    result = build_test_result(
        make_service("inferred", None),
        [competitor],
    )

    research_results = [
        {
            "title": "Valid Report",
            "url": "https://example.com/valid",
            "content": "The company offers cloud migration services.",
            "score": 0.95,
        },
        {
            "title": "Invalid Report",
            "url": "https://example.com/invalid",
            "content": "The company offers infrastructure consulting.",
            "score": 0.85,
        },
    ]

    validated = validate_competitor_evidence(
        result,
        research_results,
    )

    validated_competitor = (
        validated.analysis.competitor_analysis.competitors[0]
    )

    assert validated_competitor.evidence_type == "researched"
    assert len(validated_competitor.sources) == 1
    assert validated_competitor.sources[0].url == (
        "https://example.com/valid"
    )


def test_competitors_without_research_results_are_ai_suggested():

    competitor = make_competitor(
        "Competitor A",
        "researched",
        [
            make_competitor_source(
                "Some Report",
                "https://example.com/report",
                "The company offers cloud services.",
            )
        ],
    )

    result = build_test_result(
        make_service("inferred", None),
        [competitor],
    )

    validated = validate_competitor_evidence(
        result,
        research_results=[],
    )

    validated_competitor = (
        validated.analysis.competitor_analysis.competitors[0]
    )

    assert validated_competitor.evidence_type == "ai_suggested"
    assert validated_competitor.sources == []
    assert validated_competitor.website is None


@pytest.mark.asyncio
async def test_run_link_analysis_continues_when_tavily_fails(
    monkeypatch,
):
    # Arrange
    competitor = make_competitor(
        "Competitor A",
        "researched",
    )

    llm_result = build_test_result(
        make_service("inferred", None),
        [competitor],
    )

    website_data = WebsiteContent(
        url="https://example.com",
        title="Test Company",
        meta_description="Test company website.",
        headings=["About Us"],
        content="We provide website development services.",
    )

    mock_extract = AsyncMock(return_value=website_data)

    mock_research = AsyncMock(
        side_effect=RuntimeError("Tavily service unavailable")
    )

    mock_analyze = AsyncMock(return_value=llm_result)

    monkeypatch.setattr(
        "app.services.analysis_service.extract_website",
        mock_extract,
    )

    monkeypatch.setattr(
        "app.services.analysis_service.research_competitors",
        mock_research,
    )

    monkeypatch.setattr(
        "app.services.analysis_service.analyze_website",
        mock_analyze,
    )

    # Act
    response = await run_link_analysis("https://example.com")

    # Assert
    mock_extract.assert_awaited_once_with(
        "https://example.com"
    )

    mock_research.assert_awaited_once_with(
        website_data
    )

    # Gemini should still receive the website data.
    # Research results should be an empty list.
    mock_analyze.assert_awaited_once_with(
        website_data,
        [],
    )

    assert response.success is True

    # Without verified research, competitors must be AI-suggested.
    competitors = response.analysis.competitor_analysis.competitors

    assert len(competitors) == 1
    assert competitors[0].evidence_type == "ai_suggested"
    assert competitors[0].sources == []


def test_competitor_source_matches_normalized_url():
    source = make_competitor_source(
        title="LLM Generated Title",
        url="HTTPS://EXAMPLE.COM/report/#section/",
        supporting_evidence=(
            "THE COMPANY provides   cloud migration services."
        ),
    )

    competitor = make_competitor(
        "Competitor A",
        "ai_suggested",
        [source],
    )

    result = build_test_result(
        make_service("inferred", None),
        [competitor],
    )

    research_results = [
        {
            "title": "Original Tavily Report",
            "url": "https://example.com/report",
            "content": (
                "The company provides cloud migration services."
            ),
            "score": 0.95,
        }
    ]

    validated = validate_competitor_evidence(
        result,
        research_results,
    )

    validated_competitor = (
        validated.analysis.competitor_analysis.competitors[0]
    )

    assert validated_competitor.evidence_type == "researched"
    assert len(validated_competitor.sources) == 1

    validated_source = validated_competitor.sources[0]

    assert validated_source.title == "Original Tavily Report"
    assert validated_source.url == "https://example.com/report"
    assert validated_competitor.website is None


def test_competitor_with_empty_supporting_evidence_is_ai_suggested():
    source = make_competitor_source(
        title="Cloud Services Report",
        url="https://example.com/report",
        supporting_evidence="   ",
    )

    competitor = make_competitor(
        "Competitor A",
        "researched",
        [source],
    )

    result = build_test_result(
        make_service("inferred", None),
        [competitor],
    )

    research_results = [
        {
            "title": "Cloud Services Report",
            "url": "https://example.com/report",
            "content": "The company provides cloud migration services.",
            "score": 0.95,
        }
    ]

    validated = validate_competitor_evidence(
        result,
        research_results,
    )

    validated_competitor = (
        validated.analysis.competitor_analysis.competitors[0]
    )

    assert validated_competitor.evidence_type == "ai_suggested"
    assert validated_competitor.sources == []