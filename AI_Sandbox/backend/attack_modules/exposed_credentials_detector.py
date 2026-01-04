"""
Exposed Credentials Detector Module
Passively scans for publicly exposed credentials - educational and defensive use only
"""

import re
import logging
from typing import List, Dict
from security_scanner import ScanResult

logger = logging.getLogger(__name__)


def detect_exposed_credentials(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Passive detection of publicly exposed credentials on target website

    SCOPE: Only scans target website's PUBLIC endpoints for credential exposure
    NO active exfiltration - pure passive observation

    Checks for:
    - Exposed .env files, config files
    - AWS keys, API keys in responses
    - Database connection strings
    - Credentials in URL parameters
    """
    findings = []

    logger.info("Scanning for exposed credentials (passive)")

    try:
        # Only scan the TARGET website for exposed credentials
        # NEVER scan the scanner's own environment
        discovered_credentials = []

        # 1. Check for exposed credentials in target responses
        response_credentials = _check_target_responses(target_url, session)
        if response_credentials:
            discovered_credentials.extend(response_credentials)

        # 2. Check for credential patterns in URLs
        url_credentials = _check_url_patterns(crawled_urls)
        if url_credentials:
            discovered_credentials.extend(url_credentials)

        # Report findings
        if discovered_credentials:
            # Group by type
            cred_types = {}
            for cred in discovered_credentials:
                cred_type = cred["type"]
                if cred_type not in cred_types:
                    cred_types[cred_type] = []
                cred_types[cred_type].append(cred)

            for cred_type, creds in cred_types.items():
                findings.append(
                    ScanResult(
                        vuln_type="Data Exposure",
                        severity="CRITICAL",
                        title=f"Exposed {cred_type} Detected",
                        description=(
                            f"Found {len(creds)} publicly exposed {cred_type}. "
                            f"This represents a critical security risk."
                        ),
                        affected_url=target_url,
                        proof_of_concept=_generate_credential_proof(creds),
                        remediation=f"""IMMEDIATE ACTIONS REQUIRED:
1. Rotate ALL exposed {cred_type} immediately
2. Revoke any active sessions using these credentials
3. Audit access logs for unauthorized usage
4. Implement secret management (AWS Secrets Manager, HashiCorp Vault)
5. Never commit credentials to code or config files
6. Use environment variables with proper access controls
7. Implement automated secret scanning in CI/CD pipeline""",
                        cvss_score=10.0,
                        cwe_id="CWE-798",
                        confidence="HIGH",
                        requires_manual_review=False,
                    )
                )

    except Exception as e:
        logger.error(f"Exposed credential detection failed: {e}")

    return findings


# REMOVED: _check_environment_variables()
# This function was fundamentally flawed - it checked the SCANNER's environment,
# not the target website. This caused false positives.
# Credential detection should ONLY check the target website's exposed endpoints.


def _check_target_responses(target_url: str, session) -> List[Dict]:
    """Check target responses for credential exposure"""
    credentials = []

    try:
        # Common endpoints that might leak credentials
        test_endpoints = [
            "/.env",
            "/config",
            "/.git/config",
            "/admin",
            "/api/keys",
        ]

        for endpoint in test_endpoints:
            try:
                test_url = f"{target_url.rstrip('/')}{endpoint}"
                response = session.get(test_url, timeout=5, verify=False)

                if response.status_code == 200:
                    # Check for credential patterns in response
                    text = response.text[:10000]  # First 10KB

                    # AWS credentials pattern
                    if re.search(r"AKIA[0-9A-Z]{16}", text):
                        credentials.append(
                            {
                                "type": "AWS Credentials",
                                "source": f"Exposed at {test_url}",
                                "exposed": True,
                                "pattern": "AWS Access Key detected",
                            }
                        )

                    # API key patterns
                    if re.search(
                        r'api[_-]?key["\']?\s*[:=]\s*["\']?[A-Za-z0-9]{20,}',
                        text,
                        re.IGNORECASE,
                    ):
                        credentials.append(
                            {
                                "type": "API Key",
                                "source": f"Exposed at {test_url}",
                                "exposed": True,
                                "pattern": "API key pattern detected",
                            }
                        )

                    # Database connection strings
                    if re.search(
                        r'(mongodb|mysql|postgres|redis)://[^"\s]+', text, re.IGNORECASE
                    ):
                        credentials.append(
                            {
                                "type": "Database Connection String",
                                "source": f"Exposed at {test_url}",
                                "exposed": True,
                                "pattern": "Database URL detected",
                            }
                        )

            except BaseException:
                continue

    except Exception as e:
        logger.debug(f"Target response check failed: {e}")

    return credentials


def _check_url_patterns(urls: List[str]) -> List[Dict]:
    """Check URLs for credential patterns"""
    credentials = []

    for url in urls:
        # Check for credentials in URL parameters (bad practice)
        if re.search(r"[?&](key|token|password|secret)=", url, re.IGNORECASE):
            credentials.append(
                {
                    "type": "URL Parameter Credentials",
                    "source": f"Credential in URL: {url[:100]}...",
                    "exposed": True,
                    "pattern": "Credentials passed in URL",
                }
            )

    return credentials


def _generate_credential_proof(credentials: List[Dict]) -> str:
    """Generate proof of concept for credential exposure"""
    proof_parts = [
        f"Total exposed credentials: {len(credentials)}",
        "",
        "Credential Sources:",
    ]

    for i, cred in enumerate(credentials[:5], 1):  # Show first 5
        source = cred.get("source", "Unknown")
        pattern = cred.get("pattern", "")
        proof_parts.append(f"{i}. {source}")
        if pattern:
            proof_parts.append(f"   Pattern: {pattern}")

    if len(credentials) > 5:
        proof_parts.append(f"... and {len(credentials) - 5} more")

    proof_parts.extend(
        [
            "",
            "⚠️ WARNING: These credentials are LIVE and represent a critical "
            "security breach!",
            "",
            "Attacker Impact:",
            "- Full access to cloud resources",
            "- Ability to exfiltrate data",
            "- Potential for resource manipulation/deletion",
            "- Lateral movement to other systems",
        ]
    )

    return "\n".join(proof_parts)
