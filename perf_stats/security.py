"""Security headers audit."""

from .models import SecurityAudit, SecurityHeaderResult


# Headers to check with their importance and notes
SECURITY_HEADERS = [
    {
        "header": "Strict-Transport-Security",
        "required": True,
        "note_missing": "No HSTS - browser won't enforce HTTPS",
        "note_present": "HTTPS enforced via HSTS",
    },
    {
        "header": "Content-Security-Policy",
        "required": True,
        "note_missing": "No CSP - vulnerable to XSS and injection attacks",
        "note_present": "CSP policy active",
    },
    {
        "header": "X-Content-Type-Options",
        "required": True,
        "expected": "nosniff",
        "note_missing": "No nosniff - browser may MIME-sniff responses",
        "note_present": "MIME sniffing prevented",
    },
    {
        "header": "X-Frame-Options",
        "required": True,
        "note_missing": "No X-Frame-Options - vulnerable to clickjacking",
        "note_present": "Clickjacking protection active",
    },
    {
        "header": "Permissions-Policy",
        "required": False,
        "note_missing": "No Permissions-Policy - browser features not restricted",
        "note_present": "Browser feature permissions restricted",
    },
    {
        "header": "Referrer-Policy",
        "required": False,
        "note_missing": "No Referrer-Policy - full referrer sent to other origins",
        "note_present": "Referrer policy set",
    },
    {
        "header": "X-XSS-Protection",
        "required": False,
        "note_missing": "No X-XSS-Protection (deprecated but still useful for older browsers)",
        "note_present": "XSS filter enabled (legacy)",
    },
    {
        "header": "Cross-Origin-Opener-Policy",
        "required": False,
        "note_missing": "No COOP - cross-origin window access not restricted",
        "note_present": "Cross-origin opener policy set",
    },
    {
        "header": "Cross-Origin-Embedder-Policy",
        "required": False,
        "note_missing": "No COEP - cross-origin embedding not restricted",
        "note_present": "Cross-origin embedder policy set",
    },
    {
        "header": "Cross-Origin-Resource-Policy",
        "required": False,
        "note_missing": "No CORP - cross-origin resource sharing not restricted",
        "note_present": "Cross-origin resource policy set",
    },
]

# Headers that should NOT be present (information leakage)
LEAKY_HEADERS = [
    {
        "header": "Server",
        "note": "Server header exposes software version",
    },
    {
        "header": "X-Powered-By",
        "note": "Exposes backend technology",
    },
    {
        "header": "X-AspNet-Version",
        "note": "Exposes ASP.NET version",
    },
    {
        "header": "X-AspNetMvc-Version",
        "note": "Exposes ASP.NET MVC version",
    },
]


def audit_security_headers(response_headers: dict) -> SecurityAudit:
    """Audit response headers for security best practices.

    Args:
        response_headers: The HTTP response headers dict.

    Returns:
        SecurityAudit with individual header results and overall score.
    """
    audit = SecurityAudit()
    headers_lower = {k.lower(): v for k, v in response_headers.items()}

    # Check required/recommended security headers
    for check in SECURITY_HEADERS:
        header_name = check["header"]
        header_lower = header_name.lower()
        present = header_lower in headers_lower

        result = SecurityHeaderResult(
            header=header_name,
            present=present,
            value=headers_lower.get(header_lower, ""),
        )

        if present:
            result.rating = "good"
            result.note = check["note_present"]

            # Check expected value if specified
            expected = check.get("expected")
            if expected and headers_lower[header_lower].lower() != expected.lower():
                result.rating = "warn"
                result.note = f"Present but value is '{headers_lower[header_lower]}' (expected '{expected}')"
        else:
            result.rating = "bad" if check["required"] else "warn"
            result.note = check["note_missing"]

        audit.headers.append(result)

    # Check for information leakage headers
    for check in LEAKY_HEADERS:
        header_name = check["header"]
        header_lower = header_name.lower()
        if header_lower in headers_lower:
            audit.headers.append(SecurityHeaderResult(
                header=header_name,
                present=True,
                value=headers_lower[header_lower],
                rating="info",
                note=f"{check['note']}: {headers_lower[header_lower]}",
            ))

    audit.total_checked = len(SECURITY_HEADERS)
    audit.total_present = sum(1 for h in audit.headers if h.present and h.rating == "good")

    # Score: percentage of required+recommended headers present
    if audit.total_checked > 0:
        audit.score = round(audit.total_present / audit.total_checked * 100)

    return audit
