export interface BrandInfo {
    name: string
    category: string
    summary: string
}

export interface CompetitorSource {
    [key: string]: unknown
}

export interface Competitor {
    name: string
    website: string | null
    overview: string
    strengths: string[]
    weaknesses_or_gaps: string[]
    sources: CompetitorSource[]
    reason_for_relevance: string
    evidence_type: 'researched' | 'ai_suggested'
}

export interface CompetitorAnalysis {
    brand_overview: string
    competitors: Competitor[]
    brand_strengths: string[]
    competitive_advantages: string[]
    opportunities: string[]
}

export interface SearchQuery {
    query: string
    platforms: string[]
    intent: string
    business_relevance: string
    target_audience: string
}

export interface SEOImprovements {
    primary_keyword: string
    secondary_keywords: string[]
    long_tail_keywords: string[]
    business_keywords: string[]
    title_assessment: string
    recommended_title: string
    title_keyword: string
    title_structure: string
    meta_description_assessment: string
    meta_description: string
    supporting_content: string[]
}

export interface ServiceInfo {
    service_name: string
    description: string
    target_industry: string
    target_customer: string
    main_benefit: string
    identification_basis: 'explicitly_mentioned' | 'inferred'
    source_evidence: string | null
}

export interface AudienceProfile {
    audience: string
    business_type: string
    requirement: string
    customer_needs: string[]
    challenges: string[]
    interests: string[]
}

export interface TargetAudience {
    primary_audience: AudienceProfile[]
    secondary_audience: AudienceProfile[]
    industries: string[]
    business_types: string[]
    geographical_focus: string[]
    customer_needs: string[]
    recommended_marketing_segments: string[]
}

export interface WebsiteAnalysis {
    competitor_analysis: CompetitorAnalysis
    target_search_queries: SearchQuery[]
    seo_improvements: SEOImprovements
    top_services: ServiceInfo[]
    target_audience: TargetAudience
}

export interface AnalysisResponse {
    success: boolean
    website: string
    brand: BrandInfo
    analysis: WebsiteAnalysis
}

export interface ExternalResearchResult {
    title: string
    url: string
    content: string
    score: number | null
}

export interface ResearchOnlyResponse {
    success: boolean
    status: 'research_only'
    website: string
    extraction_status: 'failed'
    analysis_sources: ('external_research')[]
    research_results: ExternalResearchResult[]
    warnings: string[]
}

export type AnalysisResult =
    | AnalysisResponse
    | ResearchOnlyResponse