import logging
from time import perf_counter
from app.schemas import AnalysisResponse, LLMAnalysisOutput
from app.services.website_extractor import extract_website
from app.services.llm_service import analyze_website

logger = logging.getLogger(__name__)


def validate_service_evidence(
    llm_result: LLMAnalysisOutput,
    website_content: str,
) -> LLMAnalysisOutput:

    normalized_content = " ".join(
        website_content.split()
    ).casefold()

    validated_services = []

    for service in llm_result.analysis.top_services:

        if service.identification_basis == "explicitly_mentioned":

            evidence = service.source_evidence or ""

            normalized_evidence = " ".join(
                evidence.split()
            ).casefold()

            if (
                not normalized_evidence
                or normalized_evidence not in normalized_content
            ):
                service = service.model_copy(
                    update={
                        "identification_basis": "inferred",
                        "source_evidence": None,
                    }
                )

        else:
            service = service.model_copy(
                update={"source_evidence": None}
            )

        # IMPORTANT: This must be outside the if/else.
        validated_services.append(service)

    updated_analysis = llm_result.analysis.model_copy(
        update={"top_services": validated_services}
    )

    return llm_result.model_copy(
        update={"analysis": updated_analysis}
    )


def validate_competitor_evidence(
    llm_result: LLMAnalysisOutput,
) -> LLMAnalysisOutput:
    """
    Marks all competitors as AI-suggested and removes their website
    URLs because independent competitor research is not implemented.
    """

    competitor_analysis = llm_result.analysis.competitor_analysis

    validated_competitors = [
        competitor.model_copy(
            update={
                "evidence_type": "ai_suggested",
                "website": None,
            }
        )
        for competitor in competitor_analysis.competitors
    ]

    updated_competitor_analysis = competitor_analysis.model_copy(
        update={"competitors": validated_competitors}
    )

    updated_analysis = llm_result.analysis.model_copy(
        update={
            "competitor_analysis": updated_competitor_analysis
        }
    )

    return llm_result.model_copy(
        update={"analysis": updated_analysis}
    )


async def run_link_analysis(url: str) -> AnalysisResponse:
    total_start = perf_counter()

    # Stage 1: Website extraction
    extraction_start = perf_counter()

    website_data = await extract_website(url)

    extraction_time = perf_counter() - extraction_start

    # Stage 2: LLM analysis
    llm_start = perf_counter()

    llm_result = await analyze_website(website_data)

    llm_time = perf_counter() - llm_start

    # Stage 3: Deterministic validation
    validation_start = perf_counter()

    llm_result = validate_service_evidence(
        llm_result,
        website_data.content,
    )

    llm_result = validate_competitor_evidence(llm_result)

    validation_time = perf_counter() - validation_start

    # Total execution time
    total_time = perf_counter() - total_start

    logger.info(
        "Link analysis performance | "
        "Extraction: %.3fs | "
        "LLM: %.3fs | "
        "Validation: %.3fs | "
        "Total: %.3fs",
        extraction_time,
        llm_time,
        validation_time,
        total_time,
    )

    response = AnalysisResponse(
        success=True,
        website=website_data.url,
        brand=llm_result.brand,
        analysis=llm_result.analysis,
    )

    total_time = perf_counter() - total_start

    return response