import os
import logging
from fastapi import FastAPI, HTTPException
from app.exceptions import (
    ApplicationError,
    WebsiteInputError,
    WebsiteContentError,
    WebsiteFetchError,
    WebsiteTimeoutError,
    LLMConfigurationError,
    LLMProviderError,
    LLMOutputError
)
from app.schemas import LinkAnalysisRequest, AnalysisResponse
from app.services.analysis_service import run_link_analysis
from fastapi.middleware.cors import CORSMiddleware


logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


app = FastAPI(
    title="AI-Powered Website Link Analysis API",
    description=(
        "Analyze websites using AI to generate competitor insights, "
        "SEO recommendations, target search queries, services, "
        "and audience profiles."
    ),
    version="1.0.0",
)

frontend_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:5173",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in frontend_origins
        if origin.strip()
    ],
    allow_credentials=False,
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)


@app.get("/")
async def root():
    return {
        "message": "AI-Powered Website Link Analysis API is running.",
        "docs": "/docs",
    }


@app.post(
    "/link-analysis",
    response_model=AnalysisResponse,
)
async def link_analysis(request: LinkAnalysisRequest):

    try:
        result = await run_link_analysis(str(request.url))
        return result

    except WebsiteInputError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except WebsiteContentError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        ) from error

    except WebsiteTimeoutError as error:
        raise HTTPException(
            status_code=504,
            detail=str(error),
        ) from error

    except (WebsiteFetchError, LLMProviderError, LLMOutputError) as error:
        logger.warning(
            "Upstream analysis failure: %s",
            type(error).__name__,
        )
        raise HTTPException(
            status_code=502,
            detail="An upstream service failed during website analysis.",
        ) from error

    except LLMConfigurationError as error:
        logger.exception("LLM configuration error")
        raise HTTPException(
            status_code=500,
            detail="The analysis service is not configured correctly.",
        ) from error

    except ApplicationError as error:
        logger.exception("Unexpected application error")
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during website analysis.",
        ) from error

    except Exception:
        logger.exception("Unexpected error during website analysis")
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during website analysis.",
        )