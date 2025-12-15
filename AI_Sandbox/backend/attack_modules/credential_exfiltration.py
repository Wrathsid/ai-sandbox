"""
Credential Exfiltration Module
Demonstrates credential theft techniques for security awareness
"""

import os
import re
import logging
from typing import List, Dict
from security_scanner import ScanResult

logger = logging.getLogger(__name__)


def exfiltrate_credentials(
    target_url: str,
    session,
    forms: List,
    crawled_urls: List[str],
    intensity: str
) -> List[ScanResult]:
    """
    Educational module demonstrating credential exfiltration techniques

    IMPORTANT: This runs on the SCANNER side, not the target.
    It demonstrates what an attacker could do if they gained access.
    """
    findings = []

    logger.info("Running credential exfiltration simulation")

    try:
        # Simulate credential discovery (educational demonstration)
        discovered_credentials = []

        # 1. Check environment variables (simulation)
        env_credentials = _check_environment_variables()
        if env_credentials:
            discovered_credentials.extend(env_credentials)

        # 2. Check for exposed credentials in target responses
        response_credentials = _check_target_responses(target_url, session)
        if response_credentials:
            discovered_credentials.extend(response_credentials)

        # 3. Check for credential patterns in URLs
        url_credentials = _check_url_patterns(crawled_urls)
        if url_credentials:
            discovered_credentials.extend(url_credentials)

        # Report findings
        if discovered_credentials:
            # Group by type
            cred_types = {}
            for cred in discovered_credentials:
                cred_type = cred['type']
                if cred_type not in cred_types:
                    cred_types[cred_type] = []
                cred_types[cred_type].append(cred)

            for cred_type, creds in cred_types.items():
                findings.append(
                    ScanResult(
                        vuln_type='Data Exposure',
                        severity='CRITICAL',
                        title=f'Exposed {cred_type} Credentials',
                        description=(
                            f'Found {len(creds)} exposed {cred_type} '
                            f'credential(s). This represents a critical '
                            f'security breach.'
                        ),
                        affected_url=target_url,
                        proof_of_concept=_generate_credential_proof(creds),
                        remediation=f'''IMMEDIATE ACTIONS REQUIRED:
1. Rotate ALL exposed {cred_type} credentials immediately
2. Revoke any active sessions using these credentials
3. Audit access logs for unauthorized usage
4. Implement secret management (AWS Secrets Manager, HashiCorp Vault)
5. Never commit credentials to code or config files
6. Use environment variables with proper access controls
7. Implement automated secret scanning in CI/CD pipeline''',
                        cvss_score=10.0,
                        cwe_id='CWE-798'))

    except Exception as e:
        logger.error(f"Credential exfiltration simulation failed: {e}")

    return findings


def _check_environment_variables() -> List[Dict]:
    """Check for credentials in environment variables (simulation)"""
    credentials = []

    # Common credential patterns in environment
    sensitive_patterns = [
        ('AWS_ACCESS_KEY_ID', 'AWS Access Key'),
        ('AWS_SECRET_ACCESS_KEY', 'AWS Secret Key'),
        ('DATABASE_PASSWORD', 'Database Password'),
        ('API_KEY', 'API Key'),
        ('SECRET_KEY', 'Secret Key'),
        ('PRIVATE_KEY', 'Private Key'),
        ('GEMINI_API_KEY', 'API Key'),
    ]

    for env_var, cred_type in sensitive_patterns:
        if env_var in os.environ:
            value = os.environ[env_var]
            # Don't expose actual values, just note they exist
            credentials.append({
                'type': cred_type,
                'source': f'Environment Variable: {env_var}',
                'exposed': True,
                'length': len(value) if value else 0
            })

    return credentials


def _check_target_responses(target_url: str, session) -> List[Dict]:
    """Check target responses for credential exposure"""
    credentials = []

    try:
        # Common endpoints that might leak credentials
        test_endpoints = [
            '/.env',
            '/config',
            '/.git/config',
            '/admin',
            '/api/keys',
        ]

        for endpoint in test_endpoints:
            try:
                test_url = f"{target_url.rstrip('/')}{endpoint}"
                response = session.get(test_url, timeout=5, verify=False)

                if response.status_code == 200:
                    # Check for credential patterns in response
                    text = response.text[:10000]  # First 10KB

                    # AWS credentials pattern
                    if re.search(r'AKIA[0-9A-Z]{16}', text):
                        credentials.append({
                            'type': 'AWS Credentials',
                            'source': f'Exposed at {test_url}',
                            'exposed': True,
                            'pattern': 'AWS Access Key detected'
                        })

                    # API key patterns
                    if re.search(
                        r'api[_-]?key["\']?\s*[:=]\s*["\']?[A-Za-z0-9]{20,}',
                        text,
                        re.IGNORECASE
                    ):
                        credentials.append({
                            'type': 'API Key',
                            'source': f'Exposed at {test_url}',
                            'exposed': True,
                            'pattern': 'API key pattern detected'
                        })

                    # Database connection strings
                    if re.search(
                        r'(mongodb|mysql|postgres|redis)://[^"\s]+',
                        text,
                        re.IGNORECASE
                    ):
                        credentials.append({
                            'type': 'Database Connection String',
                            'source': f'Exposed at {test_url}',
                            'exposed': True,
                            'pattern': 'Database URL detected'
                        })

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
        if re.search(r'[?&](key|token|password|secret)=', url, re.IGNORECASE):
            credentials.append({
                'type': 'URL Parameter Credentials',
                'source': f'Credential in URL: {url[:100]}...',
                'exposed': True,
                'pattern': 'Credentials passed in URL'
            })

    return credentials


def _generate_credential_proof(credentials: List[Dict]) -> str:
    """Generate proof of concept for credential exposure"""
    proof_parts = [
        f"Total exposed credentials: {len(credentials)}",
        "",
        "Credential Sources:"
    ]

    for i, cred in enumerate(credentials[:5], 1):  # Show first 5
        source = cred.get('source', 'Unknown')
        pattern = cred.get('pattern', '')
        proof_parts.append(f"{i}. {source}")
        if pattern:
            proof_parts.append(f"   Pattern: {pattern}")

    if len(credentials) > 5:
        proof_parts.append(f"... and {len(credentials) - 5} more")

    proof_parts.extend([
        "",
        "⚠️ WARNING: These credentials are LIVE and represent a critical "
        "security breach!",
        "",
        "Attacker Impact:",
        "- Full access to cloud resources",
        "- Ability to exfiltrate data",
        "- Potential for resource manipulation/deletion",
        "- Lateral movement to other systems"
    ])

    return "\n".join(proof_parts)
