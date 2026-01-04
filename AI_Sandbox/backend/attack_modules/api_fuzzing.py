"""
API Fuzzing Module
Tests API endpoints with malformed and boundary data
"""

import json
import random
import string
from urllib.parse import urlparse, urljoin
from security_scanner import ScanResult


def api_fuzzing(target_url: str, session, intensity="active", **kwargs) -> list:
    """
    Perform API fuzzing to find input validation issues
    """
    findings = []
    parsed = urlparse(target_url)

    # Common API paths to test
    api_paths = [
        "/api",
        "/api/v1",
        "/api/v2",
        "/rest",
        "/graphql",
        "/swagger",
        "/openapi.json",
        "/api-docs",
    ]

    # Fuzzing payloads
    fuzz_payloads = {
        "sql_injection": [
            "' OR '1'='1",
            "'; DROP TABLE users--",
            "1' UNION SELECT NULL--",
        ],
        "xss": [
            "<script>alert(1)</script>",
            "javascript:alert(1)",
            "<img src=x onerror=alert(1)>",
        ],
        "command_injection": ["; ls -la", "| whoami", "&& cat /etc/passwd"],
        "overflow": ["A" * 10000, "9" * 1000, "-" * 5000],
        "type_confusion": [True, False, None, [], {}, -1, 99999999, 0.0, ""],
        "special_chars": ["../../../etc/passwd", "%00", "\x00", "\n\r\n", "{{7*7}}"],
    }

    # 1. API Endpoint Discovery
    discovered_apis = []
    for path in api_paths:
        try:
            test_url = urljoin(target_url, path)
            response = session.get(test_url, timeout=5, verify=False)

            if response.status_code < 500:
                discovered_apis.append((test_url, response.status_code))

                # Check if it might be an API
                content_type = response.headers.get("Content-Type", "")
                if "json" in content_type or "xml" in content_type:
                    findings.append(
                        ScanResult(
                            vuln_type="Information Disclosure",
                            severity="INFO",
                            title=f"API Endpoint Discovered: {path}",
                            description=(
                                f"API endpoint found at {path} returning "
                                f"{content_type}. This exposes API structure."
                            ),
                            affected_url=test_url,
                            proof_of_concept=f"HTTP {response.status_code}\nContent-Type: {content_type}",
                            remediation="Ensure API endpoints require authentication.",
                            cvss_score=2.0,
                        )
                    )
        except:
            pass

    # 2. HTTP Method Fuzzing (if APIs found)
    if discovered_apis:
        test_api = discovered_apis[0][0]
        methods = ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD", "TRACE"]
        allowed_methods = []

        for method in methods:
            try:
                response = session.request(method, test_api, timeout=3, verify=False)
                if response.status_code not in [404, 405, 501]:
                    allowed_methods.append(method)
            except:
                pass

        if "TRACE" in allowed_methods:
            findings.append(
                ScanResult(
                    vuln_type="HTTP Verb Tampering",
                    severity="MEDIUM",
                    title="HTTP TRACE Method Enabled",
                    description=(
                        "HTTP TRACE method is enabled, which can lead to "
                        "cross-site tracing (XST) attacks."
                    ),
                    affected_url=test_api,
                    proof_of_concept=f"Allowed methods: {', '.join(allowed_methods)}",
                    remediation="Disable HTTP TRACE and OPTIONS methods.",
                    cvss_score=5.5,
                )
            )

        if len(allowed_methods) > 5:
            findings.append(
                ScanResult(
                    vuln_type="Excessive HTTP Methods",
                    severity="LOW",
                    title="Many HTTP Methods Allowed",
                    description=(
                        f"API accepts {len(allowed_methods)} HTTP methods. "
                        "This increases attack surface."
                    ),
                    affected_url=test_api,
                    proof_of_concept=f"Allowed: {', '.join(allowed_methods)}",
                    remediation="Restrict to only necessary HTTP methods (GET, POST).",
                    cvss_score=3.0,
                )
            )

    # 3. Content-Type Fuzzing
    if discovered_apis:
        test_api = discovered_apis[0][0]
        content_types = [
            "application/json",
            "application/xml",
            "text/plain",
            "multipart/form-data",
            "application/x-www-form-urlencoded",
            "text/html",
        ]

        for ct in content_types:
            try:
                response = session.post(
                    test_api,
                    data='{"test":"data"}',
                    headers={"Content-Type": ct},
                    timeout=3,
                    verify=False,
                )

                # Check for errors revealing internal info
                if response.status_code == 500:
                    if (
                        "error" in response.text.lower()
                        or "exception" in response.text.lower()
                    ):
                        findings.append(
                            ScanResult(
                                vuln_type="Error Handling",
                                severity="MEDIUM",
                                title="API Crashes with Invalid Content-Type",
                                description=(
                                    f"API returns 500 error with Content-Type: {ct}. "
                                    "Poor error handling may reveal sensitive information."
                                ),
                                affected_url=test_api,
                                proof_of_concept=f"Content-Type: {ct}\nStatus: {response.status_code}",
                                remediation="Implement proper input validation and error handling.",
                                cvss_score=5.0,
                            )
                        )
            except:
                pass

    # 4. Payload Fuzzing
    if discovered_apis and intensity in ["active", "aggressive"]:
        test_api = discovered_apis[0][0]

        # Test SQL injection patterns
        for payload in fuzz_payloads["sql_injection"][:2]:
            try:
                response = session.get(
                    f"{test_api}?id={payload}", timeout=3, verify=False
                )

                error_keywords = [
                    "sql",
                    "mysql",
                    "postgres",
                    "sqlite",
                    "syntax error",
                    "database",
                ]
                response_lower = response.text.lower()

                if any(keyword in response_lower for keyword in error_keywords):
                    findings.append(
                        ScanResult(
                            vuln_type="SQL Injection",
                            severity="CRITICAL",
                            title="Potential SQL Injection in API Parameter",
                            description=(
                                f"API parameter may be vulnerable to SQL injection. "
                                f"Database error message detected in response."
                            ),
                            affected_url=f"{test_api}?id={payload}",
                            proof_of_concept=f"Payload: {payload}\nError indicators found in response",
                            remediation=(
                                "Use parameterized queries. Validate and sanitize "
                                "all input. Never include raw SQL errors in responses."
                            ),
                            cvss_score=9.1,
                        )
                    )
            except:
                pass

        # Test overflow
        overflow_payload = fuzz_payloads["overflow"][0]
        try:
            response = session.post(
                test_api, json={"data": overflow_payload}, timeout=5, verify=False
            )

            if response.status_code == 500:
                findings.append(
                    ScanResult(
                        vuln_type="Buffer/Input Overflow",
                        severity="HIGH",
                        title="API Crashes with Large Input",
                        description=(
                            "API returns 500 error when sent very large input "
                            "(10,000 characters). May indicate buffer overflow or DoS."
                        ),
                        affected_url=test_api,
                        proof_of_concept=f"Sent {len(overflow_payload)} character string\nStatus: 500",
                        remediation="Implement input length limits and proper validation.",
                        cvss_score=7.0,
                    )
                )
        except:
            pass

        # Test type confusion
        for payload in [True, None, [], {}]:
            try:
                response = session.post(
                    test_api, json={"value": payload}, timeout=3, verify=False
                )

                if response.status_code == 500:
                    findings.append(
                        ScanResult(
                            vuln_type="Type Confusion",
                            severity="MEDIUM",
                            title=f"API Doesn't Handle {type(payload).__name__} Type",
                            description=(
                                f"API crashes when receiving {type(payload).__name__} "
                                "instead of expected type. Poor type validation."
                            ),
                            affected_url=test_api,
                            proof_of_concept=f"Payload: {json.dumps({'value': payload})}\nStatus: 500",
                            remediation="Implement strict type validation on API inputs.",
                            cvss_score=5.0,
                        )
                    )
                    break  # Only report once
            except:
                pass

    # 5. Excessive Data Testing (JSON/XML bombs)
    if discovered_apis and intensity == "aggressive":
        test_api = discovered_apis[0][0]

        # Create nested JSON bomb
        json_bomb = {"a": {}}
        current = json_bomb["a"]
        for i in range(50):
            current["b"] = {}
            current = current["b"]

        try:
            response = session.post(test_api, json=json_bomb, timeout=10, verify=False)

            if response.status_code == 500 or response.elapsed.total_seconds() > 5:
                findings.append(
                    ScanResult(
                        vuln_type="Denial of Service",
                        severity="HIGH",
                        title="API Vulnerable to Deeply Nested JSON",
                        description=(
                            "API struggles with deeply nested JSON (50 levels). "
                            "This can be exploited for DoS attacks."
                        ),
                        affected_url=test_api,
                        proof_of_concept=f"Nested JSON depth: 50\nResponse time: {response.elapsed.total_seconds():.2f}s",
                        remediation="Limit JSON nesting depth and parsing time.",
                        cvss_score=6.5,
                    )
                )
        except:
            pass

    return findings
