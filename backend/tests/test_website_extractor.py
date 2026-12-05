import httpx
import pytest
import respx
import asyncio

from app.services.website_extractor import (
    fetch_website,
    extract_content,
    extract_website,
)

from app.exceptions import (
    WebsiteInputError,
    WebsiteContentError,
    WebsiteFetchError,
    WebsiteTimeoutError,
)


@pytest.mark.asyncio
@respx.mock
async def test_fetch_website_success():
    url = "https://example.com"

    respx.get(url).mock(
        return_value=httpx.Response(
            200,
            headers={"content-type": "text/html; charset=utf-8"},
            text="<html><body><h1>Example Website</h1></body></html>",
        )
    )

    final_url, html = await fetch_website(url)

    assert final_url == url
    assert "Example Website" in html


def test_extract_content_success():
    html = """
    <html>
        <head>
            <title>Example Business</title>
            <meta name="description" content="We provide software services.">
        </head>
        <body>
            <header>Navigation menu</header>
            <main>
                <h1>Welcome to Example Business</h1>
                <h2>Our Services</h2>
                <p>We build custom software applications.</p>
            </main>
            <footer>Copyright 2026</footer>
            <script>alert("ignore this")</script>
        </body>
    </html>
    """

    result = extract_content("https://example.com", html)

    assert result.title == "Example Business"
    assert result.meta_description == "We provide software services."
    assert "Welcome to Example Business" in result.headings
    assert "Our Services" in result.headings
    assert "custom software applications" in result.content
    assert "Navigation menu" not in result.content
    assert "Copyright 2026" not in result.content
    assert "alert" not in result.content


def test_extract_content_rejects_empty_page():
    html = """
    <html>
        <head><title>Empty Page</title></head>
            <body>
                <script>console.log("nothing")</script>
            </body>
    </html>
    """

    with pytest.raises(WebsiteContentError, match="No readable content could be extracted"):
        extract_content("https://example.com", html)


@pytest.mark.asyncio
@respx.mock
async def test_fetch_website_follows_valid_redirect():
    original_url = "https://example.com"
    redirected_url = "https://example.org"

    respx.get(original_url).mock(
        return_value=httpx.Response(
            302,
            headers={"location": redirected_url},
        )
    )

    respx.get(redirected_url).mock(
        return_value=httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body><h1>Redirected Page</h1></body></html>",
        )
    )

    final_url, html = await fetch_website(original_url)

    assert final_url == redirected_url
    assert "Redirected Page" in html


@pytest.mark.asyncio
@respx.mock
async def test_fetch_website_rejects_non_html_response():
    url = "https://example.com"

    respx.get(url).mock(
        return_value=httpx.Response(
            200,
            headers={"content-type": "application/pdf"},
            content=b"PDF content",
        )
    )

    with pytest.raises(WebsiteContentError, match="does not return HTML"):
        await fetch_website(url)


@pytest.mark.asyncio
@respx.mock
async def test_fetch_website_rejects_oversized_content_length():
    url = "https://example.com"

    respx.get(url).mock(
        return_value=httpx.Response(
            200,
            headers={
                "content-type": "text/html",
                "content-length": str(3 * 1024 * 1024),
            },
            text="<html></html>",
        )
    )

    with pytest.raises(WebsiteContentError, match="too large"):
        await fetch_website(url)


@pytest.mark.asyncio
@respx.mock
async def test_fetch_website_rejects_redirect_to_private_ip(monkeypatch):

    original_url = "https://example.com"
    private_url = "http://127.0.0.1"

    respx.get(original_url).mock(
        return_value=httpx.Response(
            302,
            headers={"location": private_url},
        )
    )

    from app.services import website_extractor

    async def mock_validate_url(url):
        if url == private_url:
            raise WebsiteInputError(
                "URL resolves to a non-public IP address."
            )

    # Install the mock before calling fetch_website().
    monkeypatch.setattr(
        website_extractor,
        "validate_url",
        mock_validate_url,
    )

    with pytest.raises(
        WebsiteFetchError,
        match="unsafe destination",
    ):
        await fetch_website(original_url)

@pytest.mark.asyncio
@respx.mock
async def test_fetch_website_rejects_too_many_redirects(monkeypatch):
    from app.services import website_extractor

    base_url = "https://example.com"

    # Simulate six consecutive redirects.
    for index in range(6):
        current_url = (
            base_url if index == 0
            else f"https://example{index}.com"
        )

        next_url = f"https://example{index + 1}.com"

        respx.get(current_url).mock(
            return_value=httpx.Response(
                302,
                headers={"location": next_url},
            )
        )

    validation_calls = []

    async def mock_validate_url(url):
        validation_calls.append(url)

    monkeypatch.setattr(
        website_extractor,
        "validate_url",
        mock_validate_url,
    )

    with pytest.raises(
        WebsiteFetchError,
        match="Too many website redirects",
    ):
        await fetch_website(base_url)

    # Initial request + five permitted redirects.
    assert len(validation_calls) == 6


@pytest.mark.asyncio
@respx.mock
async def test_fetch_website_rejects_invalid_content_length():
    url = "https://example.com"

    respx.get(url).mock(
        return_value=httpx.Response(
            200,
            headers={
                "content-type": "text/html",
                "content-length": "not-a-number",
            },
            text="<html><body>Example</body></html>",
        )
    )

    with pytest.raises(WebsiteContentError, match="Invalid Content-Length"):
        await fetch_website(url)


@pytest.mark.asyncio
@respx.mock
async def test_fetch_website_rejects_oversized_stream_without_content_length(monkeypatch):
    from app.services import website_extractor

    url = "https://example.com"

    monkeypatch.setattr(website_extractor, "MAX_RESPONSE_SIZE", 100)

    respx.get(url).mock(
        return_value=httpx.Response(
            200,
            headers={"content-type": "text/html"},
            stream=httpx.ByteStream(b"A" * 101),
        )
    )

    with pytest.raises(WebsiteContentError, match="exceeds the size limit"):
        await fetch_website(url)


@pytest.mark.asyncio
@respx.mock
async def test_fetch_website_rejects_redirect_without_location():
    url = "https://example.com"

    respx.get(url).mock(
        return_value=httpx.Response(302)
    )

    with pytest.raises(
        WebsiteFetchError,
        match="redirect location is missing",
    ):
        await fetch_website(url)


@pytest.mark.asyncio
@respx.mock
async def test_fetch_website_follows_relative_redirect():
    original_url = "https://example.com"
    redirected_url = "https://example.com/about"

    route = respx.get(original_url).mock(
        side_effect=[
            httpx.Response(
                302,
                headers={"location": "/about"},
            ),
            httpx.Response(
                200,
                headers={"content-type": "text/html"},
                text="<html><body><h1>About Us</h1></body></html>",
            ),
        ]
    )

    final_url, html = await fetch_website(original_url)

    assert final_url == redirected_url
    assert "About Us" in html
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_fetch_website_handles_http_error():
    url = "https://example.com"

    respx.get(url).mock(
        return_value=httpx.Response(404)
    )

    with pytest.raises(
        WebsiteFetchError,
        match="HTTP 404",
    ):
        await fetch_website(url)


@pytest.mark.asyncio
@respx.mock
async def test_fetch_website_enforces_total_duration_limit(monkeypatch):
    from app.services import website_extractor

    url = "https://example.com"

    monkeypatch.setattr(
        website_extractor,
        "MAX_FETCH_DURATION",
        0.01,
    )

    async def slow_response():
        await asyncio.sleep(0.1)
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<html><body>Slow response</body></html>",
        )

    async def delayed_handler(request):
        return await slow_response()

    respx.get(url).mock(side_effect=delayed_handler)

    with pytest.raises(
        WebsiteTimeoutError,
        match="total time limit",
    ):
        await fetch_website(url)