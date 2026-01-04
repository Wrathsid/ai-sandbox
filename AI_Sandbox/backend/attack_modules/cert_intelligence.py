"""
Certificate Intelligence Module
Analyzes SSL/TLS certificates for security insights
"""

import ssl
from typing import List
import socket
from datetime import datetime, timezone
from urllib.parse import urlparse
from security_scanner import ScanResult


def analyze_certificate(target_url: str, session, **kwargs) -> list:
    """
    Deep analysis of SSL/TLS certificate
    """
    findings: List[ScanResult] = []
    parsed = urlparse(target_url)

    if parsed.scheme != "https":
        return findings

    domain = parsed.netloc.split(":")[0]
    port = parsed.port if parsed.port else 443

    try:
        # Create SSL context
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE

        # Connect and get certificate
        with socket.create_connection((domain, port), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()
                cipher = ssock.cipher()
                version = ssock.version()

        # Analyze expiration
        not_after = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %GMT")
        if not_after.tzinfo is None:
            not_after = not_after.replace(tzinfo=timezone.utc)

        days_until_expiry = (not_after - datetime.now(timezone.utc)).days

        if days_until_expiry < 0:
            findings.append(
                ScanResult(
                    vuln_type="Expired Certificate",
                    severity="CRITICAL",
                    title="SSL Certificate Expired",
                    description=(
                        f"SSL certificate expired "
                        f"{abs(days_until_expiry)} days ago."
                    ),
                    affected_url=target_url,
                    proof_of_concept=f"Not After: {cert['notAfter']}",
                    remediation="Renew SSL certificate immediately.",
                    cvss_score=9.0,
                    cwe_id="CWE-298",
                )
            )
        elif days_until_expiry < 30:
            findings.append(
                ScanResult(
                    vuln_type="Expiring Certificate",
                    severity="MEDIUM",
                    title="SSL Certificate Expiring Soon",
                    description=(
                        f"SSL certificate expires in " f"{days_until_expiry} days."
                    ),
                    affected_url=target_url,
                    proof_of_concept=f"Not After: {cert['notAfter']}",
                    remediation="Plan to renew SSL certificate.",
                    cvss_score=5.0,
                )
            )

        # Extract Subject Alternative Names (other domains on same cert)
        san_domains = []
        if "subjectAltName" in cert:
            san_domains = [
                name[1] for name in cert["subjectAltName"] if name[0] == "DNS"
            ]

            if len(san_domains) > 1:
                other_domains = [d for d in san_domains if d != domain]
                if other_domains:
                    findings.append(
                        ScanResult(
                            vuln_type="Certificate Intelligence",
                            severity="INFO",
                            title=f"Certificate Covers {len(san_domains)} Domains",
                            description=(
                                f"SSL certificate includes {len(san_domains)} "
                                f"domains: {', '.join(san_domains[:10])}"
                                f"{'...' if len(san_domains) > 10 else ''}"
                            ),
                            affected_url=target_url,
                            proof_of_concept=(
                                "Other domains on certificate:\n"
                                + "\n".join(other_domains[:20])
                            ),
                            remediation=(
                                "This reveals infrastructure scope. Ensure all "
                                "domains are intentional."
                            ),
                            cvss_score=0.0,
                        )
                    )

        # Check issuer
        issuer = dict(x[0] for x in cert["issuer"])
        issuer_cn = issuer.get("commonName", "Unknown")

        if "self" in issuer_cn.lower() or issuer_cn == domain:
            findings.append(
                ScanResult(
                    vuln_type="Self-Signed Certificate",
                    severity="HIGH",
                    title="Self-Signed SSL Certificate",
                    description=(
                        f"Certificate is self-signed by {issuer_cn}. "
                        f"Browsers will show security warnings."
                    ),
                    affected_url=target_url,
                    proof_of_concept=f"Issuer: {issuer_cn}",
                    remediation=(
                        "Use a certificate from a trusted Certificate "
                        "Authority (Let's Encrypt, DigiCert, etc)."
                    ),
                    cvss_score=7.5,
                    cwe_id="CWE-295",
                )
            )

        # Analyze cipher suite
        if cipher:
            cipher_name, protocol, secret_bits = cipher

            findings.append(
                ScanResult(
                    vuln_type="TLS Configuration",
                    severity="INFO",
                    title=f"TLS Version: {version}",
                    description=(
                        f"Using {version} with cipher "
                        f"{cipher_name} ({secret_bits} bits)."
                    ),
                    affected_url=target_url,
                    proof_of_concept=(
                        f"Protocol: {version}\nCipher: {cipher_name}\n"
                        f"Strength: {secret_bits} bits"
                    ),
                    remediation=("Ensure TLS 1.2+ is used. Disable weak " "ciphers."),
                    cvss_score=0.0,
                )
            )

            # Check for weak ciphers
            weak_ciphers = ["RC4", "DES", "MD5", "NULL", "EXPORT", "anon"]
            if any(weak in cipher_name.upper() for weak in weak_ciphers):
                findings.append(
                    ScanResult(
                        vuln_type="Weak Cipher Suite",
                        severity="HIGH",
                        title="Weak TLS Cipher Detected",
                        description=(f"Server supports weak cipher: " f"{cipher_name}"),
                        affected_url=target_url,
                        proof_of_concept=f"Cipher: {cipher_name}",
                        remediation=(
                            "Disable weak cipher suites. Use only strong, "
                            "modern ciphers like AES-GCM."
                        ),
                        cvss_score=7.5,
                        cwe_id="CWE-326",
                    )
                )

    except ssl.SSLError as e:
        findings.append(
            ScanResult(
                vuln_type="SSL Error",
                severity="HIGH",
                title="SSL/TLS Connection Error",
                description=f"SSL error: {str(e)}",
                affected_url=target_url,
                remediation="Fix SSL/TLS configuration errors.",
                cvss_score=7.0,
            )
        )
    except Exception:
        # Connection failed or other error
        pass

    return findings
