"""
Advanced CORS (Cross-Origin Resource Sharing) Exploitation Module
Tests for misconfigurations that allow unauthorized cross-origin access
"""

import logging
from typing import List

try:
    from backend.security_scanner import ScanResult
except ImportError:
    from security_scanner import ScanResult

logger = logging.getLogger(__name__)


def test_advanced_cors(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Test for advanced CORS misconfigurations
    """
    findings = []

    logger.info("Testing advanced CORS configurations")

    # Test various Origin headers
    test_origins = [
        "https://evil.com",
        "http://attacker.com",
        "null",  # Null origin bypass
        target_url.replace("https://", "https://evil."),
        # Subdomain bypass attempt
    ]

    for origin in test_origins:
        try:
            headers = {"Origin": origin}
            response = session.get(
                target_url, headers=headers, timeout=10, verify=False
            )

            # Check if origin is reflected
            acao_header = response.headers.get("Access-Control-Allow-Origin", "")
            acac_header = response.headers.get("Access-Control-Allow-Credentials", "")

            # Critical: Origin reflection with credentials
            if acao_header == origin and acac_header.lower() == "true":
                findings.append(
                    ScanResult(
                        vuln_type="CORS Origin Reflection with Credentials",
                        severity="CRITICAL",
                        title=(
                            "CORS Misconfiguration: Arbitrary Origin with "
                            "Credentials"
                        ),
                        description=(
                            f'The server reflects the Origin header "{origin}" '
                            f"and allows credentials. This allows any "
                            f"website to make authenticated requests on "
                            f"behalf of users."
                        ),
                        affected_url=target_url,
                        proof_of_concept=(
                            f"Request:\n"
                            f"GET {target_url}\n"
                            f"Origin: {origin}\n\n"
                            f"Response:\n"
                            f"Access-Control-Allow-Origin: {acao_header}\n"
                            f"Access-Control-Allow-Credentials: {acac_header}\n\n"
                            f"An attacker can host a malicious page that makes "
                            f"authenticated requests to your API."
                        ),
                        remediation=(
                            "1. Never reflect arbitrary origins when credentials "
                            "are allowed.\n"
                            "2. Use a strict whitelist of allowed origins.\n"
                            "3. Do not use wildcard (*) with credentials.\n"
                            "4. Validate the Origin header server-side."
                        ),
                        cvss_score=8.1,
                        cwe_id="CWE-942",
                    )
                )
                logger.warning(
                    f"CRITICAL CORS issue: Origin reflection with "
                    f"credentials for {origin}"
                )

            # High: Origin reflection (without credentials check)
            elif acao_header == origin:
                findings.append(
                    ScanResult(
                        vuln_type="CORS Origin Reflection",
                        severity="HIGH",
                        title="CORS Misconfiguration: Arbitrary Origin Reflection",
                        description=(
                            f'The server reflects the Origin header "{origin}". '
                            f"While credentials are not explicitly allowed, this "
                            f"may still be exploitable."
                        ),
                        affected_url=target_url,
                        proof_of_concept=f"Request:\n"
                        f"GET {target_url}\n"
                        f"Origin: {origin}\n\n"
                        f"Response:\n"
                        f"Access-Control-Allow-Origin: {acao_header}",
                        remediation=(
                            "Implement a strict whitelist of allowed origins. Do "
                            "not blindly reflect the Origin header."
                        ),
                        cvss_score=6.5,
                        cwe_id="CWE-942",
                    )
                )

            # Null origin bypass
            if origin == "null" and acao_header == "null":
                findings.append(
                    ScanResult(
                        vuln_type="CORS Null Origin Bypass",
                        severity="HIGH",
                        title='CORS Allows "null" Origin',
                        description=(
                            'The server allows requests from "null" origin. This '
                            "can be exploited via sandboxed iframes."
                        ),
                        affected_url=target_url,
                        proof_of_concept=f"Request:\n"
                        f"GET {target_url}\n"
                        f"Origin: null\n\n"
                        f"Response:\n"
                        f"Access-Control-Allow-Origin: null\n\n"
                        f"Exploit:\n"
                        f'<iframe sandbox="allow-scripts allow-top-navigation" '
                        f"src=\"data:text/html,<script>fetch('{target_url}')..."
                        f'</script>"></iframe>',
                        remediation=(
                            'Never allow "null" as a valid origin. '
                            "Block it explicitly."
                        ),
                        cvss_score=7.5,
                        cwe_id="CWE-942",
                    )
                )

        except Exception as e:
            logger.debug(f"Error testing CORS with origin {origin}: {e}")

    # Test for pre-flight request bypass
    if intensity == "aggressive":
        findings.extend(_test_preflight_bypass(target_url, session))

    return findings


def _test_preflight_bypass(target_url: str, session) -> List[ScanResult]:
    """Test for CORS pre-flight bypass vulnerabilities"""
    findings = []

    try:
        # Send OPTIONS request
        headers = {
            "Origin": "https://evil.com",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        }

        response = session.options(
            target_url, headers=headers, timeout=10, verify=False
        )

        acam_header = response.headers.get("Access-Control-Allow-Methods", "")
        acah_header = response.headers.get("Access-Control-Allow-Headers", "")

        # Check for overly permissive methods
        dangerous_methods = ["DELETE", "PUT", "PATCH"]
        allowed_dangerous = [m for m in dangerous_methods if m in acam_header.upper()]

        if allowed_dangerous:
            findings.append(
                ScanResult(
                    vuln_type="CORS Dangerous Methods Allowed",
                    severity="MEDIUM",
                    title=(
                        f"CORS Allows Dangerous Methods: "
                        f'{", ".join(allowed_dangerous)}'
                    ),
                    description=(
                        f"The server allows potentially dangerous HTTP "
                        f'methods via CORS: {", ".join(allowed_dangerous)}'
                    ),
                    affected_url=target_url,
                    proof_of_concept=(
                        f"OPTIONS {target_url}\n\n"
                        f"Access-Control-Allow-Methods: {acam_header}"
                    ),
                    remediation=(
                        "Only allow necessary HTTP methods. Avoid allowing "
                        "DELETE, PUT, or PATCH unless required."
                    ),
                    cvss_score=5.3,
                    cwe_id="CWE-942",
                )
            )

        # Check for wildcard header allowance
        if "*" in acah_header:
            findings.append(
                ScanResult(
                    vuln_type="CORS Wildcard Headers",
                    severity="LOW",
                    title="CORS Allows Wildcard Headers",
                    description=(
                        "The Access-Control-Allow-Headers is set to wildcard "
                        "(*), allowing any custom headers."
                    ),
                    affected_url=target_url,
                    proof_of_concept=(f"Access-Control-Allow-Headers: {acah_header}"),
                    remediation=(
                        "Explicitly whitelist required headers instead of "
                        "using wildcard."
                    ),
                    cvss_score=3.7,
                    cwe_id="CWE-942",
                )
            )

    except Exception as e:
        logger.debug(f"Error testing pre-flight: {e}")

    return findings
