# SiteIntel — AI-Powered Website Link Analysis

SiteIntel is an AI-powered website analysis application that helps businesses understand their brand positioning, identify potential competitors, discover target search queries, and uncover SEO and audience insights.

The application combines a **React-based web interface** with a **FastAPI backend**. It extracts relevant website content, performs external competitor research using Tavily, and uses a Large Language Model (LLM) to generate structured business insights.

Users can submit a website URL through the web interface and explore the generated analysis through a dashboard or inspect the raw API response as JSON.

## Live Demo

SiteIntel is deployed on Vercel, with the frontend and backend hosted as independent applications.

- **[Live Web Application](https://siteintel-lake.vercel.app)**
- **[Backend API](https://siteintel-api.vercel.app)**
- **[Interactive API Documentation (Swagger UI)](https://siteintel-api.vercel.app/docs)**

The frontend communicates with the deployed FastAPI backend through the `/link-analysis` endpoint.

## Features

### Website and Business Analysis

- **Brand Analysis:** Identifies brand name, business category, and business overview.
- **Competitor Analysis:** Identifies potential competitors using external web research through Tavily, evaluates their relevance, and generates insights into brand strengths, competitive advantages, and market opportunities.
- **Competitor Source Validation:** Validates competitor research citations against retrieved source URLs and supporting content, distinguishing researched competitors from AI-suggested competitors.
- **Target Search Queries:** Generates exactly five platform-specific queries for Google, Facebook, Instagram, LinkedIn, and X.
- **SEO Recommendations:** Identifies relevant keywords and recommends improvements to page titles, meta descriptions, and supporting content.
- **Service Identification:** Identifies up to five services based on website evidence, distinguishing explicitly mentioned services from inferred recommendations.
- **Target Audience Analysis:** Identifies primary and secondary audiences, customer needs, industries, business types, and marketing segments.
- **Structured Responses:** Uses Pydantic models to validate the generated analysis.

### Web Interface

- **Interactive Landing Page:** Introduces SiteIntel and its website analysis capabilities.
- **Website Analysis Dashboard:** Presents generated insights in organized sections, including competitor research, SEO recommendations, services, search queries, and audience insights.
- **Dashboard and JSON Views:** Switch between the visual dashboard and the raw API response.
- **JSON Viewer:** Displays structured API output with syntax highlighting.
- **Copy and Download:** Copy or download the raw JSON analysis.
- **Theme Switching:** Supports light and dark themes.
- **Session-Based State:** Preserves the current analysis and theme preference during the browser session using session storage.
- **URL Validation:** Performs frontend validation and displays actionable error messages.
- **Real-Time Analysis Progress:** Displays live progress updates for each backend analysis stage using Server-Sent Events (SSE).
- **Analysis Status Handling:** Displays successful, partial, and failed analysis states, including interrupted connections and actionable error messages.
- **Responsive Interface:** Adapts the application layout to different screen sizes.

### Backend and Infrastructure

- **LLM Integration:** Uses Google Gemini through LangChain for website analysis.
- **External Research:** Uses Tavily for competitor discovery and supporting research.
- **Error Handling and Security:** Includes URL validation, SSRF protections, request timeouts, and controlled error responses.
- **Independent Applications:** Separates the frontend and backend so they can be developed and deployed independently.
- **Real-Time Progress Streaming:** Uses Server-Sent Events (SSE) to stream analysis progress, final results, and errors to the frontend.

## Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| React | Component-based user interface |
| TypeScript | Static typing |
| Vite | Frontend development server and build tooling |
| Tailwind CSS | Styling and responsive layouts |
| Lucide React | Interface icons |
| npm | Dependency management |

### Backend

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

### Deployment

| Platform | Purpose |
|---|---|
| Vercel | Frontend and backend hosting |
| GitHub | Source control and repository hosting |

## Architecture

SiteIntel follows a decoupled frontend-backend architecture.

The frontend handles user interaction and presentation, while the backend is responsible for website extraction, external research, AI analysis, evidence validation, and structured API responses.

### Application Architecture

```text
                 USER
                   |
                   v
          React + TypeScript
             (Frontend)
                   |
                   | HTTP POST
                   | /link-analysis
                   | SSE Response Stream
                   v
             FastAPI API
              (Backend)
                   |
          +--------+--------+
          |        |        |
          v        v        v
       Website   Tavily   Gemini
       Extract   Search    LLM
          |        |        |
          +--------+--------+
                   |
                   v
          Evidence Validation
                   |
                   v
          Pydantic Validation
                   |
                   v
          Structured JSON Response
                   |
                   v
            React Dashboard
```

### Processing Workflow

1. **User Input:** The user submits a website URL through the React interface.
2. **API Request:** The frontend sends the URL to `POST /link-analysis` and requests an SSE response stream.
3. **URL Validation:** The backend validates the URL and checks whether it points to a publicly accessible destination.
4. **Website Extraction:** HTTPX retrieves website HTML and BeautifulSoup extracts the title, meta description, headings, and relevant text content.
5. **Competitor Research:** Brand-related search queries are generated and Tavily retrieves relevant external search results.
6. **Focused Competitor Evidence:** The backend performs additional research to gather supporting evidence for potential competitors.
7. **LLM Analysis:** The extracted website information and retrieved research results are sent to the configured LLM provider through LangChain.
8. **Structured Output:** Pydantic schemas validate the generated analysis.
9. **Evidence Validation:** Explicitly identified services are checked against extracted website content, while competitor citations are checked against retrieved research sources.
10. **API Response:** The backend streams progress updates throughout processing and sends the final validated analysis or an error event.
11. **Frontend Rendering:** React updates the progress tracker and displays the completed analysis through the dashboard or JSON viewer.

## Tavily Integration and Competitor Research

The application uses Tavily to perform external web research and identify potential competitors based on the analyzed website's brand and business context.

If website extraction fails, the application attempts an alternative analysis workflow using external research results. Depending on the availability of research and LLM services, this can produce a full analysis or a research-only response.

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

Analyzes a publicly accessible business website and streams real-time processing updates using Server-Sent Events (SSE).

**Request Headers**

```http
Content-Type: application/json
Accept: text/event-stream
```

**Request Body**

```json
{
  "url": "https://example.com"
}
```

**SSE Event Types**

The endpoint streams the following event types:

| Event | Description |
|---|---|
| `progress` | Reports the current analysis stage, its status, and a descriptive message. |
| `result` | Returns the final validated analysis result. |
| `error` | Reports an error encountered during analysis. |

**Progress Event Structure**

```json
{
  "stage": "website_extraction",
  "status": "started",
  "message": "Extracting website content."
}
```

Supported stages:

- `website_extraction`
- `external_research`
- `competitor_evidence`
- `ai_analysis`
- `validation`

Supported progress statuses:

- `started`
- `completed`
- `failed`
- `fallback`

**Result Event**

The `result` event contains either:

- `AnalysisResponse` — Full website intelligence generated successfully.
- `ResearchOnlyResponse` — External research results available when full website analysis cannot be completed.

**Error Event Structure**

```json
{
  "status_code": 500,
  "message": "Website analysis failed."
}
```

**Response Handling**

The frontend reads the SSE stream and updates the progress tracker as events arrive. Once a `result` event is received, the returned analysis is displayed in the dashboard or JSON viewer.

Errors occurring during analysis are communicated through SSE error events. HTTP errors returned before streaming begins are handled as regular HTTP responses.

If the connection is interrupted before a result is received, the frontend displays an appropriate error state. The analysis cannot currently be resumed, and the user must submit a new request.

### Interactive API Documentation

When running locally, access Swagger UI at:

`http://localhost:8000/docs`

The deployed API documentation is available at:

[https://siteintel-api.vercel.app/docs](https://siteintel-api.vercel.app/docs)

## Installation and Setup

The frontend and backend are maintained as separate applications within the same repository. Each has its own dependencies and environment configuration.

### Prerequisites

- Node.js and npm
- Python 3.11 or later (required for live analysis)
- [uv](https://docs.astral.sh/uv/) (recommended for Python dependency management)
- Google Gemini API key (required for live analysis)
- Tavily API key (optional, required for external competitor research)

### 1. Clone the Repository

```bash
git clone https://github.com/suraj-sh/ai-powered-website-link-analysis.git ai_link_analysis
cd ai_link_analysis
```

### 2. Backend Setup

Navigate to the backend directory:

```powershell
cd backend
```

Create a Python virtual environment:

```powershell
uv venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the pinned dependency versions:

```powershell
uv pip install -r requirements-lock.txt
```

Alternatively, install the direct dependencies:

```powershell
uv pip install -r requirements.txt
```

If you do not use uv, you can create the environment and install dependencies using Python and pip:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
```

### 3. Configure Backend Environment Variables

Create the backend environment file using the provided template.

From the `backend/` directory, run:

```powershell
Copy-Item .env.example .env
```

The application supports the following provider configuration values:

- `gemini`
- `openai`

The selected provider must have its corresponding API key configured.

Obtain a Google Gemini API key through [Google AI Studio](https://aistudio.google.com/).

Obtain a Tavily API key through [Tavily](https://tavily.com/).

The Tavily API key is required for external competitor research. If it is not configured, competitor research cannot run, but the main website analysis can continue without it.

`FRONTEND_ORIGINS` specifies the frontend origins permitted to make browser-based API requests. The local development origin is `http://localhost:5173`. For production, configure the deployed frontend URL in the backend hosting environment.

Never commit the actual `.env` file or expose API keys in the repository.

### 4. Run the Backend

From the `backend/` directory, start FastAPI:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

The API will be available at:

`http://localhost:8000`

Swagger documentation:

`http://localhost:8000/docs`

### 5. Frontend Setup

Open a separate terminal and navigate to the frontend directory from the project root:

```powershell
cd frontend
```

Install dependencies:

```powershell
npm install
```

### 6. Configure Frontend Environment Variables

The frontend supports two modes: **Mock Mode** for exploring the dashboard without a backend, and **Live Mode** for performing actual website analysis.

#### Mock Mode — Explore the UI Without an LLM

Create or update `frontend/.env`:

```env
VITE_USE_MOCK_DATA=true
```

In mock mode, the frontend loads the included sample response from `src/mocks/unacademy-response.json` instead of making an API request.

This allows you to explore the dashboard and its visualisations without running the backend, configuring API keys, or consuming LLM credits.

#### Live Mode — Perform Actual Website Analysis

For local development with the backend running:

```env
VITE_API_URL=http://localhost:8000/link-analysis
VITE_USE_MOCK_DATA=false
```

In live mode, the frontend sends requests to the FastAPI backend for actual website analysis.

#### Environment Configuration

- `frontend/.env` — Local development configuration.
- `frontend/.env.example` — Example configuration committed to the repository.
- Vercel deployments use environment variables configured in the Vercel project settings.

For the deployed frontend, configure:

```env
VITE_API_URL=https://siteintel-api.vercel.app/link-analysis
VITE_USE_MOCK_DATA=false
```

Restart the Vite development server after changing environment variables.

**Note:** Vite variables prefixed with `VITE_` are exposed to browser-side code. Never store private API keys or secrets in frontend environment variables.

### 7. Run the Frontend

Start the Vite development server:

```powershell
npm run dev
```

The frontend will normally be available at:

`http://localhost:5173`

For live analysis, make sure the FastAPI backend is running before submitting a website URL. Mock Mode does not require the backend.

### 8. Build the Frontend for Production

To generate the optimized production build:

```powershell
npm run build
```

Vite generates the production files inside:

```text
frontend/dist/
```

The `dist/` directory contains the optimized static files generated by Vite. Vercel serves these files as the deployed frontend application.

To preview the production build locally:

```powershell
npm run preview
```

## Environment Configuration

SiteIntel uses separate environment configuration for local development and production.

| Configuration | Local Development | Production |
|---|---|---|
| Frontend API URL | `http://localhost:8000/link-analysis` | `https://siteintel-api.vercel.app/link-analysis` |
| Frontend origin | `http://localhost:5173` | `https://siteintel-lake.vercel.app` |
| Backend API keys | `backend/.env` | Vercel environment variables |
| Frontend configuration | `frontend/.env` | Vercel environment variables |

The backend uses `FRONTEND_ORIGINS` to configure CORS, allowing requests from the specified frontend origins.

The frontend uses `VITE_API_URL` to select the backend API endpoint. Local and production configurations are managed separately through their respective environment variables.

Production environment variables are configured through the Vercel project settings.

## Deployment

SiteIntel uses Vercel to deploy the frontend and backend independently from a single GitHub repository.

### Backend Deployment — Vercel

The FastAPI backend is deployed as a Vercel project.

| Setting | Value |
|---|---|
| Project Root Directory | `backend` |
| Framework Preset | Other |
| Build Command | Default / automatic |
| Output Directory | Default / automatic |

The backend is deployed at:

`https://siteintel-api.vercel.app`

Configure the following environment variables in the Vercel project settings:

- `LLM_PROVIDER`
- `LLM_MODEL`
- `GOOGLE_API_KEY`
- `OPENAI_API_KEY` (if using the OpenAI provider)
- `TAVILY_API_KEY`
- `FRONTEND_ORIGINS`

Set the production `FRONTEND_ORIGINS` value to:

```env
FRONTEND_ORIGINS=https://siteintel-lake.vercel.app
```

### Frontend Deployment — Vercel

The React application is deployed as a separate Vercel project.

| Setting | Value |
|---|---|
| Project Root Directory | `frontend` |
| Framework Preset | Vite |
| Build Command | `npm run build` |
| Output Directory | `dist` |

The frontend is deployed at:

`https://siteintel-lake.vercel.app`

Configure the following environment variables in the Vercel project settings:

```env
VITE_API_URL=https://siteintel-api.vercel.app/link-analysis
VITE_USE_MOCK_DATA=false
```

The frontend and backend can be built, deployed, and updated independently.

### CORS Configuration

FastAPI uses CORS middleware to restrict browser-based requests to configured frontend origins.

For local development:

```env
FRONTEND_ORIGINS=http://localhost:5173
```

For production:

```env
FRONTEND_ORIGINS=https://siteintel-lake.vercel.app
```

Multiple origins can be configured as a comma-separated list.

CORS is a browser security mechanism and should not be treated as authentication or API access control.

### Deployment Considerations

- Backend API keys are configured through Vercel environment variables, not committed files.
- The frontend contains only public configuration values, such as the API URL.
- The frontend and backend use separate Vercel projects.
- Changes to the frontend do not require rebuilding the backend unless backend changes are also made.
- Pushing changes to the connected GitHub repository triggers deployments through Vercel's Git integration.
- Changes to environment variables require a new deployment to take effect.

## Project Structure

```text
ai_link_analysis/
│
├── backend/
│   ├── app/
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── analysis_service.py
│   │   │   ├── llm_service.py
│   │   │   ├── tavily_service.py
│   │   │   └── website_extractor.py
│   │   │
│   │   ├── utils/
│   │   │   ├── __init__.py
│   │   │   └── validators.py
│   │   │
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── exceptions.py
│   │   ├── main.py
│   │   └── schemas.py
│   │
│   ├── tests/
│   │   ├── test_analysis_service.py
│   │   ├── test_link_analysis.py
│   │   ├── test_llm_service.py
│   │   ├── test_schemas.py
│   │   ├── test_tavily_service.py
│   │   ├── test_validators.py
│   │   └── test_website_extractor.py
│   │
│   ├── .env.example
│   ├── requirements.txt
│   └── requirements-lock.txt
│
│
├── frontend/
│   ├── public/
│   │   └── favicon.svg
│   │
│   ├── src/
│   │   ├── components/
│   │   │   └── dashboard/
│   │   │       ├── AnalysisDashboard.tsx
│   │   │       ├── AudienceSection.tsx
│   │   │       ├── JsonViewer.tsx
│   │   │       ├── SearchQuerySection.tsx
│   │   │       ├── SEOSection.tsx
│   │   │       └── ServicesSection.tsx
│   │   │
│   │   ├── mocks/
│   │   │   └── unacademy-response.json
│   │   │
│   │   ├── App.css
│   │   ├── App.tsx
│   │   ├── index.css
│   │   ├── main.tsx
│   │   └── types.tsx
│   │
│   ├── .env.example
│   ├── package.json
│   ├── package-lock.json
│   ├── index.html
│   └── vite.config.ts
│
├── .gitignore
└── README.md
```

**Environment configuration:** The repository includes `.env.example` files in both the `backend/` and `frontend/` directories as configuration templates.

Before running the application locally, create the corresponding `.env` files:

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

Configure the required environment variables in these files. For the backend, add your API keys where required.

The `.env` file is excluded from version control to prevent environment-specific configuration and secrets from being committed.

Generated and local-only directories such as `.venv/`, `node_modules/`, and `dist/` are also excluded from version control.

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

The backend uses Pytest for automated testing.

Run the complete test suite from the `backend/` directory:

```powershell
python -m pytest -v
```

Check installed dependency compatibility:

```powershell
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

The frontend can be built using:

```powershell
cd frontend
npm run build
```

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
- The application does not currently include user authentication, persistent server-side analysis history, or a database.
- Analysis progress is streamed through SSE, but interrupted analyses are not persisted or resumable. Users must submit a new request to restart an analysis.

## Future Improvements

- Improve competitor source quality assessment and claim-level evidence verification.
- Evaluate competitor research relevance across a broader set of websites.
- Improve website extraction for JavaScript-heavy websites.
- Conduct controlled LLM comparisons for accuracy, latency, and cost.
- Add caching for repeated website analyses.
- Introduce persistent analysis history and user accounts if required.
- Improve monitoring, logging, and production observability.
- Expand frontend error handling and reporting for website extraction and upstream service failures.