"""
Deep Packet Inspection Module
Analyzes HTTP traffic patterns and headers for security issues
"""

import re
from urllib.parse import urlparse
from security_scanner import ScanResult


def deep_packet_inspection(
    target_url: str, session, intensity="active", **kwargs
) -> list:
    """
    Perform deep packet inspection on HTTP traffic
    """
    findings = []
    parsed = urlparse(target_url)

    try:
        # Make request to analyze headers and response
        response = session.get(
            target_url, timeout=10, allow_redirects=True, verify=False
        )

        # 1. HTTP Version Detection
        if hasattr(response.raw, "version"):
            http_version = response.raw.version
            if http_version == 10:  # HTTP/1.0
                findings.append(
                    ScanResult(
                        vuln_type="Outdated Protocol",
                        severity="MEDIUM",
                        title="HTTP/1.0 Protocol Detected",
                        description=(
                            "Server is using HTTP/1.0, an outdated protocol. "
                            "HTTP/1.1 or HTTP/2 should be used for better "
                            "performance and security features."
                        ),
                        affected_url=target_url,
                        proof_of_concept=f"HTTP Version: {http_version}",
                        remediation=(
                            "Upgrade server to support HTTP/1.1 or HTTP/2. "
                            "Modern protocols provide better security controls."
                        ),
                        cvss_score=5.0,
                    )
                )

        # 2. Server Timing Header Exposure
        if "Server-Timing" in response.headers:
            findings.append(
                ScanResult(
                    vuln_type="Information Disclosure",
                    severity="LOW",
                    title="Server Timing Headers Exposed",
                    description=(
                        "Server-Timing headers are exposed, revealing internal "
                        "performance metrics that could aid timing attacks."
                    ),
                    affected_url=target_url,
                    proof_of_concept=f"Server-Timing: {response.headers['Server-Timing']}",
                    remediation=(
                        "Remove Server-Timing headers in production or restrict "
                        "to authenticated admin users only."
                    ),
                    cvss_score=3.0,
                )
            )

        # 3. Content-Length Analysis
        content_length = response.headers.get("Content-Length")
        if content_length:
            try:
                length = int(content_length)
                actual_length = len(response.content)

                if abs(length - actual_length) > 100:
                    findings.append(
                        ScanResult(
                            vuln_type="Protocol Anomaly",
                            severity="MEDIUM",
                            title="Content-Length Mismatch Detected",
                            description=(
                                f"Content-Length header ({length}) doesn't match "
                                f"actual content size ({actual_length}). This could "
                                "indicate response splitting or buffer issues."
                            ),
                            affected_url=target_url,
                            proof_of_concept=(
                                f"Declared: {length} bytes\n"
                                f"Actual: {actual_length} bytes\n"
                                f"Difference: {abs(length - actual_length)} bytes"
                            ),
                            remediation="Verify server response handling is correct.",
                            cvss_score=5.5,
                        )
                    )
            except ValueError:
                pass

        # 4. Transfer-Encoding Analysis
        transfer_encoding = response.headers.get("Transfer-Encoding", "").lower()
        if "chunked" in transfer_encoding and "Content-Length" in response.headers:
            findings.append(
                ScanResult(
                    vuln_type="HTTP Smuggling Risk",
                    severity="HIGH",
                    title="Conflicting Transfer-Encoding and Content-Length",
                    description=(
                        "Both Transfer-Encoding: chunked and Content-Length "
                        "headers present. This can lead to HTTP request smuggling."
                    ),
                    affected_url=target_url,
                    proof_of_concept=(
                        f"Transfer-Encoding: {transfer_encoding}\n"
                        f"Content-Length: {response.headers['Content-Length']}"
                    ),
                    remediation=(
                        "Ensure server uses only Transfer-Encoding OR "
                        "Content-Length, never both."
                    ),
                    cvss_score=7.5,
                )
            )

        # 5. Response Time Analysis (timing attacks)
        import time

        timings = []
        for _ in range(3):
            start = time.time()
            session.head(target_url, timeout=5, verify=False)
            elapsed = time.time() - start
            timings.append(elapsed)

        avg_time = sum(timings) / len(timings)
        if avg_time > 2.0:
            findings.append(
                ScanResult(
                    vuln_type="Timing Attack Vector",
                    severity="LOW",
                    title="Slow Response Times Detected",
                    description=(
                        f"Average response time is {avg_time:.2f}s. Slow responses "
                        "can enable timing attacks for authentication bypass or "
                        "data extraction."
                    ),
                    affected_url=target_url,
                    proof_of_concept=f"Average: {avg_time:.2f}s\nSamples: {timings}",
                    remediation=(
                        "Implement constant-time operations for security-critical "
                        "functions. Add rate limiting."
                    ),
                    cvss_score=4.0,
                )
            )

        # 6. Via Header Chain Analysis
        via_header = response.headers.get("Via")
        if via_header:
            # Count proxies in chain
            proxy_count = len(re.findall(r"\d+\.\d+", via_header))
            if proxy_count > 2:
                findings.append(
                    ScanResult(
                        vuln_type="Architecture Exposure",
                        severity="INFO",
                        title="Long Proxy Chain Detected",
                        description=(
                            f"Request passed through {proxy_count} proxies. "
                            "This reveals infrastructure and increases attack surface."
                        ),
                        affected_url=target_url,
                        proof_of_concept=f"Via: {via_header}",
                        remediation="Minimize proxy hops and remove Via headers.",
                        cvss_score=2.0,
                    )
                )

        # 7. Connection Header Analysis
        connection = response.headers.get("Connection", "").lower()
        if "keep-alive" not in connection and parsed.scheme == "https":
            findings.append(
                ScanResult(
                    vuln_type="Performance Issue",
                    severity="INFO",
                    title="HTTP Keep-Alive Not Enabled",
                    description=(
                        "Server doesn't support HTTP keep-alive, requiring "
                        "new connections for each request (performance/DoS risk)."
                    ),
                    affected_url=target_url,
                    proof_of_concept=f"Connection: {response.headers.get('Connection', 'close')}",
                    remediation="Enable HTTP keep-alive for better performance.",
                    cvss_score=1.0,
                )
            )

    except Exception as e:
        # Don't fail the entire scan
        pass

    return findings
