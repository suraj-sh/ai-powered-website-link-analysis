from typing import Literal
from pydantic import BaseModel, Field, HttpUrl, model_validator


# 1. API REQUEST
class LinkAnalysisRequest(BaseModel):
    url: HttpUrl


# 2. WEBSITE EXTRACTION
class WebsiteContent(BaseModel):
    url: str
    title: str | None = None
    meta_description: str | None = None
    headings: list[str] = Field(default_factory=list)
    content: str


# 3. BRAND INFORMATION
class BrandInfo(BaseModel):
    name: str = Field(description="Name of the business or brand")
    category: str = Field(description="Main business category")
    summary: str = Field(description="Brief business overview")


# 4. COMPETITOR ANALYSIS
class CompetitorSource(BaseModel):
    title: str
    url: str
    supporting_evidence: str

class CompetitorEvidence(BaseModel):
    competitor_name: str
    overview: str
    reason_for_relevance: str
    sources: list[CompetitorSource] = Field(default_factory=list)

class CompetitorResearchOutput(BaseModel):
    competitors: list[CompetitorEvidence] = Field(default_factory=list)

class Competitor(BaseModel):
    name: str
    website: str | None = None
    overview: str
    strengths: list[str] = Field(default_factory=list)
    weaknesses_or_gaps: list[str] = Field(default_factory=list)
    sources: list[CompetitorSource] = Field(default_factory=list)

    reason_for_relevance: str = Field(
        description="Why this business could be a competitor"
    )

    evidence_type: Literal["researched", "ai_suggested"] = Field(
        description="Whether this competitor was independently researched or only suggested by AI"
    )

class CompetitorAnalysis(BaseModel):
    brand_overview: str
    competitors: list[Competitor] = Field(default_factory=list)
    brand_strengths: list[str] = Field(default_factory=list)
    competitive_advantages: list[str] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)


# 5. TARGET SEARCH QUERIES
class SearchQuery(BaseModel):
    query: str

    platforms: list[
        Literal[
            "Google",
            "Facebook",
            "Instagram",
            "LinkedIn",
            "X"
        ]
    ]

    intent: str
    business_relevance: str
    target_audience: str



# 6. SEO IMPROVEMENTS
class SEOImprovements(BaseModel):
    primary_keyword: str
    secondary_keywords: list[str] = Field(default_factory=list)
    long_tail_keywords: list[str] = Field(default_factory=list)
    business_keywords: list[str] = Field(default_factory=list)

    title_assessment: str = Field(
        description=(
            "Assessment of the existing page title, including its relevance, "
            "clarity and alignment with the page content. If unavailable, "
            "explicitly state that it could not be assessed."
        )
    )

    recommended_title: str
    title_keyword: str
    title_structure: str

    meta_description_assessment: str = Field(
        description=(
            "Assessment of the existing meta description, including its "
            "relevance, clarity and alignment with the page content. "
            "If unavailable, explicitly state that it could not be assessed."
        )
    )

    meta_description: str
    supporting_content: list[str] = Field(default_factory=list)



# 7. TOP SERVICES
class ServiceInfo(BaseModel):
    service_name: str
    description: str
    target_industry: str
    target_customer: str
    main_benefit: str

    identification_basis: Literal[
        "explicitly_mentioned",
        "inferred"
    ]

    source_evidence: str | None = Field(
        default=None,
        description=(
            "Exact quotation from the extracted website content "
            "supporting an explicitly mentioned service. "
            "Must be null for inferred services."
        )
    )


# 8. TARGET AUDIENCE
class AudienceProfile(BaseModel):
    audience: str
    business_type: str
    requirement: str
    customer_needs: list[str] = Field(default_factory=list)
    challenges: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)


class TargetAudience(BaseModel):
    primary_audience: list[AudienceProfile] = Field(default_factory=list)
    secondary_audience: list[AudienceProfile] = Field(default_factory=list)
    industries: list[str] = Field(default_factory=list)
    business_types: list[str] = Field(default_factory=list)
    geographical_focus: list[str] = Field(default_factory=list)
    customer_needs: list[str] = Field(default_factory=list)
    recommended_marketing_segments: list[str] = Field(default_factory=list)


# 9. COMPLETE ANALYSIS RESPONSE
class WebsiteAnalysis(BaseModel):
    competitor_analysis: CompetitorAnalysis

    target_search_queries: list[SearchQuery] = Field(
        min_length=5,
        max_length=5
    )

    seo_improvements: SEOImprovements

    top_services: list[ServiceInfo] = Field(
        default_factory=list,
        max_length=5,
        description=(
            "Up to five genuine services identified from the website. "
            "Do not invent services to fill the list. "
            "Return fewer than five when insufficient evidence exists."
        ),
    )

    target_audience: TargetAudience
    
    @model_validator(mode="after")
    def validate_search_platforms(self):

        required_platforms = {
            "Google",
            "Facebook",
            "Instagram",
            "LinkedIn",
            "X",
        }

        platform_counts = {
            platform: 0
            for platform in required_platforms
        }

        for search_query in self.target_search_queries:

            if len(search_query.platforms) != 1:
                raise ValueError(
                    "Each search query must target exactly one platform."
                )

            platform = search_query.platforms[0]
            platform_counts[platform] += 1

        invalid_platforms = [
            platform
            for platform, count in platform_counts.items()
            if count != 1
        ]

        if invalid_platforms:
            raise ValueError(
                "target_search_queries must contain exactly one query "
                "for each platform: Google, Facebook, Instagram, "
                "LinkedIn and X. "
                f"Invalid platform coverage: {invalid_platforms}"
            )

        return self

class AnalysisResponse(BaseModel):
    success: bool = True
    website: str
    brand: BrandInfo
    analysis: WebsiteAnalysis

    extraction_status: Literal[
        "success",
        "partial",
        "failed",
    ] = "success"

    analysis_sources: list[
        Literal[
            "first_party",
            "external_research",
        ]
    ] = Field(default_factory=list)

    warnings: list[str] = Field(default_factory=list)

class ExternalResearchResult(BaseModel):
    title: str
    url: str
    content: str
    score: float | None = None

class ResearchOnlyResponse(BaseModel):
    success: bool = True
    status: Literal["research_only"] = "research_only"

    website: str

    extraction_status: Literal["failed"] = "failed"

    analysis_sources: list[
        Literal["external_research"]
    ] = Field(default_factory=lambda: ["external_research"])

    research_results: list[ExternalResearchResult] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(default_factory=list)

class LLMAnalysisOutput(BaseModel):
    brand: BrandInfo
    analysis: WebsiteAnalysis