"""
JWT (JSON Web Token) Security Analysis Module
Detects and analyzes JWT tokens for common vulnerabilities
"""

import logging
import json
import base64
from typing import List, Dict, Optional

try:
    from backend.security_scanner import ScanResult
except ImportError:
    from security_scanner import ScanResult
import re

logger = logging.getLogger(__name__)


def analyze_jwt_tokens(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Analyze JWT tokens found in responses
    """
    findings = []

    logger.info("Analyzing JWT tokens")

    # Collect all responses
    responses_to_check = []

    try:
        # Check main URL
        response = session.get(target_url, timeout=10, verify=False)
        responses_to_check.append((target_url, response))

        # Check a few crawled URLs (limit to avoid excessive scanning)
        for url in crawled_urls[:10]:
            try:
                resp = session.get(url, timeout=5, verify=False)
                responses_to_check.append((url, resp))
            except BaseException:
                continue
    except Exception as e:
        logger.error(f"Failed to collect responses: {e}")
        return findings

    # Search for JWT tokens
    for url, response in responses_to_check:
        # Check headers
        for header_name, header_value in response.headers.items():
            if "authorization" in header_name.lower() or "token" in header_name.lower():
                jwt_findings = _analyze_token_value(
                    header_value, url, f"Header: {header_name}"
                )
                findings.extend(jwt_findings)

        # Check cookies
        for cookie_name, cookie_value in response.cookies.items():
            if "token" in cookie_name.lower() or "jwt" in cookie_name.lower():
                jwt_findings = _analyze_token_value(
                    cookie_value, url, f"Cookie: {cookie_name}"
                )
                findings.extend(jwt_findings)

        # Check response body
        jwt_pattern = r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"
        tokens_in_body = re.findall(jwt_pattern, response.text)

        for token in tokens_in_body[:5]:  # Limit to first 5 tokens
            jwt_findings = _analyze_token_value(token, url, "Response Body")
            findings.extend(jwt_findings)

    return findings


def _analyze_token_value(token_value: str, url: str, location: str) -> List[ScanResult]:
    """Analyze a potential JWT token"""
    findings = []

    # Extract JWT if it's in "Bearer <token>" format
    if "bearer " in token_value.lower():
        token_value = token_value.split("bearer ", 1)[1].strip()

    # Check if it looks like a JWT (has 3 parts separated by dots)
    parts = token_value.split(".")
    if len(parts) != 3:
        return findings

    try:
        # Decode header
        header_data = _decode_jwt_part(parts[0])
        payload_data = _decode_jwt_part(parts[1])

        if not header_data or not payload_data:
            return findings

        logger.info(f"JWT token found at {url}")

        # Check for "none" algorithm vulnerability
        if header_data.get("alg", "").lower() == "none":
            findings.append(
                ScanResult(
                    vuln_type="JWT None Algorithm",
                    severity="CRITICAL",
                    title='JWT Token Uses "none" Algorithm',
                    description=(
                        'The JWT token uses the "none" algorithm, which '
                        "allows attackers to forge tokens without any "
                        "signature validation."
                    ),
                    affected_url=url,
                    proof_of_concept=(
                        f"Location: {location}\n\nHeader: "
                        f"{json.dumps(header_data, indent=2)}\n"
                        f"Payload: {json.dumps(payload_data, indent=2)}\n\n"
                        f'The "alg" field is set to "none", '
                        f"bypassing signature verification."
                    ),
                    remediation=(
                        '1. Never use "none" as the signing '
                        "algorithm.\n"
                        "2. Enforce strong algorithms like RS256 or "
                        "HS256.\n"
                        "3. Validate the algorithm in the token "
                        "header."
                    ),
                    cvss_score=9.1,
                    cwe_id="CWE-347",
                )
            )

        # Check for weak algorithms
        weak_algorithms = ["hs256", "hs384", "hs512"]
        if header_data.get("alg", "").lower() in weak_algorithms:
            findings.append(
                ScanResult(
                    vuln_type="JWT Weak Algorithm",
                    severity="MEDIUM",
                    title="JWT Token Uses Weak Symmetric Algorithm",
                    description=(
                        f'The JWT token uses {header_data.get("alg")}, a '
                        f"symmetric algorithm that may be vulnerable to "
                        f"brute-force attacks if a weak secret is used."
                    ),
                    affected_url=url,
                    proof_of_concept=(
                        f"Location: {location}\n\n"
                        f'Algorithm: {header_data.get("alg")}\n'
                        f"Payload: {json.dumps(payload_data, indent=2)}"
                    ),
                    remediation=(
                        "Consider using asymmetric algorithms like RS256 for "
                        "better security. If using HS256, ensure a strong, "
                        "random secret key is used."
                    ),
                    cvss_score=5.3,
                    cwe_id="CWE-327",
                )
            )

        # Check for missing expiration
        if "exp" not in payload_data:
            findings.append(
                ScanResult(
                    vuln_type="JWT Missing Expiration",
                    severity="MEDIUM",
                    title="JWT Token Has No Expiration",
                    description=(
                        "The JWT token does not have an expiration time (exp "
                        "claim), allowing it to be valid indefinitely."
                    ),
                    affected_url=url,
                    proof_of_concept=(
                        f"Location: {location}\n\n"
                        f"Payload: {json.dumps(payload_data, indent=2)}\n\n"
                        f'No "exp" claim found.'
                    ),
                    remediation=(
                        'Always include an "exp" (expiration) claim in JWT '
                        "tokens. Set a reasonable expiration time (e.g., 15 "
                        "minutes for access tokens)."
                    ),
                    cvss_score=5.0,
                    cwe_id="CWE-613",
                )
            )

        # Check for sensitive data in payload
        sensitive_keys = ["password", "secret", "api_key", "apikey", "private_key"]
        found_sensitive = [
            k
            for k in payload_data.keys()
            if any(s in k.lower() for s in sensitive_keys)
        ]

        if found_sensitive:
            findings.append(
                ScanResult(
                    vuln_type="JWT Sensitive Data Exposure",
                    severity="HIGH",
                    title="JWT Token Contains Sensitive Data",
                    description=(
                        f"The JWT token payload contains potentially "
                        f'sensitive fields: {", ".join(found_sensitive)}'
                    ),
                    affected_url=url,
                    proof_of_concept=(
                        f"Location: {location}\n\n"
                        f"Sensitive fields found: {found_sensitive}\n"
                        f"Payload: {json.dumps(payload_data, indent=2)}"
                    ),
                    remediation=(
                        "Never store sensitive data like passwords or API "
                        "keys in JWT tokens. JWT payloads are only "
                        "base64-encoded and can be easily decoded."
                    ),
                    cvss_score=7.5,
                    cwe_id="CWE-200",
                )
            )

    except Exception as e:
        logger.debug(f"Error analyzing JWT: {e}")

    return findings


def _decode_jwt_part(part: str) -> Optional[Dict]:
    """Decode a JWT part (header or payload)"""
    try:
        # Add padding if necessary
        padding = 4 - len(part) % 4
        if padding != 4:
            part += "=" * padding

        decoded = base64.urlsafe_b64decode(part)
        return json.loads(decoded)
    except Exception:
        return None
