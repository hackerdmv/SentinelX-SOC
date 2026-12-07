import os
import sys
import json
from datetime import datetime
from flask import Flask, render_template, request, send_file, session, abort
import secrets
import hmac
from core.utils.validators import validate_url, public_ip
from threading import Lock
from time import monotonic
from uuid import uuid4
from core.detection.risk_engine import classify

from modules.email_analyzer.header_analyzer import analyze_header
from modules.url_scanner.url_analyzer import analyze_url
from modules.campaign_detector.campaign_detector import register_indicator, detect_campaigns
from modules.threat_intel.virustotal import check_url_virustotal
from modules.threat_intel.geoip import lookup_ip_geo
from modules.threat_intel.shodan_intel import lookup_ip_shodan
from core.blocking.firewall_blocker import block_ip, block_domain


def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def reports_dir():
    path = resource_path("data/reports")
    os.makedirs(path, exist_ok=True)
    return path


def get_map_data():
    points = []

    try:
        for file in os.listdir(reports_dir()):
            if file.endswith(".json"):
                with open(os.path.join(reports_dir(), file), "r", encoding="utf-8") as f:
                    data = json.load(f)
                    geo = data.get("geoip_result", {})

                    if geo and geo.get("lat") and geo.get("lon"):
                        points.append({
                            "lat": geo.get("lat"),
                            "lon": geo.get("lon"),
                            "ip": geo.get("ip"),
                            "country": geo.get("country")
                        })
    except:
        pass

    return points


template_dir = resource_path("ui/dashboard/templates")
app = Flask(__name__, template_folder=template_dir)
app.secret_key = secrets.token_hex(32)
_request_lock = Lock()
_last_external = float("-inf")

def allow_external():
    global _last_external
    with _request_lock:
        now = monotonic()
        if now - _last_external < 60:
            return False
        _last_external = now
        return True
app.config.update(MAX_CONTENT_LENGTH=65536, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict")

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.route("/", methods=["GET", "POST"])
def dashboard():
    result = None
    campaigns = []
    status = "Dashboard carregado com sucesso."
    error = None

    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    if request.method == "POST":
        if not hmac.compare_digest(request.form.get("csrf_token", "").encode(), session["csrf_token"].encode()):
            abort(403)
        url = request.form.get("url", "")
        header = request.form.get("header", "")
        if len(url) > 2048 or len(header) > 32768:
            abort(400)
        if url:
            try:
                validate_url(url)
            except ValueError:
                abort(400)

        if not url and not header.strip():
            abort(400)
        external = request.form.get("share_url") == "yes" or request.form.get("share_ip") == "yes"
        if external and not allow_external():
            abort(429)
        email_result = {}
        url_result = {}
        geoip_result = {}
        shodan_result = {}

        try:
            if url:
                url_result = analyze_url(url)

                vt = check_url_virustotal(url) if request.form.get("share_url") == "yes" else {"enabled": False, "error": "Envio não autorizado"}
                url_result["virustotal"] = vt

            if header:
                email_result = analyze_header(header)
                ip = email_result.get("origin_ip")

                if ip and request.form.get("share_ip") == "yes":
                    try:
                        ip = public_ip(ip)
                    except ValueError:
                        ip = None
                else:
                    ip = None
                if ip:
                    geoip_result = lookup_ip_geo(ip)
                    shodan_result = lookup_ip_shodan(ip)

                    email_result["geoip"] = geoip_result
                    email_result["shodan"] = shodan_result

            result = {
                "email": email_result,
                "url": url_result,
                "geoip": geoip_result,
                "shodan": shodan_result
            }

            result.update(classify(url_result, email_result))
            report = {
                "classification": classify(url_result, email_result),
                "timestamp": str(datetime.now()),
                "url_result": url_result,
                "email_result": email_result,
                "geoip_result": geoip_result,
                "shodan": shodan_result
            }

            name = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid4().hex}.json"

            with open(os.path.join(reports_dir(), name), "w", encoding="utf-8") as f:
                json.dump(report, f, indent=4)

            status = "Análise parcial." if result["incomplete"] else "Análise concluída."

        except Exception as e:
            error = "Falha na análise. Resultado inconclusivo."
            status = "Análise incompleta."

    return render_template(
        "index.html",
        result=result,
        campaigns=campaigns,
        status=status,
        error=error,
        map_data=get_map_data()
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)