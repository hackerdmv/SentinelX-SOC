import os
import time
from urllib.parse import quote
import requests
from core.utils.validators import validate_url


def check_url_virustotal(url):
    key = os.getenv("VT_API_KEY", "").strip()
    def failure(status, error):
        return {"enabled": bool(key), "status": status, "error": error}
    if not key:
        return failure("disabled", "API Key não configurada")
    try:
        validate_url(url)
        headers = {"x-apikey": key}
        response = requests.post("https://www.virustotal.com/api/v3/urls", headers=headers, data={"url": url}, timeout=5, allow_redirects=False)
        if response.status_code not in (200, 202):
            return failure("rate_limited" if response.status_code == 429 else "error", f"HTTP {response.status_code}")
        analysis_id = quote(response.json()["data"]["id"], safe="")
        for attempt in range(3):
            time.sleep(2 ** attempt)
            response = requests.get(f"https://www.virustotal.com/api/v3/analyses/{analysis_id}", headers=headers, timeout=5, allow_redirects=False)
            if response.status_code != 200:
                return failure("rate_limited" if response.status_code == 429 else "error", f"HTTP {response.status_code}")
            data = response.json()["data"]["attributes"]
            if data.get("status") == "completed":
                stats = data["stats"]
                return {"enabled": True, "status": "completed", "error": None, **{k: int(stats[k]) for k in ("malicious", "suspicious", "harmless", "undetected")}}
        return failure("pending", "Análise inconclusiva")
    except (ValueError, KeyError, TypeError, requests.RequestException):
        return failure("error", "VirusTotal indisponível")
