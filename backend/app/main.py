import asyncio
import os
import json
import logging

from fastapi import FastAPI
from fastapi.responses import StreamingResponse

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

from app.schemas import LinkAnalysisRequest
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


async def analysis_event_generator(url: str):

    yield_queue = asyncio.Queue()

    async def progress_callback(
        stage: str,
        status: str,
        message: str,
    ) -> None:
        await yield_queue.put({
            "stage": stage,
            "status": status,
            "message": message,
        })

    async def run_analysis():
        try:
            result = await run_link_analysis(
                url,
                progress_callback=progress_callback,
            )

            await yield_queue.put({
                "event": "result",
                "data": result.model_dump(mode="json"),
            })

        except WebsiteInputError as error:
            await yield_queue.put({
                "event": "error",
                "data": {
                    "status_code": 400,
                    "message": str(error),
                },
            })

        except WebsiteContentError as error:
            await yield_queue.put({
                "event": "error",
                "data": {
                    "status_code": 422,
                    "message": str(error),
                },
            })

        except WebsiteTimeoutError as error:
            await yield_queue.put({
                "event": "error",
                "data": {
                    "status_code": 504,
                    "message": str(error),
                },
            })

        except (WebsiteFetchError, LLMProviderError, LLMOutputError) as error:
            logger.warning(
                "Upstream analysis failure: %s",
                type(error).__name__,
            )

            await yield_queue.put({
                "event": "error",
                "data": {
                    "status_code": 502,
                    "message": "An upstream service failed during website analysis.",
                },
            })

        except LLMConfigurationError:
            logger.exception("LLM configuration error")

            await yield_queue.put({
                "event": "error",
                "data": {
                    "status_code": 500,
                    "message": "The analysis service is not configured correctly.",
                },
            })

        except ApplicationError:
            logger.exception("Unexpected application error")

            await yield_queue.put({
                "event": "error",
                "data": {
                    "status_code": 500,
                    "message": "An unexpected error occurred during website analysis.",
                },
            })

        except Exception:
            logger.exception("Unexpected error during website analysis")

            await yield_queue.put({
                "event": "error",
                "data": {
                    "status_code": 500,
                    "message": "An unexpected error occurred during website analysis.",
                },
            })

        finally:
            await yield_queue.put(None)

    task = asyncio.create_task(run_analysis())

    try:
        while True:
            event = await yield_queue.get()

            if event is None:
                break

            event_name = event.get("event", "progress")
            event_data = event.get("data", event)

            yield (
                f"event: {event_name}\n"
                f"data: {json.dumps(event_data)}\n\n"
            )

    finally:
        if not task.done():
            task.cancel()

        try:
            await task
        except asyncio.CancelledError:
            pass


@app.post("/link-analysis")
async def link_analysis(request: LinkAnalysisRequest):

    return StreamingResponse(
        analysis_event_generator(str(request.url)),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )