import socket
import pytest
from app.utils.validators import validate_public_url


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1",
        "http://10.0.0.1",
        "http://192.168.1.10",
        "http://169.254.169.254",
        "http://[::1]",
        "http://[fc00::1]",
        "http://[fe80::1]",
        "http://[::ffff:127.0.0.1]",
    ],
)
def test_reject_non_public_ip_addresses(url):

    with pytest.raises(
        ValueError,
        match="non-public IP address",
    ):
        validate_public_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://1.1.1.1",
        "https://[2606:4700:4700::1111]",
    ],
)
def test_accept_public_ip_addresses(url):

    assert validate_public_url(url) == url


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com",
        "file:///etc/passwd",
    ],
)
def test_reject_unsupported_schemes(url):

    with pytest.raises(ValueError):
        validate_public_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://user:password@example.com",
        "https://@example.com",
    ],
)
def test_reject_embedded_credentials(url):

    with pytest.raises(ValueError, match="credentials"):
        validate_public_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com:8443",
        "http://example.com:443",
    ],
)
def test_reject_unsupported_ports(url):

    with pytest.raises(ValueError, match="port"):
        validate_public_url(url)


@pytest.mark.parametrize(
    "hostname",
    [
        "localhost",
        "service.local",
        "server.internal",
        "metadata",
        "metadata.google.internal",
    ],
)
def test_reject_local_and_metadata_hostnames(hostname):

    with pytest.raises(ValueError):
        validate_public_url(f"https://{hostname}")


def test_accept_public_hostname(monkeypatch):

    def mock_getaddrinfo(host, port, type):
        return [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("93.184.216.34", port),
            )
        ]

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        mock_getaddrinfo,
    )

    result = validate_public_url("https://example.com")

    assert result == "https://example.com"


def test_reject_hostname_with_mixed_public_and_private_ips(
    monkeypatch,
):

    def mock_getaddrinfo(host, port, type):
        return [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("93.184.216.34", port),
            ),
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("192.168.1.10", port),
            ),
        ]

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        mock_getaddrinfo,
    )

    with pytest.raises(
        ValueError,
        match="non-public IP address",
    ):
        validate_public_url("https://example.com")


def test_reject_unresolvable_hostname(monkeypatch):

    def mock_getaddrinfo(host, port, type):
        raise socket.gaierror("DNS resolution failed")

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        mock_getaddrinfo,
    )

    with pytest.raises(
        ValueError,
        match="Unable to resolve",
    ):
        validate_public_url("https://example.com")



def test_reject_empty_dns_response(monkeypatch):

    def mock_getaddrinfo(host, port, type):
        return []

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        mock_getaddrinfo,
    )

    with pytest.raises(
        ValueError,
        match="did not resolve",
    ):
        validate_public_url("https://example.com")


def test_reject_private_ipv6_from_dns(monkeypatch):

    def mock_getaddrinfo(host, port, type):
        return [
            (
                socket.AF_INET6,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("fc00::1", port, 0, 0),
            )
        ]

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        mock_getaddrinfo,
    )

    with pytest.raises(
        ValueError,
        match="non-public IP address",
    ):
        validate_public_url("https://example.com")


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com:abc",
        "https://example.com:99999",
        "https://[invalid-ipv6",
    ],
)

def test_reject_malformed_urls(url):

    with pytest.raises(ValueError):
        validate_public_url(url)


@pytest.mark.parametrize(
    "url",
    [
        " https://example.com",
        "https://example.com ",
        "https://example.com\n",
        "https://exa mple.com",
    ],
)
def test_reject_urls_containing_whitespace(url, monkeypatch):

    def mock_getaddrinfo(host, port, type):
        return [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                socket.IPPROTO_TCP,
                "",
                ("93.184.216.34", port),
            )
        ]

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        mock_getaddrinfo,
    )

    with pytest.raises(ValueError, match="Invalid URL"):
        validate_public_url(url)