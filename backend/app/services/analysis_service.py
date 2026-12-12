import asyncio
from collections.abc import Awaitable, Callable
import logging
import re
from time import perf_counter

from app.schemas import (
    AnalysisResponse,
    LLMAnalysisOutput,
    Competitor,
    ResearchOnlyResponse,
    ExternalResearchResult,
)

from app.exceptions import (
    WebsiteContentError,
    WebsiteFetchError,
    WebsiteTimeoutError,
    LLMProviderError,
    LLMOutputError,
)

from app.services.website_extractor import extract_website

from app.services.llm_service import (
    analyze_website,
    analyze_website_from_research,
    extract_competitor_evidence
)

from app.services.tavily_service import (
    normalize_url,
    research_competitors,
    discover_competitor_website,
)

logger = logging.getLogger(__name__)

ProgressCallback = Callable[
    [str, str, str],
    Awaitable[None],
]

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

        validated_services.append(service)

    updated_analysis = llm_result.analysis.model_copy(
        update={"top_services": validated_services}
    )

    return llm_result.model_copy(
        update={"analysis": updated_analysis}
    )


def normalize_competitor_name(name: str) -> str:
    """
    Normalize competitor names for matching across LLM outputs.

    Example:
        "BYJU'S" -> "byjus"
        "Physics Wallah" -> "physicswallah"
        """
    return re.sub(r"[^a-z0-9]", "", name.casefold())


def merge_competitor_evidence(
    llm_result: LLMAnalysisOutput,
    competitor_research,
) -> LLMAnalysisOutput:
    """
    Merge focused competitor research into the main LLM analysis.

    - Merge sources into existing competitors.
    - Add researched candidates missing from the main LLM output.
    - Avoid duplicate competitors and duplicate sources.

    Final source validation and evidence classification are handled
    separately by validate_competitor_evidence().
    """

    evidence_by_name = {}

    # Index focused research by normalized competitor name.
    for evidence in competitor_research.competitors:
        normalized_name = normalize_competitor_name(
            evidence.competitor_name
        )

        if not normalized_name:
            continue

        evidence_by_name.setdefault(
            normalized_name, evidence
        )

    competitor_analysis = (
        llm_result.analysis.competitor_analysis
    )

    merged_competitors = []
    existing_names = set()

    # Process competitors already identified by the main LLM.
    for competitor in competitor_analysis.competitors:

        normalized_name = normalize_competitor_name(
            competitor.name
        )

        existing_names.add(normalized_name)

        focused_evidence = evidence_by_name.get(
            normalized_name
        )

        extracted_sources = (
            focused_evidence.sources
            if focused_evidence is not None
            else []
        )

        combined_sources = [
            *competitor.sources,
            *extracted_sources,
        ]

        # Deduplicate sources by normalized URL and quotation.
        unique_sources = {}

        for source in combined_sources:
            source_key = (
                normalize_url(source.url),
                " ".join(
                    source.supporting_evidence.split()
                ).casefold(),
            )

            unique_sources[source_key] = source

        merged_competitors.append(
            competitor.model_copy(
                update={
                    "sources": list(unique_sources.values())
                }
            )
        )

    # Add candidates discovered by focused research but omitted
    # by the main LLM.
    for normalized_name, evidence in evidence_by_name.items():

        if normalized_name in existing_names:
            continue

        # Do not introduce candidates without supporting sources.
        if not evidence.sources:
            continue

        merged_competitors.append(
            Competitor(
                name=evidence.competitor_name,
                website=None,
                overview=evidence.overview,
                strengths=[],
                weaknesses_or_gaps=[],
                sources=evidence.sources,
                reason_for_relevance=evidence.reason_for_relevance,
                evidence_type="researched",
            )
        )

        existing_names.add(normalized_name)

        logger.info(
            "Added competitor from focused research | Name: %s",
            evidence.competitor_name,
        )

    updated_competitor_analysis = competitor_analysis.model_copy(
        update={"competitors": merged_competitors}
    )

    updated_analysis = llm_result.analysis.model_copy(
        update={
            "competitor_analysis": updated_competitor_analysis
        }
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
            supporting_evidence = source.supporting_evidence.strip()

            if "..." in supporting_evidence or "…" in supporting_evidence:
                logger.warning(
                    "Competitor source rejected | Competitor: %s | "
                    "Reason: Supporting evidence contains ellipsis | URL: %s",
                    competitor.name,
                    source.url,
                )
                continue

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

        evidence_type = (
            "researched" if validated_sources else "ai_suggested"
        )

        validated_competitors.append(
            competitor.model_copy(
                update={
                    "evidence_type": evidence_type,
                    "sources": validated_sources,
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


async def enrich_competitor_websites(
    llm_result: LLMAnalysisOutput,
) -> LLMAnalysisOutput:
    """
    Discover probable official websites for analyzed competitors.

    Website discovery uses the analyzed website's geographical focus
    as additional search context. Individual failures do not interrupt
    the analysis.
    """

    competitors = (
        llm_result.analysis.competitor_analysis.competitors
    )

    if not competitors:
        return llm_result

    target_market = (
        llm_result.analysis.target_audience.geographical_focus
    )

    discovery_results = await asyncio.gather(
        *[
            discover_competitor_website(
                competitor.name,
                competitor_context=(
                    f"{competitor.overview} "
                    f"{competitor.reason_for_relevance}"
                ),
                target_market=target_market,
            )
            for competitor in competitors
        ],
        return_exceptions=True,
    )

    enriched_competitors = []

    for competitor, website in zip(
        competitors,
        discovery_results,
    ):
        if isinstance(website, Exception):
            logger.warning(
                "Competitor website discovery failed | "
                "Competitor: %s | Error: %s",
                competitor.name,
                website,
            )
            website = None

        enriched_competitors.append(
            competitor.model_copy(
                update={"website": website}
            )
        )

    updated_competitor_analysis = (
        llm_result.analysis.competitor_analysis.model_copy(
            update={"competitors": enriched_competitors}
        )
    )

    updated_analysis = llm_result.analysis.model_copy(
        update={
            "competitor_analysis": updated_competitor_analysis
        }
    )

    return llm_result.model_copy(
        update={"analysis": updated_analysis}
    )


def has_sufficient_external_research(
    research_results: list[dict],
) -> bool:
    """
    Determine whether external research contains enough independent
    source material to attempt a fallback analysis.

    Requires at least two unique source URLs with non-trivial content.
    """

    unique_sources = {}

    for result in research_results:
        source_url = result.get("url", "").strip()
        content = " ".join(
            result.get("content", "").split()
        )

        if not source_url or len(content) < 80:
            continue

        normalized_url = normalize_url(source_url)

        if normalized_url:
            unique_sources[normalized_url] = content

    return len(unique_sources) >= 2


async def run_link_analysis(
    url: str,
    progress_callback: ProgressCallback | None = None,
) -> AnalysisResponse | ResearchOnlyResponse:

    total_start = perf_counter()
    warnings = []

    async def report_progress(
        stage: str,
        status: str,
        message: str,
    ) -> None:
        if progress_callback is not None:
            await progress_callback(stage, status, message)

    # ==========================================
    # STAGE 1: FIRST-PARTY WEBSITE EXTRACTION
    # ==========================================

    extraction_start = perf_counter()

    await report_progress(
        "website_extraction",
        "started",
        "Connecting to the website and retrieving its content.",
    )

    try:
        website_data = await extract_website(url)

        await report_progress(
            "website_extraction",
            "completed",
            "Website content retrieved successfully.",
        )

    except (
        WebsiteContentError,
        WebsiteFetchError,
        WebsiteTimeoutError,
    ) as extraction_error:

        await report_progress(
            "website_extraction",
            "fallback",
            (
                "We couldn't retrieve sufficient content directly from this website. "
                "This may be due to access restrictions, bot protection, or temporary "
                "network issues. We've continued using external research to generate "
                "website intelligence. Some findings may therefore be less comprehensive."
            ),
        )

        extraction_time = perf_counter() - extraction_start

        logger.warning(
            "First-party website extraction failed | "
            "URL: %s | Error: %s",
            url,
            extraction_error,
        )

        # ==========================================
        # FALLBACK STAGE 1: EXTERNAL RESEARCH
        # ==========================================

        research_start = perf_counter()

        await report_progress(
            "external_research",
            "started",
            "Searching external sources for business and competitor information.",
        )

        try:
            research_results = await research_competitors(
                url=url
            )

            await report_progress(
                "external_research",
                "completed",
                "External research results retrieved successfully.",
            )

        except Exception:
            await report_progress(
                "external_research",
                "failed",
                "External research could not be completed.",
            )

            logger.exception(
                "External research failed during fallback analysis."
            )

            raise extraction_error

        research_time = perf_counter() - research_start

        if not has_sufficient_external_research(research_results):
            logger.warning(
                "Insufficient external research for fallback analysis | "
                "URL: %s | Results: %d",
                url,
                len(research_results),
            )

            raise extraction_error

        warnings.append(
            "The target website could not be accessed or extracted. "
            "This analysis uses external research and may be incomplete. "
            "Website-specific services and SEO metadata could not be verified."
        )

        # ==========================================
        # FALLBACK STAGE 2: RESEARCH-BASED LLM
        # ==========================================

        llm_start = perf_counter()

        await report_progress(
            "ai_analysis",
            "started",
            "Generating business intelligence from the available external research.",
        )

        try:
            llm_result = await analyze_website_from_research(
                url=url,
                research_results=research_results,
            )

            await report_progress(
                "ai_analysis",
                "completed",
                "Research-based AI intelligence generation completed.",
            )

        except (LLMProviderError, LLMOutputError) as llm_error:
            await report_progress(
                "ai_analysis",
                "failed",
                "AI analysis could not be completed. Returning external research results instead.",
            )

            llm_time = perf_counter() - llm_start

            logger.warning(
                "AI analysis unavailable during fallback. "
                "Returning validated external research only. "
                "Error type: %s",
                type(llm_error).__name__,
            )

            validated_research = [
                ExternalResearchResult(
                    title=result.get("title", ""),
                    url=result["url"],
                    content=result.get("content", ""),
                    score=result.get("score"),
                )
                for result in research_results
                if result.get("url")
            ]

            total_time = perf_counter() - total_start

            logger.info(
                "Research-only fallback performance | "
                "Extraction: %.3fs | "
                "Research: %.3fs | "
                "LLM: %.3fs | "
                "Total: %.3fs",
                extraction_time,
                research_time,
                llm_time,
                total_time,
            )

            return ResearchOnlyResponse(
                success=True,
                website=url,
                research_results=validated_research,
                warnings=[
                    "The target website could not be accessed or extracted.",
                    "External research was retrieved successfully, but "
                    "AI-generated analysis could not be completed because "
                    "the AI analysis service was unavailable.",
                    "The results below are raw external research findings, "
                    "not verified competitor classifications or AI-generated "
                    "business insights.",
                ],
            )

        llm_time = perf_counter() - llm_start

        # ==========================================
        # FALLBACK STAGE 3: DETERMINISTIC VALIDATION
        # ==========================================

        validation_start = perf_counter()

        await report_progress(
            "validation",
            "started",
            "Validating competitor evidence and enriching available competitor information.",
        )

        # Services cannot be verified against first-party
        # website content because extraction failed.
        updated_analysis = llm_result.analysis.model_copy(
            update={
                "top_services": [],
            }
        )

        llm_result = llm_result.model_copy(
            update={
                "analysis": updated_analysis,
            }
        )

        # Validate competitor sources against actual Tavily results.
        llm_result = validate_competitor_evidence(
            llm_result,
            research_results,
        )

        llm_result = await enrich_competitor_websites(
            llm_result
        )

        await report_progress(
            "validation",
            "completed",
            "Fallback validation and competitor enrichment completed successfully.",
        )

        validation_time = perf_counter() - validation_start

        total_time = perf_counter() - total_start

        logger.info(
            "Fallback analysis performance | "
            "Extraction: %.3fs | "
            "Research: %.3fs | "
            "Main LLM: %.3fs | "
            "Validation: %.3fs | "
            "Total: %.3fs",
            extraction_time,
            research_time,
            llm_time,
            validation_time,
            total_time,
        )

        logger.info(
            "FALLBACK COMPETITOR ANALYSIS:\n%s",
            llm_result.analysis.competitor_analysis.model_dump_json(
                indent=2
            ),
        )

        return AnalysisResponse(
            success=True,
            website=url,
            brand=llm_result.brand,
            analysis=llm_result.analysis,
            extraction_status="partial",
            analysis_sources=["external_research"],
            warnings=warnings,
        )

    # ==========================================
    # NORMAL PIPELINE: FIRST-PARTY EXTRACTION
    # ==========================================

    logger.info(
        "WEBSITE DATA:\n%s",
        website_data.model_dump_json(indent=2),
    )

    extraction_time = perf_counter() - extraction_start

    # ==========================================
    # STAGE 2: EXTERNAL COMPETITOR RESEARCH
    # ==========================================

    research_start = perf_counter()

    await report_progress(
        "external_research",
        "started",
        "Researching competitors and gathering external business information.",
    )

    try:
        research_results = await research_competitors(
            website_data
        )

        await report_progress(
            "external_research",
            "completed",
            "External competitor research completed successfully.",
        )

    except Exception:
        await report_progress(
            "external_research",
            "failed",
            "External competitor research was unavailable. Continuing analysis.",
        )
        logger.exception(
            "Competitor research failed. "
            "Continuing without external research."
        )

        research_results = []

        warnings.append(
            "External competitor research was unavailable. "
            "Competitor findings may be less comprehensive."
        )

    research_time = perf_counter() - research_start

    # ==========================================
    # STAGE 3: FOCUSED COMPETITOR EVIDENCE
    # ==========================================

    evidence_start = perf_counter()

    await report_progress(
        "competitor_evidence",
        "started",
        "Examining competitor evidence to improve the accuracy of competitor findings.",
    )

    try:
        competitor_research = await extract_competitor_evidence(
            website_data,
            research_results,
        )

        await report_progress(
            "competitor_evidence",
            "completed",
            "Focused competitor evidence extraction completed.",
        )

    except Exception:
        await report_progress(
            "competitor_evidence",
            "failed",
            "Focused competitor evidence was unavailable. Continuing analysis.",
        )

        logger.exception(
            "Competitor evidence extraction failed. "
            "Continuing without focused competitor evidence."
        )

        competitor_research = None

    evidence_time = perf_counter() - evidence_start

    # ==========================================
    # STAGE 4: COMPLETE WEBSITE ANALYSIS
    # ==========================================

    llm_start = perf_counter()

    await report_progress(
        "ai_analysis",
        "started",
        "Generating website intelligence, including SEO, services, audience, and competitor insights.",
    )

    llm_result = await analyze_website(
        website_data,
        research_results,
    )

    await report_progress(
        "ai_analysis",
        "completed",
        "AI intelligence generation completed successfully.",
    )

    llm_time = perf_counter() - llm_start

    # ==========================================
    # STAGE 5: DETERMINISTIC VALIDATION
    # ==========================================

    validation_start = perf_counter()

    await report_progress(
        "validation",
        "started",
        "Validating analysis evidence and enriching competitor information.",
    )

    llm_result = validate_service_evidence(
        llm_result,
        website_data.content,
    )

    if competitor_research is not None:
        llm_result = merge_competitor_evidence(
            llm_result,
            competitor_research,
        )

    llm_result = validate_competitor_evidence(
        llm_result,
        research_results,
    )

    llm_result = await enrich_competitor_websites(
        llm_result
    )

    await report_progress(
        "validation",
        "completed",
        "Validation and competitor enrichment completed successfully.",
    )

    validation_time = perf_counter() - validation_start

    total_time = perf_counter() - total_start

    logger.info(
        "FINAL COMPETITOR ANALYSIS:\n%s",
        llm_result.analysis.competitor_analysis.model_dump_json(
            indent=2
        ),
    )

    logger.info(
        "Link analysis performance | "
        "Extraction: %.3fs | "
        "Research: %.3fs | "
        "Evidence extraction: %.3fs | "
        "Main LLM: %.3fs | "
        "Validation: %.3fs | "
        "Total: %.3fs",
        extraction_time,
        research_time,
        evidence_time,
        llm_time,
        validation_time,
        total_time,
    )

    analysis_sources = ["first_party"]

    if research_results:
        analysis_sources.append("external_research")

    return AnalysisResponse(
        success=True,
        website=website_data.url,
        brand=llm_result.brand,
        analysis=llm_result.analysis,
        extraction_status="success",
        analysis_sources=analysis_sources,
        warnings=warnings,
    )