# AI-Powered Website Link Analysis API

An AI-powered REST API that analyzes a business website and generates structured insights into its brand, potential competitors, target search queries, SEO opportunities, services, and target audience.

The application extracts relevant website content, performs external competitor research using Tavily, and uses a Large Language Model (LLM) to generate a structured business analysis.

## Live Demo

The API is deployed and publicly accessible.

- **[Interactive API Documentation (Swagger UI)](https://ai-powered-website-link-analysis-wg69.onrender.com/docs)**
- **[API Base URL](https://ai-powered-website-link-analysis-wg69.onrender.com)**

You can use the Swagger UI to test the `POST /link-analysis` endpoint by submitting a website URL.

*A dedicated web interface is planned to make website analysis easier to use and explore.

## Features

- **Brand Analysis:** Identifies brand name, business category, and business overview.
- **Competitor Analysis:** Identifies potential competitors using external web research through Tavily, evaluates their relevance, and generates insights into brand strengths, competitive advantages, and market opportunities.
- **Competitor Source Validation:** Validates competitor research citations against retrieved source URLs and supporting content, distinguishing researched competitors from AI-suggested competitors.
- **Target Search Queries:** Generates exactly five platform-specific queries for Google, Facebook, Instagram, LinkedIn, and X.
- **SEO Recommendations:** Identifies relevant keywords and recommends improvements to page titles, meta descriptions, and supporting content.
- **Service Identification:** Identifies up to five services based on website evidence, distinguishing explicitly mentioned services from inferred recommendations.
- **Target Audience Analysis:** Identifies primary and secondary audiences, customer needs, industries, business types, and marketing segments.
- **Structured Responses:** Uses Pydantic models to validate the generated analysis.
- **LLM Integration:** Uses Google Gemini through LangChain for website analysis.
- **Error Handling and Security:** Includes URL validation, SSRF protections, request timeouts, and controlled error responses.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11+ | Application development |
| FastAPI | REST API framework |
| Uvicorn | ASGI server |
| Pydantic | Request and response validation |
| Pydantic Settings | Environment configuration |
| HTTPX | Asynchronous website requests |
| BeautifulSoup4 | HTML parsing and content extraction |
| LangChain | LLM integration and structured output |
| Google Gemini | AI-powered website analysis |
| Tavily | External web search and competitor research |
| Pytest | Automated testing |
| Respx | Mocking HTTP requests during tests |

## Architecture

The application follows a modular architecture that separates website extraction, AI analysis, validation, and API handling.

### Processing Workflow

1. **API Request:** Receives a website URL through `POST /link-analysis`.
2. **URL Validation:** Validates the URL and checks whether it points to a publicly accessible destination.
3. **Website Extraction:** Uses HTTPX to retrieve website HTML and BeautifulSoup to extract the title, meta description, headings, and relevant text content.
4. **Competitor Research:** Generates brand-related search queries and uses Tavily to retrieve external web results that may identify relevant competitors.
5. **LLM Analysis:** Sends the extracted website information and retrieved research results to the configured LLM provider through LangChain. Google Gemini is the tested provider.
6. **Structured Output:** Uses Pydantic schemas to validate the generated analysis.
7. **Evidence Validation:** Checks explicitly identified services against extracted website content and competitor citations against retrieved Tavily source URLs and supporting content.
8. **API Response:** Returns the validated analysis as structured JSON, distinguishing researched competitors from AI-suggested competitors.

## Tavily Integration and Competitor Research

The application uses Tavily to perform external web research and identify potential competitors based on the analyzed website's brand and business context.

### Research Workflow

1. **Query Generation:** Generates two brand-focused search queries using the extracted website metadata.
2. **Web Search:** Executes asynchronous Tavily searches to retrieve relevant external search results, including titles, URLs, and content excerpts.
3. **Result Aggregation:** Combines results from multiple queries, removes duplicate URLs, retains the higher-scoring result, and ranks the aggregated results.
4. **LLM Analysis:** Supplies the research results to Gemini as additional context for competitor identification.
5. **Evidence Validation:** Checks whether each competitor's cited URL and supporting evidence match the retrieved Tavily results.

### Competitor Evidence Classification

Each competitor is classified into one of two categories:

- **Researched:** At least one cited source has a URL and supporting evidence that match the retrieved Tavily results.
- **AI-suggested:** No submitted source passes the evidence validation checks.

Supporting research sources are kept separate from competitor official website URLs. Competitor website URLs are currently returned as null rather than being inferred from third-party articles.

### Graceful Fallback

Tavily research is optional to the main analysis workflow.

If competitor research fails or no usable search results are available, the application continues with the website analysis using the extracted website content and LLM.

### Evidence Validation Limitation

The validation process checks source URL correspondence and supporting-quote matching. It does not independently verify every competitor description, strength, weakness, or competitive claim against the cited source.

Therefore, a competitor classified as researched should not be interpreted as independently fact-checked.

## Observed Results: Competitor Research Integration

The integration of Tavily introduced an external research layer into the competitor analysis workflow.

### Observed Improvements

| Area | Before Research Integration | After Research Integration |
|---|---|---|
| Competitor discovery | Primarily dependent on LLM-generated suggestions | Uses external web search results as additional research context |
| Source attribution | Competitors could be returned without supporting citations | Gemini can provide supporting source URLs and evidence |
| Evidence validation | No external research evidence to validate | Source URLs and supporting quotes are checked against Tavily results |
| Competitor classification | AI-generated suggestions | Distinguishes researched competitors from AI-suggested competitors |

### Example: Notion Website Analysis

During a December 1, 2026 test using Notion as the target website:

- Two brand-focused Tavily search queries were generated.
- The research results were aggregated and supplied to Gemini.
- Gemini returned four potential competitors:
  - Coda
  - ClickUp
  - Taskade
  - Nuclino
- All four competitors included supporting sources that passed the URL and evidence-matching validation.

This demonstrated that the improved research and prompting workflow could produce competitor suggestions with traceable supporting evidence.

### Performance Observation

One recorded execution produced the following timings:

| Processing Stage | Execution Time |
|---|---:|
| Website extraction | 2.711 seconds |
| Tavily research | 4.524 seconds |
| Gemini analysis | 11.723 seconds |
| Evidence validation | 0.002 seconds |
| Total | 18.959 seconds |

The same execution recorded:

| Metric | Value |
|---|---:|
| Input Tokens | 6,244 |
| Output Tokens | 2,517 |
| Total Tokens | 8,761 |
| Estimated Gemini API Cost | $0.00533650 |

These are observations from an individual execution, not benchmark averages.

A controlled before-and-after accuracy or performance benchmark has not been conducted. Search relevance and source quality also require further evaluation across multiple websites.

## Gemini Integration and Model Selection

Google Gemini is the primary LLM provider used in this implementation.

### Why Gemini?

Gemini was selected as a practical choice for this application based on:

- Its ability to understand and analyze website content.
- Support for structured JSON generation.
- Integration with LangChain.
- Availability of cost-effective model options.
- Token usage information for monitoring API consumption.

### LangChain Integration

LangChain provides a common interface for interacting with LLM providers and helps separate provider initialization from the application's analysis logic.

The application uses:

- `ChatGoogleGenerativeAI` to initialize Gemini.
- `ChatPromptTemplate` for prompt construction.
- `with_structured_output()` to generate responses conforming to the Pydantic `LLMAnalysisOutput` schema.
- Asynchronous invocation using `ainvoke()`.

The application performs the complete website analysis in a single LLM invocation.

### Structured Output

The LLM response is validated against Pydantic models covering:

- Brand information.
- Competitor analysis.
- Target search queries.
- SEO improvements.
- Top services.
- Target audience.

Custom validation ensures exactly five search queries are returned, with exactly one query for each supported platform.

### Token Usage and Cost Estimation

The application extracts token usage metadata from the LLM response and logs:

- Input tokens.
- Output tokens.
- Total tokens.
- Estimated API cost.

A model-specific pricing configuration is used to estimate Gemini API costs.

The cost estimate depends on actual token consumption and the pricing configured in the application. It should be updated against Google's current pricing before production use.

### LLM Provider Evaluation

Google Gemini is the primary and tested LLM provider in this implementation.

The application also includes an OpenAI provider integration, but it has not been live-tested.

No controlled comparison between Gemini and OpenAI has been conducted. Therefore, no comparative claims regarding accuracy, latency, or cost are made.

## API Documentation

### POST `/link-analysis`

Analyzes a publicly accessible business website.

**Request Body**

```json
{
  "url": "https://example.com"
}
```

**Response Structure**

The API returns:

- `success` — Indicates whether the analysis was successful.
- `website` — The analyzed website URL.
- `brand` — Brand name, category, and summary.
- `analysis.competitor_analysis` — Competitor suggestions and competitive insights.
- `analysis.target_search_queries` — Exactly five platform-specific search queries.
- `analysis.seo_improvements` — Keyword and SEO recommendations.
- `analysis.top_services` — Up to five identified services.
- `analysis.target_audience` — Primary and secondary audience profiles.

**Example Response Structure**

```json
{
  "success": true,
  "website": "https://example.com",
  "brand": {
    "name": "Example Business",
    "category": "Business Category",
    "summary": "Brief business overview."
  },
  "analysis": {
    "competitor_analysis": {},
    "target_search_queries": [],
    "seo_improvements": {},
    "top_services": [],
    "target_audience": {}
  }
}
```

The response above is an abbreviated structural illustration. Actual responses contain the complete validated fields.

### Interactive API Documentation

Once the application is running, access Swagger UI at:

`http://localhost:4000/docs`

## Installation and Setup

### Prerequisites

- Python 3.11 or later
- [uv](https://docs.astral.sh/uv/)
- Google Gemini API key
- Tavily API key (optional, required for external competitor research)

### 1. Clone the Repository

```bash
git clone "https://github.com/suraj-sh/ai-powered-website-link-analysis.git" ai_link_analysis
cd ai_link_analysis
```

### 2. Create a Virtual Environment

```bash
uv venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

Install the pinned dependency versions:

```bash
uv pip install -r requirements-lock.txt
```

Alternatively, install the direct dependencies:

```bash
uv pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root.

```env
LLM_PROVIDER=gemini
LLM_MODEL=gemini-3.1-flash-lite

GOOGLE_API_KEY=your-google-api-key
OPENAI_API_KEY=

TAVILY_API_KEY=your-tavily-api-key
```

The application supports the following provider configuration values:

- `gemini`
- `openai`

The selected provider must have its corresponding API key configured.

Obtain a Google Gemini API key through [Google AI Studio](https://aistudio.google.com/).

Obtain a Tavily API key through [Tavily](https://tavily.com/).

The Tavily API key is required for external competitor research. If it is not configured, competitor research cannot run, but the main website analysis can continue without it.

**Important:** Never commit your `.env` file or expose API keys in your repository.

### 5. Run the Application

```bash
uvicorn app.main:app --host 0.0.0.0 --port 4000
```

The API will be available at:

`http://localhost:4000`

Swagger documentation:

`http://localhost:4000/docs`

## Project Structure

```text
ai_link_analysis/
│
├── app/
│   ├── services/
│   │   ├── __init__.py
│   │   ├── analysis_service.py
│   │   ├── llm_service.py
│   │   ├── tavily_service.py
│   │   └── website_extractor.py
│   │
│   ├── utils/
│   │   ├── __init__.py
│   │   └── validators.py
│   │
│   ├── __init__.py
│   ├── config.py
│   ├── exceptions.py
│   ├── main.py
│   └── schemas.py
│
├── tests/
│   ├── test_analysis_service.py
│   ├── test_link_analysis.py
│   ├── test_llm_service.py
│   ├── test_schemas.py
│   ├── test_tavily_service.py
│   ├── test_validators.py
│   └── test_website_extractor.py
│
├── .env.example
├── .gitignore
├── pytest.ini
├── README.md
├── requirements.txt
└── requirements-lock.txt
```

## Security and Error Handling

The application includes safeguards when processing external URLs:

- URL validation before fetching website content.
- Rejection of non-public IP addresses and unsafe destinations.
- Redirect destinations are validated before following redirects.
- Restricted website response size.
- Restricted number of redirects.
- HTTP request timeouts and an overall fetch-duration limit.
- HTML content-type validation.
- Environment-based API key management.
- Generic API error responses to avoid exposing internal provider errors or sensitive implementation details.

### HTTP Error Responses

| Status Code | Meaning |
|---|---|
| 400 | Invalid URL or unsafe URL destination |
| 422 | Website does not provide usable content or request validation fails |
| 500 | Internal application or LLM configuration error |
| 502 | Website upstream or LLM provider failure |
| 504 | Website request timed out |

## Testing

The project uses Pytest for automated testing.

Run the complete test suite:

```bash
python -m pytest -v
```

Check installed dependency compatibility:

```bash
uv pip check
```

The latest verified test run completed with **109 passing tests**.

The test suite covers:

- URL validation and unsafe destinations.
- Website extraction and HTTP responses.
- Redirect handling and timeout limits.
- LLM configuration and provider failures.
- Structured output validation.
- Service and competitor evidence validation.
- API success and error responses.
- Tavily search integration and API error handling.
- Competitor research query generation and result aggregation.
- Duplicate source URL handling and result ranking.
- Partial research failures and graceful fallback.
- Competitor source URL and supporting evidence validation.
- Rejection of unsupported competitor citations.


## Current Limitations

- Competitor discovery uses Tavily search results, but search relevance and source credibility are not independently scored.
- Competitor evidence validation checks source URL correspondence and supporting-quote matching; it does not verify every competitor claim against the cited source.
- Competitor official website URLs are currently not populated.
- Competitor research depends on Tavily availability and the quality of retrieved search results. The main analysis can continue without external research.
- Analysis quality depends on the website's accessible content and the selected LLM.
- JavaScript-rendered content that is not present in retrieved HTML may not be available for analysis.
- SEO recommendations are generated from extracted website content; the application does not perform live search-engine ranking analysis.
- Search volumes and social media ranking data are not retrieved.
- DNS validation and subsequent connection resolution are separate operations, so URL validation should not be treated as a complete substitute for network-level outbound restrictions.
- A controlled multi-provider LLM benchmark has not been conducted.

## Future Improvements

- Improve competitor source quality assessment and claim-level evidence verification.
- Evaluate competitor research relevance across a broader set of websites.
- Improve website extraction for JavaScript-heavy websites.
- Conduct controlled LLM comparisons for accuracy, latency, and cost.
- Add caching for repeated website analyses.
- Deploy the API with production-grade configuration and monitoring.