"""
SSL/TLS Analysis Module
Analyzes SSL/TLS configuration and certificate security
"""

import logging
import ssl
import socket
from datetime import datetime, timezone
from typing import List
from security_scanner import ScanResult
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def analyze_ssl_tls(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Analyze SSL/TLS configuration
    EXECUTION-BASED INTENSITY: Different depth of analysis per intensity
    """
    findings = []

    parsed = urlparse(target_url)

    # Only check HTTPS sites
    if parsed.scheme != "https":
        findings.append(
            ScanResult(
                vuln_type="Transport Security",
                severity="HIGH",
                title="Website Not Using HTTPS",
                description=(
                    "The website is not using HTTPS, leaving data "
                    "transmission unencrypted."
                ),
                affected_url=target_url,
                proof_of_concept=f"URL scheme: {parsed.scheme}",
                remediation=(
                    "Implement HTTPS with a valid SSL/TLS "
                    "certificate. Redirect all HTTP traffic to "
                    "HTTPS. Set HSTS header."
                ),
                cvss_score=7.5,
                cwe_id="CWE-319",
            )
        )
        return findings

    logger.info(f"Analyzing SSL/TLS configuration (intensity: {intensity})")

    hostname = parsed.netloc.split(":")[0]
    port = parsed.port or 443

    try:
        # Create SSL context
        context = ssl.create_default_context()

        # Connect and get certificate
        with socket.create_connection((hostname, port), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                protocol = ssock.version()
                cipher = ssock.cipher()

                # EXECUTION GATING: Different checks based on intensity

                # PASSIVE: Only basic certificate expiration check
                if intensity == "passive":
                    logger.info("Passive: Checking certificate expiration only")
                    if cert:
                        not_after = cert.get("notAfter")
                        if not_after:
                            expiry_date = datetime.strptime(
                                not_after, "%b %d %H:%M:%S %Y %Z"
                            )
                            if expiry_date.tzinfo is None:
                                expiry_date = expiry_date.replace(tzinfo=timezone.utc)

                            days_until_expiry = (
                                expiry_date - datetime.now(timezone.utc)
                            ).days

                            if days_until_expiry < 0:
                                findings.append(
                                    ScanResult(
                                        vuln_type="SSL/TLS Certificate",
                                        severity="CRITICAL",
                                        title="Expired SSL Certificate",
                                        description=(
                                            "The SSL certificate has " "expired."
                                        ),
                                        affected_url=target_url,
                                        proof_of_concept=(
                                            f"Certificate expired " f"on: {not_after}"
                                        ),
                                        remediation=(
                                            "Renew the SSL certificate " "immediately."
                                        ),
                                        cvss_score=9.1,
                                        cwe_id="CWE-295",
                                    )
                                )

                # ACTIVE: Certificate + TLS version checks
                elif intensity == "active":
                    logger.info("Active: Checking certificate and TLS protocol")

                    # Check TLS version
                    if protocol in ["SSLv2", "SSLv3", "TLSv1", "TLSv1.1"]:
                        findings.append(
                            ScanResult(
                                vuln_type="SSL/TLS Configuration",
                                severity="HIGH",
                                title=f"Outdated TLS Protocol: {protocol}",
                                description=(
                                    f"The server supports the outdated {protocol} "
                                    f"protocol, which has known vulnerabilities."
                                ),
                                affected_url=target_url,
                                proof_of_concept=f"Detected protocol: {protocol}",
                                remediation=(
                                    "Disable SSLv2, SSLv3, TLSv1.0, and TLSv1.1. "
                                    "Use TLSv1.2 or TLSv1.3 only."
                                ),
                                cvss_score=7.5,
                                cwe_id="CWE-327",
                            )
                        )

                    # Check certificate expiration
                    if cert:
                        not_after = cert.get("notAfter")
                        if not_after:
                            expiry_date = datetime.strptime(
                                not_after, "%b %d %H:%M:%S %Y %Z"
                            )
                            if expiry_date.tzinfo is None:
                                expiry_date = expiry_date.replace(tzinfo=timezone.utc)

                            days_until_expiry = (
                                expiry_date - datetime.now(timezone.utc)
                            ).days

                            if days_until_expiry < 0:
                                findings.append(
                                    ScanResult(
                                        vuln_type="SSL/TLS Certificate",
                                        severity="CRITICAL",
                                        title="Expired SSL Certificate",
                                        description=(
                                            "The SSL certificate has " "expired."
                                        ),
                                        affected_url=target_url,
                                        proof_of_concept=(
                                            f"Certificate expired " f"on: {not_after}"
                                        ),
                                        remediation=(
                                            "Renew the SSL certificate " "immediately."
                                        ),
                                        cvss_score=9.1,
                                        cwe_id="CWE-295",
                                    )
                                )

                # AGGRESSIVE: Full analysis (certificate + protocol + ciphers)
                else:  # aggressive
                    logger.info("Aggressive: Full SSL/TLS analysis")

                    # Check TLS version
                    if protocol in ["SSLv2", "SSLv3", "TLSv1", "TLSv1.1"]:
                        findings.append(
                            ScanResult(
                                vuln_type="SSL/TLS Configuration",
                                severity="HIGH",
                                title=f"Outdated TLS Protocol: {protocol}",
                                description=(
                                    f"The server supports the outdated {protocol} "
                                    f"protocol, which has known vulnerabilities."
                                ),
                                affected_url=target_url,
                                proof_of_concept=f"Detected protocol: {protocol}",
                                remediation=(
                                    "Disable SSLv2, SSLv3, TLSv1.0, and TLSv1.1. "
                                    "Use TLSv1.2 or TLSv1.3 only."
                                ),
                                cvss_score=7.5,
                                cwe_id="CWE-327",
                            )
                        )

                    # Check cipher strength
                    if cipher:
                        cipher_name = cipher[0]
                        weak_cipher_indicators = [
                            "DES",
                            "RC4",
                            "MD5",
                            "NULL",
                            "EXPORT",
                            "anon",
                        ]
                        if any(
                            weak in cipher_name.upper()
                            for weak in weak_cipher_indicators
                        ):
                            findings.append(
                                ScanResult(
                                    vuln_type="SSL/TLS Configuration",
                                    severity="MEDIUM",
                                    title="Weak Cipher Suite Detected",
                                    description=(
                                        f"The server is using a weak cipher "
                                        f"suite: {cipher_name}"
                                    ),
                                    affected_url=target_url,
                                    proof_of_concept=f"Cipher: {cipher_name}",
                                    remediation=(
                                        "Configure server to use only strong "
                                        "cipher suites (AES-GCM, ChaCha20)."
                                    ),
                                    cvss_score=5.9,
                                    cwe_id="CWE-327",
                                )
                            )

                    # Check certificate expiration
                    if cert:
                        not_after = cert.get("notAfter")
                        if not_after:
                            expiry_date = datetime.strptime(
                                not_after, "%b %d %H:%M:%S %Y %Z"
                            )
                            if expiry_date.tzinfo is None:
                                expiry_date = expiry_date.replace(tzinfo=timezone.utc)

                            days_until_expiry = (
                                expiry_date - datetime.now(timezone.utc)
                            ).days

                            if days_until_expiry < 0:
                                findings.append(
                                    ScanResult(
                                        vuln_type="SSL/TLS Certificate",
                                        severity="CRITICAL",
                                        title="Expired SSL Certificate",
                                        description=(
                                            "The SSL certificate has " "expired."
                                        ),
                                        affected_url=target_url,
                                        proof_of_concept=(
                                            f"Certificate expired " f"on: {not_after}"
                                        ),
                                        remediation=(
                                            "Renew the SSL certificate " "immediately."
                                        ),
                                        cvss_score=9.1,
                                        cwe_id="CWE-295",
                                    )
                                )
                            elif days_until_expiry < 30:
                                findings.append(
                                    ScanResult(
                                        vuln_type="SSL/TLS Certificate",
                                        severity="MEDIUM",
                                        title="SSL Certificate Expiring Soon",
                                        description=(
                                            f"The SSL certificate will "
                                            f"expire in "
                                            f"{days_until_expiry} "
                                            f"days."
                                        ),
                                        affected_url=target_url,
                                        proof_of_concept=(
                                            f"Certificate expires " f"on: {not_after}"
                                        ),
                                        remediation=(
                                            "Renew the SSL certificate "
                                            "before expiration."
                                        ),
                                        cvss_score=5.3,
                                        cwe_id="CWE-295",
                                    )
                                )

    except ssl.SSLCertVerificationError as e:
        # Certificate verification failed - self-signed, expired, or untrusted
        severity = "HIGH"
        title = "Invalid SSL Certificate"
        description = str(e)

        # Determine specific issue
        if "self signed certificate" in str(e).lower():
            title = "Self-Signed SSL Certificate"
            description = (
                "The server is using a self-signed certificate that is not "
                "trusted by browsers. This makes the site vulnerable to "
                "man-in-the-middle attacks."
            )
        elif "certificate has expired" in str(e).lower():
            title = "Expired SSL Certificate"
            severity = "CRITICAL"
            description = "The SSL certificate has expired and is no longer valid."
        elif "hostname" in str(e).lower() or "name mismatch" in str(e).lower():
            title = "SSL Certificate Hostname Mismatch"
            description = (
                "The SSL certificate was issued for a different hostname. "
                "This could indicate a misconfiguration or attack."
            )

        findings.append(
            ScanResult(
                vuln_type="SSL/TLS Certificate",
                severity=severity,
                title=title,
                description=description,
                affected_url=target_url,
                proof_of_concept=f"SSL verification error: {str(e)}",
                remediation=(
                    "Use a valid SSL certificate from a trusted Certificate "
                    "Authority (CA). For production: use Let's Encrypt or a "
                    "commercial CA. Ensure certificate matches the hostname."
                ),
                cvss_score=7.5,
                cwe_id="CWE-295",
            )
        )
    except ssl.SSLError as e:
        # Other SSL errors - only report in active/aggressive
        if intensity in ["active", "aggressive"]:
            error_msg = str(e).lower()
            severity = "MEDIUM"

            if "certificate verify failed" in error_msg:
                severity = "LOW"
                title = "Certificate Verification Failed"
                description = (
                    "The scanner was unable to verify the SSL certificate chain. "
                    "This may indicate: (1) self-signed certificate, (2) incomplete certificate chain from server, "
                    "(3) scanner trust store limitations, or (4) intermediate CA issues. "
                    "**Manual verification required.** For AWS ALB with ACM certificates, this is likely "
                    "a scanner issue, not a real problem."
                )
                remediation = (
                    "Verify certificate manually:\n"
                    "1.Check in web browser (shows green lock if valid)\n"
                    "2. Use: openssl s_client -connect {hostname}:443 -showcerts\n"
                    "3. Check AWS Certificate Manager console if using AWS\n"
                    "4. If certificate is genuinely invalid, replace with trusted CA certificate"
                )
            else:
                title = "SSL/TLS Configuration Error"
                description = f"SSL/TLS connection error: {str(e)}"

            findings.append(
                ScanResult(
                    vuln_type="SSL/TLS Configuration",
                    severity=severity,
                    title=title,
                    description=description,
                    affected_url=target_url,
                    proof_of_concept=str(e),
                    remediation=(
                        "Review and fix SSL/TLS configuration. Ensure valid "
                        "certificate and proper TLS settings."
                    ),
                    cvss_score=5.3 if severity == "MEDIUM" else 7.5,
                    cwe_id="CWE-295",
                )
            )
    except Exception as e:
        logger.debug(f"Error analyzing SSL/TLS: {e}")

    logger.info(f"SSL/TLS analysis complete: {len(findings)} findings")
    return findings
