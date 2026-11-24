import ipaddress
import socket
from urllib.parse import urlsplit


BLOCKED_HOST_SUFFIXES = (
    ".localhost",
    ".local",
    ".internal",
)

BLOCKED_HOSTNAMES = {
    "localhost",
    "metadata",
    "metadata.google.internal",
}


def validate_public_url(url: str) -> str:
    """
    Validate that a URL uses HTTP/HTTPS and resolves exclusively
    to globally routable IP addresses.

    Raises ValueError if the URL is unsafe.

    Note:
        This performs DNS validation but does not pin the validated
        IP to the eventual HTTP connection.
        """
    
    # 1. Reject whitespace and control characters before parsing.
    if any(
        char.isspace() or ord(char) < 32 or ord(char) == 127
        for char in url
    ):
        raise ValueError("Invalid URL.")

    # 2. Parse the URL safely.
    try:
        parsed_url = urlsplit(url)   
    except ValueError as error:
        raise ValueError("Invalid URL.") from error

    # 3. Validate the scheme.
    scheme = parsed_url.scheme.lower()

    if scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS URLs are allowed.")

    # 4. Extract hostname.
    hostname = parsed_url.hostname

    if not hostname:
        raise ValueError("URL must contain a hostname.")

    # 5. Reject embedded credentials.
    if "@" in parsed_url.netloc:
        raise ValueError(
            "URLs containing credentials are not allowed."
        )

    # 6. Validate the port.
    try:
        port = parsed_url.port
    except ValueError as error:
        raise ValueError("Invalid port.") from error

    allowed_port = 80 if scheme == "http" else 443

    if port is not None and port != allowed_port:
        raise ValueError(
            f"Only port {allowed_port} is allowed for {scheme.upper()}."
        )

    # 7. Normalize hostname.
    hostname = hostname.rstrip(".").lower()

    try:
        hostname = hostname.encode("idna").decode("ascii")
    except UnicodeError as error:
        raise ValueError("Invalid hostname.") from error

    # 8. Reject known local and metadata hostnames.
    if (
        hostname in BLOCKED_HOSTNAMES
        or hostname.endswith(BLOCKED_HOST_SUFFIXES)
    ):
        raise ValueError(
            "Local and internal hostnames are not allowed."
        )

    # 9. Resolve the hostname or handle an IP literal.
    try:
        try:
            literal_ip = ipaddress.ip_address(hostname)

            resolved_ips = [literal_ip]

        except ValueError:
            addresses = socket.getaddrinfo(
                hostname,
                port or allowed_port,
                type=socket.SOCK_STREAM,
            )

            resolved_ips = [
                ipaddress.ip_address(address[4][0])
                for address in addresses
            ]

    except socket.gaierror as error:
        raise ValueError(
            "Unable to resolve website hostname."
        ) from error

    except (ValueError, OSError) as error:
        raise ValueError(
            "Unable to validate website IP address."
        ) from error

    if not resolved_ips:
        raise ValueError(
            "Hostname did not resolve to an IP address."
        )

    # 10. Reject the entire hostname if ANY address is non-public.
    for ip in resolved_ips:

        # Explicitly handle IPv4-mapped IPv6 addresses.
        if isinstance(ip, ipaddress.IPv6Address):
            if ip.ipv4_mapped is not None:
                ip = ip.ipv4_mapped

        if not ip.is_global:
            raise ValueError(
                "URL resolves to a non-public IP address."
            )

    return url