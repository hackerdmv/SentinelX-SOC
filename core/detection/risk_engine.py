"""Shared risk classification; missing intelligence is not proof of safety."""

def classify(url=None, email=None):
    url, email = url or {}, email or {}
    scores = [r["risk_score"] for r in (url, email) if isinstance(r.get("risk_score"), (int, float))]
    vt = url.get("virustotal", {})
    incomplete = bool(url and (not vt.get("enabled") or vt.get("error") or vt.get("status") != "completed"))
    if vt.get("malicious", 0) > 0:
        scores.append(80)
    elif vt.get("suspicious", 0) > 0:
        scores.append(40)
    score = max(0, min(100, max(scores))) if scores else None
    severity = ("CRÍTICO" if score >= 80 else "ALTO" if score >= 60 else "MÉDIO" if score >= 40 else "BAIXO") if score is not None else "INCONCLUSIVO"
    if incomplete and severity == "BAIXO":
        severity = "INCONCLUSIVO"
    return {"final_score": score, "severity": severity, "incomplete": incomplete or score is None}
