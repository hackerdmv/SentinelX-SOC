import requests


def lookup_ip_geo(ip):
    try:
        response = requests.get(f"https://ipwho.is/{ip}", timeout=5)

        if response.status_code != 200:
            return {"enabled": False, "error": "Falha na API"}

        data = response.json()

        if data.get("success") is not True:
            return {"enabled": False, "error": "IP inválido"}

        return {
            "enabled": True,
            "ip": ip,
            "country": data.get("country"),
            "region": data.get("region"),
            "city": data.get("city"),
            "lat": data.get("latitude"),
            "lon": data.get("longitude"),
            "isp": data.get("connection", {}).get("isp"),
            "org": data.get("connection", {}).get("org"),
            "asn": data.get("connection", {}).get("asn"),
            "error": None
        }

    except Exception as e:
        return {
            "enabled": False,
            "error": "GeoIP indisponível"
        }