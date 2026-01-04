"""
API Security Testing Module
Advanced API vulnerability detection
"""

import logging
from typing import List
from security_scanner import ScanResult

logger = logging.getLogger(__name__)


def test_api_security(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Test for API security vulnerabilities

    Tests:
    - Broken Object Level Authorization (BOLA)
    - Mass assignment vulnerabilities
    - API rate limiting bypass
    - Excessive data exposure
    """
    findings = []

    logger.info("Testing API security")

    try:
        # Test 1: Detect API endpoints
        api_endpoints = []
        for url in crawled_urls:
            if any(
                api_indicator in url.lower()
                for api_indicator in ["/api/", "/v1/", "/v2/", "/rest/", "/graphql"]
            ):
                api_endpoints.append(url)

        # Also check main target
        if any(
            api_indicator in target_url.lower()
            for api_indicator in ["/api/", "/v1/", "/v2/", "/rest/"]
        ):
            api_endpoints.append(target_url)

        if not api_endpoints and not any(
            api_indicator in target_url.lower() for api_indicator in ["/api", "api."]
        ):
            # No API endpoints detected, try common patterns
            api_patterns = ["/api", "/api/v1", "/rest", "/graphql"]
            for pattern in api_patterns:
                try:
                    test_url = f"{target_url.rstrip('/')}{pattern}"
                    response = session.get(test_url, timeout=5, verify=False)
                    if response.status_code in [200, 401, 403]:  # API exists
                        api_endpoints.append(test_url)
                except BaseException:
                    continue

        # Test 2: Broken Object Level Authorization (BOLA)
        if intensity in ["active", "aggressive"] and api_endpoints:
            for api_url in api_endpoints[:2]:  # Test first 2 API endpoints
                # Test with different IDs
                test_ids = [1, 2, 999, "admin", "../"]

                for test_id in test_ids:
                    try:
                        # Try common resource patterns
                        test_patterns = [
                            f"{api_url}/user/{test_id}",
                            f"{api_url}/users/{test_id}",
                            f"{api_url}/{test_id}",
                            f"{api_url}?id={test_id}",
                        ]

                        for test_url in test_patterns:
                            try:
                                response = session.get(
                                    test_url, timeout=5, verify=False
                                )

                                # If we get 200 with data, it might be BOLA
                                if (
                                    response.status_code == 200
                                    and len(response.text) > 50
                                ):
                                    try:
                                        data = response.json()
                                        if isinstance(data, dict) and any(
                                            key in data
                                            for key in ["id", "user", "name", "email"]
                                        ):
                                            findings.append(
                                                ScanResult(
                                                    vuln_type="API Security",
                                                    severity="HIGH",
                                                    title=(
                                                        "Broken Object Level "
                                                        "Authorization (BOLA)"
                                                    ),
                                                    description=(
                                                        "API endpoints may "
                                                        "allow accessing "
                                                        "other users' "
                                                        "objects without "
                                                        "proper authorization."
                                                    ),
                                                    affected_url=test_url,
                                                    proof_of_concept=(
                                                        f"Accessed object "
                                                        f"with ID: {test_id}\n"
                                                        f"Status: 200\nData "
                                                        f"exposed without "
                                                        f"authorization check"
                                                    ),
                                                    remediation=(
                                                        "1. Implement proper "
                                                        "authorization for "
                                                        "every object access\n"
                                                        "2. Verify user "
                                                        "ownership before "
                                                        "returning data\n"
                                                        "3. Use random, "
                                                        "non-sequential "
                                                        "object identifiers\n"
                                                        "4. Implement "
                                                        "deny-by-default "
                                                        "access control\n"
                                                        "5. Log all object "
                                                        "access attempts"
                                                    ),
                                                    cvss_score=8.2,
                                                    cwe_id="CWE-639",
                                                )
                                            )
                                            break
                                    except BaseException:
                                        pass
                            except BaseException:
                                continue

                        if findings:  # Found BOLA, stop testing
                            break
                    except BaseException:
                        continue

        # Test 3: Mass Assignment
        if intensity in ["active", "aggressive"] and api_endpoints:
            for api_url in api_endpoints[:1]:
                try:
                    # Try to inject admin/elevated permission fields
                    malicious_payload = {
                        "email": "test@test.com",
                        "isAdmin": True,
                        "role": "admin",
                        "permissions": ["admin"],
                        "is_superuser": True,
                    }

                    response = session.post(
                        api_url,
                        json=malicious_payload,
                        headers={"Content-Type": "application/json"},
                        timeout=5,
                        verify=False,
                    )

                    # Check if malicious fields were accepted
                    if response.status_code in [200, 201]:
                        try:
                            response_data = response.json()
                            if any(
                                key in response_data
                                for key in [
                                    "isAdmin",
                                    "role",
                                    "permissions",
                                    "is_superuser",
                                ]
                            ):
                                findings.append(
                                    ScanResult(
                                        vuln_type="API Security",
                                        severity="HIGH",
                                        title=("Mass Assignment Vulnerability"),
                                        description=(
                                            "API accepts arbitrary fields in "
                                            "requests, potentially allowing "
                                            "privilege escalation."
                                        ),
                                        affected_url=api_url,
                                        proof_of_concept=(
                                            "Payload included: isAdmin, role, "
                                            "permissions\nServer accepted and "
                                            "reflected these fields"
                                        ),
                                        remediation=(
                                            "1. Use strict DTOs (Data "
                                            "Transfer Objects) with defined "
                                            "fields\n"
                                            "2. Implement field "
                                            "whitelisting in "
                                            "controllers\n"
                                            "3. Never bind request data "
                                            "directly to models\n"
                                            "4. Separate internal and "
                                            "external data models\n"
                                            "5. Validate all input against "
                                            "expected schema"
                                        ),
                                        cvss_score=7.8,
                                        cwe_id="CWE-915",
                                    )
                                )
                        except BaseException:
                            pass
                except BaseException:
                    continue

        # Test 4: Rate Limiting
        if intensity == "aggressive" and api_endpoints:
            for api_url in api_endpoints[:1]:
                try:
                    # Send multiple rapid requests
                    responses = []
                    for _ in range(50):  # Much less aggressive than real attack
                        try:
                            r = session.get(api_url, timeout=2, verify=False)
                            responses.append(r.status_code)
                        except BaseException:
                            break

                    # If no rate limiting, all requests succeed
                    if len(responses) > 30 and responses.count(200) > 30:
                        findings.append(
                            ScanResult(
                                vuln_type="API Security",
                                severity="MEDIUM",
                                title="Missing API Rate Limiting",
                                description=(
                                    "API endpoints do not implement rate "
                                    "limiting, allowing potential DoS attacks "
                                    "and brute force attempts."
                                ),
                                affected_url=api_url,
                                proof_of_concept=(
                                    "Sent 50 requests rapidly\nAll requests "
                                    "processed without rate limiting"
                                ),
                                remediation="""1. Implement rate limiting per
                                IP/user
2. Use sliding window or token bucket algorithms
3. Return 429 Too Many Requests status
4. Include Retry-After header
5. Implement progressive delays for repeat offenders""",
                                cvss_score=5.3,
                                cwe_id="CWE-770",
                            )
                        )
                except BaseException:
                    continue

        # Test 5: Excessive Data Exposure
        if api_endpoints:
            for api_url in api_endpoints[:2]:
                try:
                    response = session.get(api_url, timeout=10, verify=False)

                    if response.status_code == 200:
                        try:
                            data = response.json()

                            # Check for sensitive fields in response
                            sensitive_fields = [
                                "password",
                                "secret",
                                "token",
                                "api_key",
                                "private_key",
                                "ssn",
                                "credit_card",
                            ]
                            found_sensitive = []

                            def check_sensitive(obj, path=""):
                                if isinstance(obj, dict):
                                    for key, value in obj.items():
                                        if any(
                                            sf in key.lower() for sf in sensitive_fields
                                        ):
                                            found_sensitive.append(
                                                f"{path}.{key}" if path else key
                                            )
                                        check_sensitive(
                                            value, f"{path}.{key}" if path else key
                                        )
                                elif isinstance(obj, list):
                                    for i, item in enumerate(
                                        obj[:5]
                                    ):  # Check first 5 items
                                        check_sensitive(item, f"{path}[{i}]")

                            check_sensitive(data)

                            if found_sensitive:
                                findings.append(
                                    ScanResult(
                                        vuln_type="API Security",
                                        severity="HIGH",
                                        title=(
                                            "Excessive Data Exposure in API " "Response"
                                        ),
                                        description=(
                                            f"API exposes sensitive fields: "
                                            f'{", ".join(found_sensitive[:5])}'
                                        ),
                                        affected_url=api_url,
                                        proof_of_concept=(
                                            f"Sensitive fields in response: "
                                            f'{", ".join(found_sensitive)}'
                                        ),
                                        remediation="""1. Implement response
                                    filtering/DTOs
2. Never include passwords or secrets in responses
3. Use field-level permissions
4. Minimize data returned to only what's needed
5. Implement proper data masking for sensitive fields""",
                                        cvss_score=7.5,
                                        cwe_id="CWE-200",
                                    )
                                )
                        except BaseException:
                            pass
                except BaseException:
                    continue

    except Exception as e:
        logger.error(f"API security testing failed: {e}")

    return findings
