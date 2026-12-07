from ipaddress import ip_address
from urllib.parse import urlsplit
import re


def validate_url(value):
    if not isinstance(value, str) or not value or len(value) > 2048 or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value) or "\\" in value:
        raise ValueError("Invalid URL")
    parsed = urlsplit(value)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username is not None or parsed.password is not None:
        raise ValueError("Invalid URL")
    _ = parsed.port
    host = parsed.hostname.rstrip(".")
    try:
        ip_address(host)
    except ValueError:
        host = host.encode("idna").decode("ascii")
        if len(host) > 253 or not all(re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", part) for part in host.split(".")):
            raise ValueError("Invalid hostname")
    return parsed


def public_ip(value):
    ip = ip_address(value)
    if not ip.is_global or ip.is_multicast:
        raise ValueError("Non-public IP")
    return str(ip)
