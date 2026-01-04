"""
CSRF Testing Module
Tests for Cross-Site Request Forgery vulnerabilities
"""

import logging
from typing import List
from security_scanner import ScanResult

logger = logging.getLogger(__name__)


def test_csrf(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Test for CSRF vulnerabilities

    Checks:
    - Missing CSRF tokens in forms
    - Missing SameSite cookie attribute
    - Missing Referer validation
    """
    findings = []

    logger.info("Testing for CSRF vulnerabilities")

    # Check forms for CSRF tokens
    for form in forms:
        has_csrf_token = False

        # Look for common CSRF token field names
        csrf_field_names = [
            "csrf",
            "csrf_token",
            "_csrf",
            "token",
            "_token",
            "authenticity_token",
        ]

        for input_field in form["inputs"]:
            field_name = input_field["name"].lower()
            if any(csrf_name in field_name for csrf_name in csrf_field_names):
                has_csrf_token = True
                break

        if not has_csrf_token and form["method"] == "post":
            # Check if it's a state-changing form (login, update, delete, etc.)
            is_state_changing = _is_state_changing_form(form)

            if is_state_changing:
                method = form["method"]
                form_url = form["url"]
                findings.append(
                    ScanResult(
                        vuln_type="Cross-Site Request Forgery (CSRF)",
                        severity="MISCONFIGURATION",  # ChatGPT: Default to MISCONFIGURATION
                        title=f"Missing CSRF Token in {method.upper()} Form",
                        description=(
                            f"Form at {form_url} does not include CSRF protection. "
                            f"This could allow attackers to perform unauthorized actions "
                            f"on behalf of authenticated users."
                        ),
                        affected_url=form_url,
                        proof_of_concept=(
                            f"Form: {method.upper()} {form_url}\\n"
                            f"No CSRF token found in form fields"
                        ),
                        remediation=(
                            "1. Implement CSRF tokens (synchronizer token pattern)\\n"
                            "2. Use SameSite cookie attribute\\n"
                            "3. Verify Referer/Origin headers\\n"
                            "4. Consider double-submit cookie pattern"
                        ),
                        cvss_score=6.5,
                        cwe_id="CWE-352",
                        confidence="MEDIUM",  # Proof-based verification
                        requires_manual_review=True,  # ChatGPT: Auth issues need manual review
                    )
                )
                logger.warning(
                    f"CSRF vulnerability: Missing token in form at {form['url']}"
                )

    # Check cookies for SameSite attribute
    findings.extend(_check_cookie_security(session, target_url))

    return findings


def _is_state_changing_form(form: dict) -> bool:
    """Determine if a form likely performs state-changing operations"""
    # Check form action URL for state-changing keywords
    action_lower = form["url"].lower()
    state_changing_keywords = [
        "login",
        "logout",
        "signin",
        "signup",
        "register",
        "update",
        "edit",
        "delete",
        "remove",
        "create",
        "post",
        "submit",
        "save",
        "change",
        "add",
    ]

    if any(keyword in action_lower for keyword in state_changing_keywords):
        return True

    # Check input field names
    for input_field in form["inputs"]:
        field_name = input_field["name"].lower()
        field_type = input_field["type"].lower()

        # Password fields indicate authentication
        if field_type == "password":
            return True

        # Check for state-changing field names
        if any(keyword in field_name for keyword in state_changing_keywords):
            return True

    return False


def _check_cookie_security(session, url: str) -> List[ScanResult]:
    """Check session cookies for security attributes"""
    findings = []

    try:
        response = session.get(url, timeout=10, verify=False)

        # Check Set-Cookie headers
        set_cookies = response.headers.get("Set-Cookie", "")

        if set_cookies:
            # Check for SameSite attribute
            if "samesite" not in set_cookies.lower():
                findings.append(
                    ScanResult(
                        vuln_type="CSRF - Cookie Security",
                        severity="LOW",
                        title="Missing SameSite Cookie Attribute",
                        description=(
                            "Session cookies do not have the SameSite "
                            "attribute set. This can make the application "
                            "vulnerable to CSRF attacks."
                        ),
                        affected_url=url,
                        proof_of_concept=(
                            f"Set-Cookie header does not include SameSite "
                            f"attribute:\n{set_cookies}"
                        ),
                        remediation=(
                            "Add SameSite=Strict or SameSite=Lax to all "
                            "session cookies. SameSite=Strict provides "
                            "maximum protection, while Lax allows cookies on "
                            "top-level navigation."
                        ),
                        cvss_score=4.3,
                        cwe_id="CWE-352",
                    )
                )

            # Check for Secure flag
            if "secure" not in set_cookies.lower() and url.startswith("https"):
                findings.append(
                    ScanResult(
                        vuln_type="Cookie Security",
                        severity="MEDIUM",
                        title="Missing Secure Flag on Cookies",
                        description=(
                            "Cookies are set without the Secure flag on an "
                            "HTTPS site."
                        ),
                        affected_url=url,
                        proof_of_concept=(
                            f"Set-Cookie header missing Secure flag:\n" f"{set_cookies}"
                        ),
                        remediation=(
                            "Add Secure flag to all cookies on HTTPS sites to "
                            "prevent transmission over unencrypted "
                            "connections."
                        ),
                        cvss_score=5.3,
                        cwe_id="CWE-614",
                    )
                )

            # Check for HttpOnly flag
            if "httponly" not in set_cookies.lower():
                findings.append(
                    ScanResult(
                        vuln_type="Cookie Security",
                        severity="MEDIUM",
                        title="Missing HttpOnly Flag on Cookies",
                        description=(
                            "Session cookies do not have the HttpOnly flag, "
                            "making them accessible to JavaScript."
                        ),
                        affected_url=url,
                        proof_of_concept=(
                            f"Set-Cookie header missing HttpOnly flag:\n"
                            f"{set_cookies}"
                        ),
                        remediation=(
                            "Add HttpOnly flag to session cookies to prevent "
                            "XSS attacks from stealing session tokens."
                        ),
                        cvss_score=5.3,
                        cwe_id="CWE-1004",
                    )
                )

    except Exception as e:
        logger.debug(f"Error checking cookie security: {e}")

    return findings
