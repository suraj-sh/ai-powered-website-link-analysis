import asyncio
from urllib.parse import urljoin
import httpx
from bs4 import BeautifulSoup
from app.schemas import WebsiteContent
from app.utils.validators import validate_public_url
from app.exceptions import (
    WebsiteInputError,
    WebsiteContentError,
    WebsiteFetchError,
    WebsiteTimeoutError,
)

# Maximum HTML response size: 2 MB
MAX_RESPONSE_SIZE = 2 * 1024 * 1024

# Maximum text sent to the LLM later
MAX_CONTENT_LENGTH = 20000

# Maximum number of redirects
MAX_REDIRECTS = 5

MAX_FETCH_DURATION = 30.0

USER_AGENT = (
    "Mozilla/5.0 (compatible; AIWebsiteAnalyzer/1.0)"
)


async def validate_url(url: str) -> None:
    """
    Run DNS resolution and URL validation outside
    the main asynchronous event loop.
    """
    try:
        await asyncio.to_thread(validate_public_url, url)

    except ValueError as error:
        raise WebsiteInputError(str(error)) from error


async def _fetch_website(url: str) -> tuple[str, str]:
    """
    Fetch HTML content from a website.

    Redirect destinations are validated separately.
    """

    current_url = url
    timeout = httpx.Timeout(15.0, connect=5.0)

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml",
    }

    async with httpx.AsyncClient(
        timeout=timeout,
        follow_redirects=False,
        trust_env=False,
    ) as client:

        for redirect_count in range(MAX_REDIRECTS + 1):
            try:
                await validate_url(current_url)
            except WebsiteInputError as error:
                if redirect_count == 0:
                    raise

                raise WebsiteFetchError(
                    "Website redirected to an unsafe destination."
                ) from error

            try:
                async with client.stream(
                    "GET", current_url, headers=headers
                ) as response:

                    # Handle redirects manually.
                    if response.is_redirect:

                        if redirect_count == MAX_REDIRECTS:
                            raise WebsiteFetchError(
                                "Too many website redirects."
                            )

                        location = response.headers.get("location")

                        if not location:
                            raise WebsiteFetchError(
                                "Website redirect location is missing."
                            )

                        current_url = urljoin(current_url, location)
                        continue

                    # Convert remote HTTP errors into application errors.
                    try:
                        response.raise_for_status()

                    except httpx.HTTPStatusError as error:
                        raise WebsiteFetchError(
                            f"Website returned HTTP {error.response.status_code}."
                        ) from error

                    content_type = response.headers.get(
                        "content-type", ""
                    ).lower()

                    if (
                        "text/html" not in content_type
                        and "application/xhtml+xml" not in content_type
                    ):
                        raise WebsiteContentError(
                            "The provided URL does not return HTML content."
                        )

                    # Check declared response size.
                    content_length = response.headers.get("content-length")

                    if content_length:
                        try:
                            declared_size = int(content_length)

                        except ValueError as error:
                            raise WebsiteContentError(
                                "Invalid Content-Length header."
                            ) from error

                        if declared_size < 0:
                            raise WebsiteContentError(
                                "Invalid Content-Length header."
                            )

                        if declared_size > MAX_RESPONSE_SIZE:
                            raise WebsiteContentError(
                                "Website content is too large."
                            )

                    # Read response incrementally.
                    body = bytearray()

                    async for chunk in response.aiter_bytes():

                        body.extend(chunk)

                        if len(body) > MAX_RESPONSE_SIZE:
                            raise WebsiteContentError(
                                "Website content exceeds the size limit."
                            )

                    html = bytes(body).decode(
                        "utf-8",
                        errors="replace",
                    )

                   

                    return current_url, html

            except httpx.TimeoutException as error:
                raise WebsiteTimeoutError(
                    "The website request timed out."
                ) from error

            except httpx.RequestError as error:
                raise WebsiteFetchError(
                    "Unable to connect to the website."
                ) from error

    raise WebsiteFetchError("Unable to fetch website.")


async def fetch_website(url: str) -> tuple[str, str]:
    """
    Fetch website HTML within a fixed total time limit.
    """

    try:
        async with asyncio.timeout(MAX_FETCH_DURATION):
            return await _fetch_website(url)

    except TimeoutError as error:
        raise WebsiteTimeoutError(
            "Website request exceeded the total time limit."
        ) from error
    

def extract_content(url: str, html: str) -> WebsiteContent:
    """
    Parse HTML and extract useful website information
    """
    # Detect common anti-bot challenge pages.
    html_lower = html.lower()

    challenge_markers = [
        "awswafintegration",
        "challenge-container",
        "captcha",
        "verify that you're not a robot",
    ]

    if any(marker in html_lower for marker in challenge_markers):
        raise WebsiteFetchError(
            "Website access was blocked by an anti-bot challenge."
        )


    soup = BeautifulSoup(html, "html.parser")

    # Extract title
    title = (
        soup.title.get_text(strip=True)
        if soup.title
        else None
    )

    # Extract meta description
    meta_tag = soup.find(
        "meta",
        attrs={"name": "description"},
    )

    meta_description = (
        meta_tag.get("content", "").strip()
        if meta_tag
        else None
    )

    # Remove unnecessary HTML elements
    for tag in soup([
        "script",
        "style",
        "nav",
        "footer",
        "header",
        "noscript",
        "svg",
        "iframe",
        "form",
    ]):
        tag.decompose()

    # Prefer the main content area when available
    main_content = soup.find("main") or soup.find("article")

    if main_content:
        content_area = main_content
    else:
        content_area = soup.body or soup

    # Extract headings
    headings = [
        heading.get_text(" ", strip=True)
        for heading in content_area.find_all(
            ["h1", "h2", "h3"]
        )
    ]

    # Extract readable text
    content = content_area.get_text(
        separator=" ",
        strip=True,
    )

    # Normalize whitespace
    content = " ".join(content.split())

    # Limit the extracted text
    content = content[:MAX_CONTENT_LENGTH]

    if not content:
        raise WebsiteContentError("No readable content could be extracted from the website.")

    return WebsiteContent(
        url=url,
        title=title,
        meta_description=meta_description,
        headings=headings,
        content=content,
    )


async def extract_website(url: str) -> WebsiteContent:
    """
    Main extraction function.
    Fetches HTML and returns structured website content.
    """
    
    final_url, html = await fetch_website(url)

    return extract_content(final_url, html)