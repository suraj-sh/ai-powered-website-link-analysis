import pytest
from pydantic import ValidationError

from app.schemas import WebsiteAnalysis


def build_valid_analysis_data(services=None):
    if services is None:
        services = []

    return {
        "competitor_analysis": {
            "brand_overview": "A software development company.",
            "competitors": [],
            "brand_strengths": [],
            "competitive_advantages": [],
            "opportunities": [],
        },
        "target_search_queries": [
            {
                "query": f"software development query {index}",
                "platforms": [platform],
                "intent": "Commercial",
                "business_relevance": "Find potential software development customers.",
                "target_audience": "Small businesses",
            }
            for index, platform in enumerate(
                ["Google", "Facebook", "Instagram", "LinkedIn", "X"],
                start=1,
            )
        ],
        "seo_improvements": {
            "primary_keyword": "software development",
            "secondary_keywords": ["web development"],
            "long_tail_keywords": ["custom software development services"],
            "business_keywords": ["software company"],

            "title_assessment": (
                "The existing title is relevant to the software development "
                "business and clearly communicates its offering."
            ),
            "recommended_title": "Custom Software Development Services",
            "title_keyword": "software development",
            "title_structure": "Primary keyword + business name",

            "meta_description_assessment": (
                "The existing meta description clearly describes the "
                "company's software development services."
            ),
            "meta_description": "Custom software solutions for businesses.",
            "supporting_content": ["Case studies", "Service pages"],
        },
        "top_services": services,
        "target_audience": {
            "primary_audience": [],
            "secondary_audience": [],
            "industries": ["Technology"],
            "business_types": ["Small businesses"],
            "geographical_focus": ["Global"],
            "customer_needs": ["Custom software solutions"],
            "recommended_marketing_segments": ["Growing businesses"],
        },
    }


def build_service(index):
    return {
        "service_name": f"Service {index}",
        "description": "A software development service.",
        "target_industry": "Technology",
        "target_customer": "Small businesses",
        "main_benefit": "Improves business operations",
        "identification_basis": "inferred",
        "source_evidence": None,
    }


def test_website_analysis_accepts_empty_services():
    data = build_valid_analysis_data([])

    result = WebsiteAnalysis.model_validate(data)

    assert result.top_services == []


def test_website_analysis_accepts_one_service():
    data = build_valid_analysis_data([build_service(1)])

    result = WebsiteAnalysis.model_validate(data)

    assert len(result.top_services) == 1


def test_website_analysis_accepts_five_services():
    services = [build_service(index) for index in range(1, 6)]
    data = build_valid_analysis_data(services)

    result = WebsiteAnalysis.model_validate(data)

    assert len(result.top_services) == 5


def test_website_analysis_rejects_more_than_five_services():
    services = [build_service(index) for index in range(1, 7)]
    data = build_valid_analysis_data(services)

    with pytest.raises(ValidationError) as exc_info:
        WebsiteAnalysis.model_validate(data)

    assert any(
        error["loc"] == ("top_services",)
        and error["type"] == "too_long"
        for error in exc_info.value.errors()
    )


def test_website_analysis_requires_exactly_five_search_queries():
    data = build_valid_analysis_data([])

    data["target_search_queries"] = data["target_search_queries"][:4]

    with pytest.raises(ValidationError):
        WebsiteAnalysis.model_validate(data)


def test_website_analysis_accepts_exactly_one_query_per_platform():
    data = build_valid_analysis_data([])

    result = WebsiteAnalysis.model_validate(data)

    platforms = [
        query.platforms[0]
        for query in result.target_search_queries
    ]

    assert len(platforms) == 5
    assert set(platforms) == {
        "Google",
        "Facebook",
        "Instagram",
        "LinkedIn",
        "X",
    }


def test_website_analysis_rejects_missing_platform():
    data = build_valid_analysis_data([])

    # Replace X with another Google query.
    data["target_search_queries"][4]["platforms"] = ["Google"]

    with pytest.raises(ValidationError) as exc_info:
        WebsiteAnalysis.model_validate(data)

    assert "X" in str(exc_info.value)


def test_website_analysis_rejects_duplicate_platform():
    data = build_valid_analysis_data([])

    # Google now appears twice.
    data["target_search_queries"][4]["platforms"] = ["Google"]

    with pytest.raises(ValidationError) as exc_info:
        WebsiteAnalysis.model_validate(data)

    assert "Google" in str(exc_info.value)


def test_website_analysis_rejects_multiple_platforms_per_query():
    data = build_valid_analysis_data([])

    data["target_search_queries"][0]["platforms"] = [
        "Google",
        "Facebook",
    ]

    with pytest.raises(ValidationError) as exc_info:
        WebsiteAnalysis.model_validate(data)

    assert (
        "Each search query must target exactly one platform."
        in str(exc_info.value)
    )