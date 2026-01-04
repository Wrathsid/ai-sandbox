"""
Broken Access Control Testing Module
Tests for OWASP A01:2021 - Broken Access Control vulnerabilities
"""

import logging
from typing import List
from security_scanner import ScanResult

logger = logging.getLogger(__name__)


def test_access_control(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Test for broken access control vulnerabilities

    Tests:
    - IDOR (Insecure Direct Object Reference)
    - Path traversal
    - Missing function-level access control
    """
    findings = []

    logger.info("Testing for broken access control")

    try:
        # Test 1: Path Traversal
        path_traversal_payloads = [
            "../",
            "..\\",
            "../../../etc/passwd",
            "....//....//....//etc/passwd",
            "..%252f..%252f..%252fetc%252fpasswd",
        ]

        limit = 3 if intensity == "passive" else 5
        for payload in path_traversal_payloads[:limit]:
            try:
                test_url = f"{target_url}/{payload}"
                response = session.get(test_url, timeout=10, verify=False)

                # Check for path traversal indicators
                if any(
                    indicator in response.text.lower()
                    for indicator in ["root:", "/bin/bash", "etc/passwd"]
                ):
                    findings.append(
                        ScanResult(
                            vuln_type="Broken Access Control",
                            severity="CRITICAL",
                            title="Path Traversal Vulnerability Detected",
                            description=(
                                "The application allows directory traversal, "
                                "potentially exposing sensitive files."
                            ),
                            affected_url=test_url,
                            proof_of_concept=(
                                f"Payload: {payload}\nResponse contains "
                                f"sensitive file indicators"
                            ),
                            remediation=(
                                "Validate and sanitize all file path inputs. "
                                "Use whitelist approach for allowed files. "
                                "Implement proper access controls."
                            ),
                            cvss_score=8.6,
                            cwe_id="CWE-22",
                        )
                    )
                    break  # Found one, no need to test more
            except Exception as e:
                logger.debug(f"Path traversal test failed: {e}")
                continue

        # Test 2: IDOR - Test common ID patterns
        if intensity in ["active", "aggressive"]:
            idor_test_urls = [
                f"{target_url}/user/1",
                f"{target_url}/api/user/1",
                f"{target_url}/account/1",
                f"{target_url}/profile/1",
            ]

            for test_url in idor_test_urls:
                try:
                    response = session.get(test_url, timeout=10, verify=False)

                    # If we can access sequential IDs without authentication,
                    # it's likely IDOR
                    if response.status_code == 200 and len(response.text) > 100:
                        findings.append(
                            ScanResult(
                                vuln_type="Broken Access Control",
                                severity="INFO",  # ChatGPT: Default INFO until privilege escalation proven
                                title="Potential Insecure Direct Object Reference (IDOR)",
                                description=(
                                    f"Endpoint {test_url} accepts modified ID parameters. "
                                    f"This MAY allow unauthorized access to other users' data. "
                                    f"Requires manual verification of actual privilege escalation."
                                ),
                                affected_url=test_url,  # Changed from 'url' to 'test_url'
                                proof_of_concept=(
                                    f'Original: {test_url.replace("1", "0")}\\n'  # Placeholder for original URL
                                    f"Modified: {test_url}\\n"
                                    f"Status: {response.status_code}\\n\\n"  # Changed from 'modified_status' to 'response.status_code'
                                    f"NOTE: Manual verification required - confirm if sensitive "
                                    f"data or actions of OTHER USERS are actually accessible"
                                ),
                                remediation=(
                                    "1. Implement authorization checks (not just authentication)\\n"
                                    "2. Use indirect references (GUIDs instead of sequential IDs)\\n"
                                    "3. Validate user owns the requested resource\\n"
                                    "4. Test with session replay from different user"
                                ),
                                cvss_score=6.5,
                                cwe_id="CWE-639",
                                confidence="LOW",  # Needs privilege escalation proof
                                requires_manual_review=True,  # ChatGPT: Always for auth/access
                            )
                        )
                        break
                except BaseException:
                    continue

        # Test 3: Missing Function-Level Access Control
        admin_paths = [
            "/admin",
            "/administrator",
            "/admin.php",
            "/wp-admin",
            "/admin/dashboard",
        ]

        for path in admin_paths[: 2 if intensity == "passive" else 5]:
            try:
                test_url = f"{target_url}{path}"
                response = session.get(test_url, timeout=10, verify=False)

                # Check if we can access admin areas without authentication
                if response.status_code == 200 and any(
                    term in response.text.lower()
                    for term in ["admin", "dashboard", "control panel"]
                ):
                    findings.append(
                        ScanResult(
                            vuln_type="Broken Access Control",
                            severity="HIGH",
                            title="Missing Function-Level Access Control",
                            description=(
                                "Administrative or sensitive functions may be "
                                "accessible without proper authentication."
                            ),
                            affected_url=test_url,
                            proof_of_concept=(
                                f"Accessed: {test_url}\nStatus: "
                                f"{response.status_code}\nAdministrative "
                                f"interface potentially exposed"
                            ),
                            remediation=(
                                "Implement role-based access control (RBAC). "
                                "Verify user permissions on every request to "
                                "sensitive functions."
                            ),
                            cvss_score=7.2,
                            cwe_id="CWE-862",
                        )
                    )
                    break
            except BaseException:
                continue

    except Exception as e:
        logger.error(f"Access control testing failed: {e}")

    return findings
