"""Pure helpers: code generation, URL validation, user-agent classification."""
import ipaddress
import re
import secrets
from urllib.parse import urlparse

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]{3,32}$")
RESERVED = {"api", "static", "docs", "openapi", "health", "favicon.ico", "redoc"}


class ValidationError(ValueError):
    pass


def encode_base62(n):
    if n < 0:
        raise ValueError("negative")
    if n == 0:
        return ALPHABET[0]
    out = []
    while n:
        n, r = divmod(n, 62)
        out.append(ALPHABET[r])
    return "".join(reversed(out))


def random_code(length=6):
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def validate_alias(alias):
    if not ALIAS_RE.match(alias):
        raise ValidationError("Alias must be 3-32 characters: letters, digits, - or _.")
    if alias.lower() in RESERVED:
        raise ValidationError("That alias is reserved.")
    return alias


def validate_url(url, own_host=None):
    url = (url or "").strip()
    if len(url) > 2048:
        raise ValidationError("URL is too long (max 2048 characters).")
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValidationError("Only http and https URLs can be shortened.")
    host = parsed.hostname
    if not host:
        raise ValidationError("URL has no host.")
    if own_host and host.lower() == own_host.lower().split(":")[0]:
        raise ValidationError("Cannot shorten a link that points back to this service.")
    if host.lower() == "localhost" or host.lower().endswith(".local"):
        raise ValidationError("Private or local addresses are not allowed.")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ValidationError("Private or local addresses are not allowed.")
    except ValueError as exc:
        if isinstance(exc, ValidationError):
            raise
    return url


def classify_device(user_agent):
    ua = (user_agent or "").lower()
    if not ua:
        return "unknown"
    if any(b in ua for b in ("bot", "crawler", "spider", "preview", "curl", "python-requests")):
        return "bot"
    if "ipad" in ua or "tablet" in ua:
        return "tablet"
    if "mobi" in ua or "iphone" in ua or "android" in ua:
        return "mobile"
    return "desktop"


def referrer_host(referrer):
    if not referrer:
        return "direct"
    host = urlparse(referrer).hostname
    return host or "direct"
