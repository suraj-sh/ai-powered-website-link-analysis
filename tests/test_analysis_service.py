import pytest
from unittest.mock import AsyncMock
from app.schemas import AnalysisResponse, WebsiteContent
from app.services.analysis_service import run_link_analysis
from app.schemas import (BrandInfo, Competitor, CompetitorAnalysis, LLMAnalysisOutput,
                         SEOImprovements, ServiceInfo, TargetAudience, WebsiteAnalysis,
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
) -> Competitor:

    return Competitor(
        name=name,
        website=None,
        overview=f"{name} provides software-related products.",
        strengths=["Established product offering"],
        weaknesses_or_gaps=["Limited differentiation"],
        reason_for_relevance="Targets a similar customer segment.",
        evidence_type=evidence_type,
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


def test_competitors_are_marked_as_ai_suggested():

    competitors = [
        make_competitor("Competitor A", "researched"),
        make_competitor("Competitor B", "researched"),
    ]

    result = build_test_result(
        make_service("inferred", None),
        competitors,
    )

    validated = validate_competitor_evidence(result)

    validated_competitors = (
        validated.analysis.competitor_analysis.competitors
    )

    assert len(validated_competitors) == 2

    for competitor in validated_competitors:
        assert competitor.evidence_type == "ai_suggested"
        assert competitor.website is None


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

    monkeypatch.setattr(
        "app.services.analysis_service.extract_website",
        mock_extract,
    )

    monkeypatch.setattr(
        "app.services.analysis_service.analyze_website",
        mock_analyze,
    )

    # Act: Execute the complete analysis workflow.
    response = await run_link_analysis("https://example.com")

    # Assert: Website extraction and LLM analysis were called.
    mock_extract.assert_awaited_once_with("https://example.com")
    mock_analyze.assert_awaited_once_with(website_data)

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