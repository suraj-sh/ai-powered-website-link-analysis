import logging
from time import perf_counter
from app.schemas import AnalysisResponse, LLMAnalysisOutput
from app.services.website_extractor import extract_website
from app.services.llm_service import analyze_website
from app.services.tavily_service import normalize_url, research_competitors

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
    research_results: list[dict] | None = None,
) -> LLMAnalysisOutput:
    """
    Validate competitor sources against the original Tavily results.

    A competitor is marked as researched only when at least one
    source URL matches a Tavily result and its supporting evidence
    appears in that result's content.
    """

    research_results = research_results or []

    # Index Tavily results by normalized URL.
    results_by_url: dict[str, list[dict]] = {}

    for result in research_results:
        url = result.get("url", "").strip()

        if not url:
            continue

        normalized_url = normalize_url(url)

        results_by_url.setdefault(
            normalized_url, []
        ).append(result)

    validated_competitors = []

    for competitor in (
        llm_result.analysis.competitor_analysis.competitors
    ):
        validated_sources = []

        for source in competitor.sources:
            normalized_url = normalize_url(source.url)

            matching_results = results_by_url.get(
                normalized_url, []
            )

            supporting_evidence = " ".join(
                source.supporting_evidence.split()
            ).casefold()

            if not matching_results:
                logger.warning(
                    "Competitor source rejected | Competitor: %s | "
                    "Reason: URL not found in Tavily results | URL: %s",
                    competitor.name,
                    source.url,
                )
                continue

            if not supporting_evidence:
                logger.warning(
                    "Competitor source rejected | Competitor: %s | "
                    "Reason: Empty supporting evidence",
                    competitor.name,
                )
                continue

            evidence_matched = False

            for result in matching_results:
                result_content = " ".join(
                    result.get("content", "").split()
                ).casefold()

                if supporting_evidence in result_content:
                    validated_sources.append(
                        source.model_copy(
                            update={
                                "title": result.get("title", ""),
                                "url": result["url"],
                            }
                        )
                    )
                    evidence_matched = True
                    break

            if not evidence_matched:
                logger.warning(
                    "Competitor source rejected | Competitor: %s | "
                    "Reason: Supporting evidence not found in source content | "
                    "URL: %s",
                    competitor.name,
                    source.url,
                )

        # At least one verified source is required.
        if validated_sources:
            evidence_type = "researched"
        else:
            evidence_type = "ai_suggested"

        validated_competitors.append(
            competitor.model_copy(
                update={
                    "evidence_type": evidence_type,
                    "sources": validated_sources,
                    # A source URL does not establish an official website.
                    "website": None,
                }
            )
        )

    competitor_analysis = (
        llm_result.analysis.competitor_analysis
    ).model_copy(
        update={"competitors": validated_competitors}
    )

    updated_analysis = llm_result.analysis.model_copy(
        update={
            "competitor_analysis": competitor_analysis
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

    # Stage 2: Competitor research
    research_start = perf_counter()

    try:
        research_results = await research_competitors(
            website_data
        )
    except Exception:
        # External research is optional.
        logger.exception(
            "Competitor research failed. "
            "Continuing without external research."
        )
        research_results = []

    research_time = perf_counter() - research_start

    # Stage 3: LLM analysis
    llm_start = perf_counter()

    llm_result = await analyze_website(
        website_data,
        research_results,
    )

    llm_time = perf_counter() - llm_start

    # Stage 4: Deterministic validation
    validation_start = perf_counter()

    llm_result = validate_service_evidence(
        llm_result,
        website_data.content,
    )

    llm_result = validate_competitor_evidence(
        llm_result,
        research_results,
    )

    validation_time = perf_counter() - validation_start

    # Total execution time
    total_time = perf_counter() - total_start

    logger.info(
        "Link analysis performance | "
        "Extraction: %.3fs | "
        "Research: %.3fs | "
        "LLM: %.3fs | "
        "Validation: %.3fs | "
        "Total: %.3fs",
        extraction_time,
        research_time,
        llm_time,
        validation_time,
        total_time,
    )

    return AnalysisResponse(
        success=True,
        website=website_data.url,
        brand=llm_result.brand,
        analysis=llm_result.analysis,
    )