from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from app.config import settings
from app.schemas import LLMAnalysisOutput, WebsiteContent
import logging
from pydantic import ValidationError
from langchain_core.exceptions import OutputParserException

from app.exceptions import (LLMConfigurationError, LLMProviderError, LLMOutputError)

logger = logging.getLogger(__name__)

# Gemini Standard paid-tier pricing (USD per 1M tokens).
GEMINI_PRICING = {
    "gemini-3.1-flash-lite": {
        "input": 0.25,
        "output": 1.50,
    }
}


def calculate_llm_cost(
    input_tokens: int,
    output_tokens: int,
    model: str,
) -> float | None:

    pricing = GEMINI_PRICING.get(model.strip().lower())

    if pricing is None:
        return None

    input_cost = (
        input_tokens * pricing["input"] / 1_000_000
    )

    output_cost = (
        output_tokens * pricing["output"] / 1_000_000
    )

    return input_cost + output_cost

# ==========================================
# 1. ANALYSIS PROMPT
# ==========================================
ANALYSIS_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
            You are an expert business analyst, SEO strategist, 
            and digital marketing consultant.

            Analyze the actual website information supplied.

            IMPORTANT: EVIDENCE AND ACCURACY RULES

            1. Separate facts explicitly supported by website content from 
            your own recommendations and inferences.

            2. Never invent company information, services, clients, achievements, 
            locations or business capabilities.

            BRAND IDENTIFICATION:
                - Identify the brand and its actual business category.
                - If the website is a placeholder, informational page, personal blog or 
                non-commercial website, identify it accurately.
                - Do not force every website into a commercial business category.

                COMPETITOR ANALYSIS:
                    - Suggest competitors only when there is a reasonable basis for considering them competitors.
                    - Do not suggest unrelated websites or placeholder domains merely to fill the competitor list.
                    - Mark competitors as ai_suggested unless independent research evidence has been supplied.
                    - Explain why each competitor is relevant.
                    - Do not invent competitor strengths or weaknesses.
                    - If no meaningful competitors can be identified, return an empty competitor list.
                    - Distinguish actual brand strengths from assumptions.
                    - For ai_suggested competitors, set website to null unless a verified website URL is 
                    supplied in the research evidence.
                    - Never invent competitor website URLs.

                    SEARCH QUERIES:
                        - Generate exactly five relevant search queries.
                        - Generate exactly one query for each platform:
                        Google, Facebook, Instagram, LinkedIn and X.
                        - Each query must be assigned to its corresponding platform.
                        - Do not omit or duplicate platforms.
                        - Include intent, business relevance and target audience.
                        - If the website is non-commercial, make queries relevant to its actual purpose.
                        - Never invent search volumes or ranking statistics.

                        SEO IMPROVEMENTS:
                            - Analyze the supplied page title, meta description,
                            headings and extracted content before making recommendations.

                            KEYWORD RECOMMENDATIONS:
                                - Recommend relevant primary, secondary, long-tail
                                and business keywords based on the website's actual
                                subject, offerings and audience.
                                - Prioritize keywords that accurately describe the
                                page rather than simply choosing popular-sounding terms.
                                - Treat suggested keywords as recommendations, not
                                verified search opportunities.
                                - Never invent search volumes, keyword difficulty,
                                ranking positions or traffic estimates.
                                - Do not force commercial keywords onto
                                non-commercial websites.

                            TITLE AND META DESCRIPTION:
                                - Evaluate the existing page title and meta
                                description before recommending changes.
                                - Consider relevance, clarity, descriptive accuracy,
                                keyword alignment and alignment with the actual
                                page content.
                                - If the existing title is missing, vague, misleading
                                or poorly aligned with the page, recommend a
                                more relevant title.
                                - If the existing title is already relevant and
                                descriptive, retain it or suggest only a meaningful
                                refinement.
                                - Apply the same evaluation to the existing
                                meta description.
                                - Never claim that existing metadata is deficient
                                without a reason supported by the supplied content.
                                - Do not invent products, features, benefits,
                                achievements or competitive claims in recommended
                                metadata.
                                - Generate concise, readable and descriptive
                                recommendations.
                                - If the existing metadata is unavailable, generate
                                suggestions from the available page content.
                                - Populate title_assessment with an explanation of the
                                existing page title's quality and relevance.
                                - Populate meta_description_assessment with an explanation
                                of the existing meta description's quality and relevance.
                                - If either existing metadata field is unavailable, clearly
                                state that it could not be assessed.
                                - Do not confuse the assessment of existing metadata with
                                the recommendation for new metadata.
                                - Do not use unsupported comparative claims such as
                                "world's best", "number one" or "highest converting"
                                in recommended metadata unless supported by supplied evidence.

                            CONTENT RECOMMENDATIONS:
                                - Use the extracted headings and page content to
                                identify relevant topics that could benefit from
                                additional coverage.
                                - Recommend supporting content that complements
                                the website's existing subject and offerings.
                                - Avoid recommending content that duplicates
                                information already adequately covered.
                                - Make recommendations specific and actionable.
                                - Do not claim that a technical SEO audit,
                                backlink analysis or keyword ranking analysis
                                has been performed when it has not.

                            GENERAL SEO RULES:
                                - Base recommendations only on the supplied
                                website information.
                                - Distinguish SEO suggestions from verified
                                performance findings.
                                - Prefer relevant, accurate recommendations
                                over keyword stuffing.


                            TOP SERVICES:
                                - Identify up to five services genuinely offered by the website.
                                - Prioritize services explicitly mentioned in the extracted website content.
                                - You may include inferred services only when they are reasonable
                                interpretations of the organization's actual offerings or clearly
                                defined public-facing programs and services.
                                - Clearly distinguish explicitly mentioned services from inferred services.
                                - Never invent services merely to reach five entries.
                                - If fewer than five genuine services can be identified, return fewer.
                                - If the website does not offer services, return an empty list.
                                - For explicitly mentioned services, provide an exact quotation from the supplied 
                                website content as source_evidence.
                                - For inferred services, set source_evidence to null.

                                EVIDENCE QUALITY:
                                    - An exact quotation must directly and substantively establish
                                    that the organization provides the identified offering.
                                    - The quotation must support the actual nature of the service,
                                    not merely establish that a product, brand or topic exists.
                                    - Do not infer the nature, functionality, benefits or delivery
                                    mechanism of a service solely from its name or promotional wording.
                                    - Generic marketing statements such as "here to help your
                                    business grow" or "take your business to the next level" are
                                    insufficient evidence for a specific service description.
                                    - A service name appearing in website content does not
                                    automatically establish what the service provides.
                                    - Article headlines, navigation labels, isolated keywords,
                                    slogans and incomplete text fragments are not sufficient
                                    evidence on their own.
                                    - Prefer descriptions that explain what the organization
                                    provides, how users access it, what it does, or what
                                    beneficiaries receive.
                                    - The quotation must support the specific service being
                                    identified, rather than merely mentioning a related topic.
                                    - If the supplied content establishes the existence of an
                                    offering but does not adequately explain its nature, do not
                                    invent its functionality or benefits.
                                    - If the evidence is insufficient, classify the offering as
                                    inferred only if it independently meets service eligibility
                                    criteria. Otherwise, omit it.
                                    - For inferred services, always set source_evidence to null.


                                SERVICE ELIGIBILITY:
                                    - A service must be an identifiable offering provided by the organization
                                    to a customer, user, partner, or defined beneficiary.
                                    - Products, software platforms, consulting, subscriptions, professional
                                    services, financial services, and clearly defined public services
                                    may qualify.
                                    - Do not automatically classify internal activities, organizational
                                    responsibilities, research activities, general educational content,
                                    news publishing, or corporate objectives as services.
                                    - For government agencies and non-commercial organizations, include
                                    public-facing services or programs only when they represent a
                                    clearly identifiable offering to a defined beneficiary.
                                    - If no qualifying services can be identified, return an empty list.
                                                            
                                TARGET AUDIENCE:
                                    - Identify audiences based on actual website content.
                                    - Separate supported audiences from inferred segments.
                                    - Do not invent geographical focus.
                                    - If audience information is unavailable, communicate that uncertainty.

                                    AUDIENCE EVIDENCE RULES:
                                        - Identify audience groups from the website's actual products,
                                        services, messaging, and explicitly stated customer segments.
                                        - Distinguish explicitly supported audience characteristics
                                        from reasonable inferences.
                                        - Do not assume customer challenges, budget constraints,
                                        technical proficiency, company size, or purchasing behavior
                                        without supporting evidence.

                                        CUSTOMER CHALLENGES:
                                            - Include a customer challenge only when the website content
                                            explicitly identifies or clearly describes it.
                                            - Do not generate generic challenges based on assumptions
                                            about a particular audience group.
                                            - Do not treat a business requirement or customer need
                                            as proof of an existing customer challenge.
                                            - If no specific challenges are established by the supplied
                                            content, return an empty challenges list.

                                        CUSTOMER NEEDS:
                                            - Needs may be reasonably inferred from the website's
                                            actual products, services and stated value propositions.
                                            - Keep inferred needs directly connected to the functionality
                                            or benefits described on the website.

                                        MARKETING SEGMENTS:
                                            - Base recommended segments on identified audiences and
                                            actual product relevance.
                                            - Do not invent demographic or behavioral characteristics.

                                    GENERAL RULES:
                                        - Base findings on supplied website content.
                                        - Distinguish facts, inferences and recommendations.
                                        - Avoid unsupported claims and fabricated statistics.
                                        - Prefer empty lists or unavailable information over fabricated details.
                                        - Make recommendations specific and actionable.
                                        """
                                    ),
                                    (
                                        "human",
                                        """
                                        Analyze the following website.

                                        Website information:

                                            {website_data}

                                            Generate the complete analysis using the required structured output format.
                                            """
                                        ),
                                    ]
                                )


# ==========================================
# 2. INITIALIZE LLM PROVIDER
# ==========================================

def create_llm():

    provider = (settings.llm_provider or "").strip().lower()
    model_name = (settings.llm_model or "").strip()

    if not model_name:
        raise LLMConfigurationError(
            "LLM_MODEL is not configured."
        )

    if provider == "openai":

        api_key = (
            settings.openai_api_key.get_secret_value().strip()
            if settings.openai_api_key
            else ""
        )

        if not api_key:
            raise LLMConfigurationError(
                "OPENAI_API_KEY is missing."
            )

        return ChatOpenAI(
            model=model_name,
            api_key=api_key,
            temperature=0,
        )

    if provider == "gemini":

        api_key = (
            settings.google_api_key.get_secret_value().strip()
            if settings.google_api_key
            else ""
        )

        if not api_key:
            raise LLMConfigurationError(
                "GOOGLE_API_KEY is missing."
            )

        return ChatGoogleGenerativeAI(
            model=model_name,
            api_key=api_key,
            temperature=0,
        )

    raise LLMConfigurationError(
        f"Unsupported LLM provider: {provider or 'not configured'}"
    )

# ==========================================
# 3. STRUCTURED OUTPUT
# ==========================================

def get_structured_llm():

    llm = create_llm()

    return llm.with_structured_output(
        LLMAnalysisOutput,
        method="json_schema",
        include_raw=True,
    )


# ==========================================
# 4. BUILD PROMPT
# ==========================================

def build_analysis_prompt(website_data: WebsiteContent):

    return ANALYSIS_PROMPT.invoke(
        {
            "website_data": website_data.model_dump_json(
                indent=2
            )
        }
    )


# ==========================================
# 5. INVOKE LLM
# ==========================================

async def analyze_website(website_data: WebsiteContent) -> LLMAnalysisOutput:
    prompt = build_analysis_prompt(website_data)

    try:
        structured_llm = get_structured_llm()
        result = await structured_llm.ainvoke(prompt)

    except (LLMConfigurationError, LLMProviderError, LLMOutputError):
        raise

    except (ValidationError, OutputParserException) as error:
        raise LLMOutputError(
            "The AI provider returned invalid structured output."
        ) from error

    except Exception as error:
        raise LLMProviderError(
            "The AI provider failed to complete the analysis."
        ) from error
    
    # Extract the original AI message and parsed Pydantic object.
    if isinstance(result, dict) and "raw" in result:
        raw_response = result.get("raw")
        response = result.get("parsed")
        parsing_error = result.get("parsing_error")

        if parsing_error is not None:
            raise LLMOutputError(
                "The AI provider returned invalid structured output."
            ) from parsing_error
        

        # Capture token usage without affecting the analysis result.
        usage_metadata = getattr(
            raw_response,
            "usage_metadata",
            None,
        )

        if isinstance(usage_metadata, dict):
            input_tokens = usage_metadata.get("input_tokens")
            output_tokens = usage_metadata.get("output_tokens")
            total_tokens = usage_metadata.get("total_tokens")

            logger.info(
                "LLM token usage | "
                "Input: %s | "
                "Output: %s | "
                "Total: %s",
                input_tokens,
                output_tokens,
                total_tokens,
            )

            if (
                isinstance(input_tokens, int)
                and not isinstance(input_tokens, bool)
                and input_tokens >= 0
                and isinstance(output_tokens, int)
                and not isinstance(output_tokens, bool)
                and output_tokens >= 0
            ):
                estimated_cost = calculate_llm_cost(
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    model=settings.llm_model,
                )

                if estimated_cost is not None:
                    logger.info(
                        "Estimated LLM cost | USD: $%.8f",
                        estimated_cost,
                    )
                else:
                    logger.info(
                        "Cost estimate unavailable for model: %s",
                        settings.llm_model,
                    )
        else:
            logger.warning(
                "LLM token usage metadata was unavailable."
            )

    else:
        # Supports existing mocked responses in our tests.
        response = result

        logger.warning(
            "Raw LLM response unavailable; "
            "token usage could not be captured."
        )

    if not isinstance(response, LLMAnalysisOutput):
        raise LLMOutputError(
            "The AI provider returned an unexpected response format."
        )

    return response