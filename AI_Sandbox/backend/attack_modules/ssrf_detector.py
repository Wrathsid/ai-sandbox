"""
Server-Side Request Forgery (SSRF) Detection Module
Tests for OWASP A10:2021 - Server-Side Request Forgery
"""

import logging
from typing import List
from security_scanner import ScanResult


logger = logging.getLogger(__name__)


def test_ssrf(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Test for Server-Side Request Forgery vulnerabilities

    Tests:
    - AWS metadata endpoint exploitation (169.254.169.254)
    - Internal IP access attempts
    - URL validation bypass
    """
    findings = []

    logger.info("Testing for SSRF vulnerabilities")

    try:
        # parsed = urlparse(target_url) (unused)

        # SSRF payloads - targeting cloud metadata and internal resources
        ssrf_payloads = [
            # AWS IMDSv1 (most critical for AWS infrastructure)
            "http://169.254.169.254/latest/meta-data/",
            "http://169.254.169.254/latest/meta-data/iam/" "security-credentials/",
            # Internal IPs
            "http://127.0.0.1",
            "http://localhost",
            "http://192.168.1.1",
            "http://10.0.0.1",
            # Bypass techniques
            "http://[::1]",  # IPv6 localhost
            "http://2130706433",  # Decimal IP for 127.0.0.1
        ]

        # Common SSRF parameter names
        ssrf_params = [
            "url",
            "uri",
            "path",
            "dest",
            "redirect",
            "callback",
            "return",
            "goto",
            "link",
            "target",
        ]

        # Test URL parameters - Scale properly by intensity
        if intensity == "passive":
            param_count, payload_count = 2, 2  # Low: minimal testing
        elif intensity == "active":
            param_count, payload_count = 5, 4  # Medium: moderate testing
        else:  # aggressive
            param_count, payload_count = 8, len(ssrf_payloads)  # High: comprehensive

        for param in ssrf_params[:param_count]:
            for payload in ssrf_payloads[:payload_count]:
                try:
                    test_url = f"{target_url}?{param}={payload}"
                    response = session.get(
                        test_url, timeout=5, verify=False, allow_redirects=False
                    )

                    # Check for SSRF indicators
                    # ssrf_detected = False (unused)
                    severity = "HIGH"

                    # AWS metadata indicators (CRITICAL)
                    if "169.254.169.254" in payload:
                        if any(
                            indicator in response.text
                            for indicator in [
                                "ami-id",
                                "instance-id",
                                "iam",
                                "security-credentials",
                                "hostname",
                            ]
                        ):
                            # ssrf_detected = True (unused)
                            severity = "CRITICAL"

                            findings.append(
                                ScanResult(
                                    vuln_type="SSRF",
                                    severity=severity,
                                    title=(
                                        "CRITICAL: AWS Metadata SSRF - "
                                        "Credentials Exposed"
                                    ),
                                    description=(
                                        "The application allows Server-Side "
                                        "Request Forgery to AWS metadata "
                                        "endpoint. This can expose IAM "
                                        "credentials and other sensitive instance "
                                        "data."
                                    ),
                                    affected_url=test_url,
                                    proof_of_concept=(
                                        f"Parameter: {param}\nPayload: {payload}\n"
                                        f"Response contains AWS metadata: "
                                        f"{response.text[:200]}"
                                    ),
                                    remediation="""Immediate Actions:
1. Implement strict URL validation with whitelist approach
2. Block access to 169.254.169.254 at application level
3. Use IMDSv2 (session-oriented) instead of IMDSv1
4. Implement network egress filtering
5. Rotate any exposed IAM credentials immediately""",
                                    cvss_score=9.8,
                                    cwe_id="CWE-918",
                                )
                            )
                            break

                    # Internal IP access detection
                    if (
                        "127.0.0.1" in payload
                        or "localhost" in payload
                        or "192.168" in payload
                        or "10.0" in payload
                    ):
                        if (
                            response.status_code in [200, 302]
                            and len(response.text) > 50
                        ):
                            findings.append(
                                ScanResult(
                                    vuln_type="SSRF",
                                    severity="HIGH",
                                    title="SSRF - Internal Network Access",
                                    description=(
                                        "The application allows Server-Side "
                                        "Request Forgery to internal network "
                                        "addresses. This could expose "
                                        "internal "
                                        "services."
                                    ),
                                    affected_url=test_url,
                                    proof_of_concept=(
                                        f"Parameter: {param}\n"
                                        f"Payload: {payload}\n"
                                        f"Status: {response.status_code}\n"
                                        f"Internal resource potentially "
                                        f"accessible"
                                    ),
                                    remediation="""1. Validate and sanitize all
                                    URL inputs
2. Implement whitelist of allowed domains/IPs
3. Block requests to private IP ranges (RFC1918)
4. Use DNS resolution validation
5. Implement proper network segmentation""",
                                    cvss_score=7.5,
                                    cwe_id="CWE-918",
                                )
                            )
                            break

                except Exception as e:
                    logger.debug(f"SSRF test failed for {param}={payload}: {e}")
                    continue

            if findings:  # Found SSRF, stop testing
                break

        # Test forms for SSRF
        if intensity in ["active", "aggressive"] and forms:
            for form in forms[:2]:  # Test first 2 forms
                for input_field in form.get("inputs", []):
                    field_name = input_field.get("name", "")
                    if any(param in field_name.lower() for param in ssrf_params):
                        try:
                            # Test AWS metadata
                            form_data = {
                                field_name: (
                                    "http://169.254.169.254/latest/" "meta-data/"
                                )
                            }
                            response = session.post(
                                form["url"], data=form_data, timeout=5, verify=False
                            )

                            if (
                                "ami-id" in response.text
                                or "instance-id" in response.text
                            ):
                                findings.append(
                                    ScanResult(
                                        vuln_type="SSRF",
                                        severity="CRITICAL",
                                        title=(
                                            "Form-Based SSRF - " "AWS Metadata Exposure"
                                        ),
                                        description=(
                                            "Form submission allows SSRF to "
                                            "AWS metadata endpoint."
                                        ),
                                        affected_url=form["url"],
                                        proof_of_concept=(
                                            f"Form field: {field_name}\n"
                                            f"AWS metadata accessible"
                                        ),
                                        remediation=(
                                            "Implement input validation on "
                                            "form submissions. Block metadata "
                                            "endpoint access."
                                        ),
                                        cvss_score=9.5,
                                        cwe_id="CWE-918",
                                    )
                                )
                                break
                        except BaseException:
                            continue

    except Exception as e:
        logger.error(f"SSRF testing failed: {e}")

    return findings
