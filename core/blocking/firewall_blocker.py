"""Phase 1: simulation only; no operating-system changes."""
from ipaddress import ip_address
import re


def block_ip(ip):
    target = str(ip_address(ip))
    return {"status": "simulated", "target": target, "type": "ip"}


def block_domain(domain):
    target = domain.rstrip(".").encode("idna").decode("ascii").lower()
    if len(target) > 253 or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in target.split(".")):
        raise ValueError("Invalid domain")
    return {"status": "simulated", "target": target, "type": "domain"}
