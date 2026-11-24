
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import SecretStr
from langchain_core.exceptions import OutputParserException

from app.services import llm_service
from app.exceptions import (
    LLMConfigurationError,
    LLMProviderError,
    LLMOutputError,
)
from app.schemas import WebsiteContent


@pytest.fixture
def website_data():
    return WebsiteContent(
        url="https://example.com",
        title="Example Website",
        meta_description="Example description",
        headings=["Example heading"],
        content="Example website content.",
    )


# ==========================================
# CONFIGURATION TESTS
# ==========================================

def test_missing_model_name_raises_configuration_error(monkeypatch):

    monkeypatch.setattr(
        llm_service.settings, "llm_model", ""
    )

    with pytest.raises(LLMConfigurationError):
        llm_service.create_llm()


@pytest.mark.parametrize(
    "provider, key_name",
    [
        ("openai", "openai_api_key"),
        ("gemini", "google_api_key"),
    ],
)
def test_missing_api_key_raises_configuration_error(
    monkeypatch, provider, key_name
):

    monkeypatch.setattr(
        llm_service.settings, "llm_provider", provider
    )
    monkeypatch.setattr(
        llm_service.settings, "llm_model", "test-model"
    )
    monkeypatch.setattr(
        llm_service.settings, key_name, None
    )

    with pytest.raises(LLMConfigurationError):
        llm_service.create_llm()


@pytest.mark.parametrize(
    "provider, key_name",
    [
        ("openai", "openai_api_key"),
        ("gemini", "google_api_key"),
    ],
)
def test_empty_api_key_raises_configuration_error(
    monkeypatch, provider, key_name
):

    monkeypatch.setattr(
        llm_service.settings, "llm_provider", provider
    )
    monkeypatch.setattr(
        llm_service.settings, "llm_model", "test-model"
    )
    monkeypatch.setattr(
        llm_service.settings, key_name, SecretStr("")
    )

    with pytest.raises(LLMConfigurationError):
        llm_service.create_llm()


def test_unsupported_provider_raises_configuration_error(monkeypatch):

    monkeypatch.setattr(
        llm_service.settings, "llm_provider", "unsupported"
    )
    monkeypatch.setattr(
        llm_service.settings, "llm_model", "test-model"
    )

    with pytest.raises(LLMConfigurationError):
        llm_service.create_llm()


        # ==========================================
        # LLM INVOCATION TESTS
        # ==========================================

@pytest.mark.asyncio
async def test_provider_failure_raises_llm_provider_error(
    monkeypatch, website_data
):

    mock_llm = SimpleNamespace(
        ainvoke=AsyncMock(
            side_effect=RuntimeError("Provider unavailable")
        )
    )

    monkeypatch.setattr(
        llm_service, "get_structured_llm", lambda: mock_llm
    )

    with pytest.raises(LLMProviderError):
        await llm_service.analyze_website(website_data)


@pytest.mark.asyncio
async def test_invalid_output_raises_llm_output_error(
    monkeypatch, website_data
):

    mock_llm = SimpleNamespace(
        ainvoke=AsyncMock(
            side_effect=OutputParserException("Invalid output")
        )
    )

    monkeypatch.setattr(
        llm_service, "get_structured_llm", lambda: mock_llm
    )

    with pytest.raises(LLMOutputError):
        await llm_service.analyze_website(website_data)


@pytest.mark.asyncio
async def test_unexpected_response_type_raises_llm_output_error(
    monkeypatch, website_data
):

    mock_llm = SimpleNamespace(
        ainvoke=AsyncMock(return_value={"unexpected": "response"})
    )

    monkeypatch.setattr(
        llm_service, "get_structured_llm", lambda: mock_llm
    )

    with pytest.raises(LLMOutputError):
        await llm_service.analyze_website(website_data)


@pytest.mark.asyncio
async def test_configuration_error_is_not_converted_to_provider_error(
    monkeypatch, website_data
):
    
    def raise_configuration_error():
        raise LLMConfigurationError("API key is missing.")

    monkeypatch.setattr(
        llm_service, "get_structured_llm",
        raise_configuration_error,
    )

    with pytest.raises(LLMConfigurationError):
        await llm_service.analyze_website(website_data)
