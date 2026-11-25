# AI-Powered Website Link Analysis API

An AI-powered REST API that analyzes a business website and generates structured insights into its brand, potential competitors, target search queries, SEO opportunities, services, and target audience.

The application extracts relevant website content and uses a Large Language Model (LLM) to generate a structured business analysis.

## Features

- **Brand Analysis:** Identifies brand name, business category, and business overview.
- **Competitor Analysis:** Suggests potential competitors and evaluates brand strengths, competitive advantages, and market opportunities.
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
| Pytest | Automated testing |
| Respx | Mocking HTTP requests during tests |

## Architecture

The application follows a modular architecture that separates website extraction, AI analysis, validation, and API handling.

### Processing Workflow

1. **API Request:** Receives a website URL through `POST /link-analysis`.
2. **URL Validation:** Validates the URL and checks whether it points to a publicly accessible destination.
3. **Website Extraction:** Uses HTTPX to retrieve website HTML and BeautifulSoup to extract the title, meta description, headings, and relevant text content.
4. **LLM Analysis:** Sends the extracted website information to the configured LLM through LangChain.
5. **Structured Output:** Uses Pydantic schemas to validate the generated analysis.
6. **Evidence Validation:** Checks whether explicitly identified services have supporting evidence in the extracted website content.
7. **Competitor Validation:** Labels competitors as AI-suggested because independent competitor research is not currently implemented.
8. **API Response:** Returns the validated analysis as structured JSON.

## Gemini Integration and Model Selection

Google Gemini is the primary LLM provider used in this implementation.

### Why Gemini?

Gemini was selected as a practical choice for this application based on:

- Its ability to understand and analyze website content.
- Support for structured JSON generation.
- Integration with LangChain.
- Availability of cost-effective model options.
- Token usage information for monitoring API consumption.

This is an implementation choice rather than the result of a controlled benchmark against three different providers.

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

### Limitations of the Model Evaluation

Although the application supports provider configuration and includes an OpenAI integration, a controlled comparison of three LLM providers has not been conducted.

Consequently, no comparative accuracy or latency benchmark is claimed.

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
LLM_MODEL=your-gemini-model-name

GOOGLE_API_KEY=your-google-api-key
OPENAI_API_KEY=
```

The application supports the following provider configuration values:

- `gemini`
- `openai`

The selected provider must have its corresponding API key configured.

Obtain a Google Gemini API key through [Google AI Studio](https://aistudio.google.com/).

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
│   │   ├── competitor_service.py
│   │   ├── llm_service.py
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
├──docs/
│    ├──screenshots/
│       ├── 01-server-running.png
│       ├── 02-swagger-api-request.png
│       ├── 03-link-analysis-results.png
│       ├── 04-gemini-integration-logs.png
│       ├── 05-error-handling.png
│       ├── 06-test-results.png
│       └── link-analysis-response.json
│
├── tests/
│   ├── test_analysis_service.py
│   ├── test_link_analysis.py
│   ├── test_llm_service.py
│   ├── test_schemas.py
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

The latest verified test run completed with **89 passing tests**.

The test suite covers:

- URL validation and unsafe destinations.
- Website extraction and HTTP responses.
- Redirect handling and timeout limits.
- LLM configuration and provider failures.
- Structured output validation.
- Service and competitor evidence validation.
- API success and error responses.

## Screenshots and Evidence

The following screenshots demonstrate the API execution, website analysis workflow, LLM integration, error handling, and test results.

### 1. API Server Running
![API Server Running](docs/screenshots/01-server-running.png)

### 2. Swagger UI – POST /link-analysis
![Swagger API Request](docs/screenshots/02-swagger-api-request.png)

### 3. Website Analysis Results
![Link Analysis Results](docs/screenshots/03-link-analysis-results.png)

### 4. Gemini Integration Logs
![Gemini Integration Logs](docs/screenshots/04-gemini-integration-logs.png)

### 5. Error Handling
![Error Handling](docs/screenshots/05-error-handling.png)

### 6. Automated Test Results
![Test Results](docs/screenshots/06-test-results.png)

### Sample JSON Response

A complete sample response is available here:

[View Link Analysis JSON Response](docs/screenshots/link-analysis-response.json)

## Current Limitations

- Competitors are AI-generated suggestions, not independently researched or verified competitor records.
- Analysis quality depends on the website's accessible content and the selected LLM.
- JavaScript-rendered content that is not present in retrieved HTML may not be available for analysis.
- SEO recommendations are generated from extracted website content; the application does not perform live search-engine ranking analysis.
- Search volumes and social media ranking data are not retrieved.
- DNS validation and subsequent connection resolution are separate operations, so URL validation should not be treated as a complete substitute for network-level outbound restrictions.
- A controlled multi-provider LLM benchmark has not been conducted.

## Future Improvements

- Add independent competitor research and verification.
- Improve website extraction for JavaScript-heavy websites.
- Conduct controlled LLM comparisons for accuracy, latency, and cost.
- Add caching for repeated website analyses.
- Deploy the API with production-grade configuration and monitoring.

## License

This project was developed as a Python practical test and portfolio project.