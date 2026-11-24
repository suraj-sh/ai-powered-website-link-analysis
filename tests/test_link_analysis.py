import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
from app.main import app
from app.schemas import (AnalysisResponse, BrandInfo, WebsiteAnalysis,
                         WebsiteContent, CompetitorAnalysis, SEOImprovements, TargetAudience
)
from app.exceptions import (ApplicationError, WebsiteInputError, WebsiteContentError, WebsiteFetchError, 
                            WebsiteTimeoutError, LLMConfigurationError,LLMProviderError, LLMOutputError
)


client = TestClient(app)


def create_mock_response():
    return AnalysisResponse(
        success=True,
        website="https://example.com/",
        brand=BrandInfo(
            name="Example Business",
            category="Software Development",
            summary="A software development company.",
        ),
        analysis=WebsiteAnalysis(
            competitor_analysis=CompetitorAnalysis(
                brand_overview="A software development company.",
            ),
            target_search_queries=[
                {
                    "query": f"software development query {i}",
                    "platforms": [platform],
                    "intent": "Commercial",
                    "business_relevance": "Relevant to services",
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
                recommended_title="Example Business | Software Development",
                title_keyword="Software Development",
                title_structure="Brand | Service",
                meta_description_assessment=(
                    "The existing meta description clearly describes the services."
                ),
                meta_description="Software development services.",
                supporting_content=["Case studies", "Service pages"],
            ),
            top_services=[
                {
                    "service_name": f"Service {i}",
                    "description": "Software development service.",
                    "target_industry": "Technology",
                    "target_customer": "Businesses",
                    "main_benefit": "Improved efficiency",
                    "identification_basis": "inferred",
                }
                for i in range(5)
            ],
            target_audience=TargetAudience(),
        ),
    )


def test_root_endpoint():

    response = client.get("/")

    assert response.status_code == 200
    assert "API is running" in response.json()["message"]


def test_successful_link_analysis():

    mock_result = create_mock_response()

    with patch(
        "app.main.run_link_analysis",
        new_callable=AsyncMock,
        return_value=mock_result,
    ) as mock_analysis:

        response = client.post(
            "/link-analysis",
            json={"url": "https://example.com"},
        )

        assert response.status_code == 200

        data = response.json()

        assert data["success"] is True
        assert data["brand"]["name"] == "Example Business"
        assert len(data["analysis"]["target_search_queries"]) == 5
        assert len(data["analysis"]["top_services"]) == 5

        mock_analysis.assert_awaited_once()


def test_invalid_url():

    response = client.post(
        "/link-analysis",
        json={"url": "not-a-valid-url"},
    )

    assert response.status_code == 422


def test_missing_url():

    response = client.post(
        "/link-analysis",
        json={},
    )

    assert response.status_code == 422


def test_website_input_error():

    with patch(
        "app.main.run_link_analysis",
        new_callable=AsyncMock,
        side_effect=WebsiteInputError(
            "URL resolves to a non-public IP address."
        ),
    ):

        response = client.post(
            "/link-analysis",
            json={"url": "https://example.com"},
        )

        assert response.status_code == 400
        assert response.json()["detail"] == (
            "URL resolves to a non-public IP address."
        )

def test_llm_failure():

    with patch(
        "app.main.run_link_analysis",
        new_callable=AsyncMock,
        side_effect=RuntimeError("Gemini service unavailable"),
    ):

        response = client.post(
            "/link-analysis",
            json={"url": "https://example.com"},
        )

        assert response.status_code == 500
        assert response.json()["detail"] == (
            "An unexpected error occurred during website analysis."
        )
        assert "Gemini service unavailable" not in response.text


@pytest.mark.parametrize(
    "exception_type, message, expected_status, expected_detail",
    [
        (
            WebsiteContentError,
            "Website does not return HTML.",
            422,
            "Website does not return HTML.",
        ),
        (
            WebsiteTimeoutError,
            "Website request timed out.",
            504,
            "Website request timed out.",
        ),
        (
            WebsiteFetchError,
            "Website returned HTTP 503.",
            502,
            "An upstream service failed during website analysis.",
        ),
        (
            LLMProviderError,
            "Gemini service unavailable.",
            502,
            "An upstream service failed during website analysis.",
        ),
        (
            LLMOutputError,
            "Invalid structured output.",
            502,
            "An upstream service failed during website analysis.",
        ),
        (
            LLMConfigurationError,
            "Google API key is missing.",
            500,
            "The analysis service is not configured correctly.",
        ),
        (
            ApplicationError,
            "Unexpected application failure.",
            500,
            "An unexpected error occurred during website analysis.",
        ),
    ],
)

def test_application_errors_return_expected_status_codes(
    exception_type,
    message,
    expected_status,
    expected_detail,
):

    with patch(
        "app.main.run_link_analysis",
        new_callable=AsyncMock,
        side_effect=exception_type(message),
    ):

        response = client.post(
            "/link-analysis",
            json={"url": "https://example.com"},
        )

    assert response.status_code == expected_status
    assert response.json()["detail"] == expected_detail



@pytest.mark.parametrize(
    "exception_type, expected_status, expected_detail",
    [
        (
            LLMConfigurationError,
            500,
            "The analysis service is not configured correctly.",
        ),
        (
            LLMProviderError,
            502,
            "An upstream service failed during website analysis.",
        ),
        (
            LLMOutputError,
            502,
            "An upstream service failed during website analysis.",
        ),
    ],
)
def test_llm_errors_through_complete_analysis_pipeline(
    exception_type,
    expected_status,
    expected_detail,
):

    website_data = WebsiteContent(
        url="https://example.com",
        title="Example Website",
        meta_description="Example description",
        headings=["Example heading"],
        content="Example website content.",
    )

    with patch(
        "app.services.analysis_service.extract_website",
        new_callable=AsyncMock,
        return_value=website_data,
    ), patch(
        "app.services.analysis_service.analyze_website",
        new_callable=AsyncMock,
        side_effect=exception_type("Simulated LLM failure."),
    ):

        response = client.post(
            "/link-analysis",
            json={"url": "https://example.com"},
        )

    assert response.status_code == expected_status
    assert response.json()["detail"] == expected_detail