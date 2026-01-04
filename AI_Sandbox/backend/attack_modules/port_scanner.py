"""
Port Scanner Module
Scans common ports to identify exposed services
"""

import socket
from urllib.parse import urlparse
from security_scanner import ScanResult


def scan_ports(target_url: str, session, intensity="active", **kwargs) -> list:
    """
    Scan common ports on target host
    """
    findings = []
    parsed = urlparse(target_url)
    domain = parsed.netloc.split(":")[0]  # Remove port if present

    # Resolve domain to IP
    try:
        ip_address = socket.gethostbyname(domain)
    except socket.gaierror:
        return [
            ScanResult(
                vuln_type="Port Scan",
                severity="INFO",
                title="Unable to Resolve Domain",
                description=f"Could not resolve {domain} to an IP address.",
                affected_url=target_url,
                remediation="Verify the domain is correct and accessible.",
                cvss_score=0.0,
            )
        ]

    # Common ports with their services
    common_ports = {
        21: "FTP",
        22: "SSH",
        23: "Telnet",
        25: "SMTP",
        53: "DNS",
        80: "HTTP",
        110: "POP3",
        143: "IMAP",
        443: "HTTPS",
        445: "SMB",
        3306: "MySQL",
        3389: "RDP",
        5432: "PostgreSQL",
        5900: "VNC",
        6379: "Redis",
        8080: "HTTP-Proxy",
        8443: "HTTPS-Alt",
        9200: "Elasticsearch",
        27017: "MongoDB",
    }

    # Adjust scan scope based on intensity
    if intensity == "passive":
        ports_to_scan = {80: "HTTP", 443: "HTTPS"}
    elif intensity == "active":
        ports_to_scan = {
            k: v
            for k, v in common_ports.items()
            if k in [21, 22, 80, 443, 3306, 5432, 8080, 8443]
        }
    else:  # aggressive
        ports_to_scan = common_ports

    open_ports = []

    for port, service in ports_to_scan.items():
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)

        result = sock.connect_ex((ip_address, port))

        if result == 0:
            open_ports.append((port, service))

            # Determine severity with context awareness
            if port in [80, 443]:  # Standard web service ports
                # Skip individual finding for standard web ports - they're in the summary
                # This prevents duplicate findings
                continue
            elif port in [21, 23, 3306, 5432, 6379, 27017]:  # High-risk services
                severity = "HIGH"
                cvss_score = 7.5
                context_note = " This port should typically not be exposed publicly."
            elif port in [22, 445, 3389, 5900]:  # Medium-risk
                severity = "MEDIUM"
                cvss_score = 5.0
                context_note = " Review if public access is necessary."
            else:
                severity = "LOW"
                cvss_score = 3.0
                context_note = ""

            findings.append(
                ScanResult(
                    vuln_type="Open Port",
                    severity=severity,
                    title=f"Port {port} Open ({service})",
                    description=(
                        f"Port {port} ({service}) is open on the target IP "
                        f"({ip_address}). This service is accessible from the "
                        f"internet.{context_note}"
                    ),
                    affected_url=f"{domain}:{port}",
                    proof_of_concept=f"telnet {ip_address} {port}",
                    remediation=(
                        f"If {service} service is not needed publicly, "
                        f"restrict access using firewall rules or security "
                        f"groups."
                    ),
                    cvss_score=cvss_score,
                )
            )

        sock.close()

    # Summary
    if open_ports:
        findings.append(
            ScanResult(
                vuln_type="Port Scan Summary",
                severity="INFO",
                title=f"{len(open_ports)} Open Ports Discovered",
                description=(
                    f"Found {len(open_ports)} open ports on {domain} "
                    f"({ip_address}): "
                    + ", ".join([f"{p}({s})" for p, s in open_ports])
                ),
                affected_url=target_url,
                proof_of_concept=(
                    f"Target IP: {ip_address}\nOpen Ports: "
                    + ", ".join([str(p) for p, _ in open_ports])
                ),
                remediation=(
                    "Review each open port and ensure only necessary services "
                    "are exposed. Use principle of least privilege."
                ),
                cvss_score=0.0,
            )
        )

    return findings
