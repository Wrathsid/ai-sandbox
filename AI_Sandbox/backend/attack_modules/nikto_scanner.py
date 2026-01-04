"""
Nikto-style Scanner Module
Simulates Nikto checks for server misconfigurations, default files, and
outdated software.
"""


import logging
from urllib.parse import urljoin

from security_scanner import ScanResult

logger = logging.getLogger(__name__)


def run_nikto_scan(target_url, session, **kwargs):
    """
    Run Nikto-style checks against the target.

    Checks for:
    1. Interesting/Vulnerable files (admin, backup, etc.)
    2. Server headers & version information
    3. Common misconfigurations
    """
    findings = []

    # 1. Server Header Analysis (Banner Grabbing)
    try:
        response = session.get(target_url, verify=False, timeout=5)
        server_header = response.headers.get("Server", "Unknown")
        x_powered_by = response.headers.get("X-Powered-By", None)

        if server_header != "Unknown":
            findings.append(
                ScanResult(
                    vuln_type="Server Information Leak",
                    severity="LOW",
                    title=f"Server Header Revealed: {server_header}",
                    description=(
                        f"The remote server identifies itself as: "
                        f"{server_header}. This information can help "
                        f"attackers select specific exploits."
                    ),
                    affected_url=target_url,
                    remediation=(
                        "Configure the web server to suppress the 'Server' " "header."
                    ),
                    metasploit_modules=[
                        "auxiliary/scanner/http/http_version",
                        "auxiliary/scanner/http/options",
                    ],
                )
            )

        if x_powered_by:
            findings.append(
                ScanResult(
                    vuln_type="Technology Disclosure",
                    severity="LOW",
                    title=f"X-Powered-By Header Revealed: {x_powered_by}",
                    description=(
                        f"The server leaks technology information via the "
                        f"X-Powered-By header: {x_powered_by}."
                    ),
                    affected_url=target_url,
                    remediation=(
                        "Disable the X-Powered-By header in your application "
                        "server configuration."
                    ),
                    metasploit_modules=[],
                )
            )

    except Exception as e:
        logger.debug(f"Nikto banner grab failed: {e}")

    # 2. Interesting File Enumeration (Nikto-style)
    # A small subset of common Nikto checks
    interesting_files = [
        ("/robots.txt", "Robots.txt found. Check for sensitive disallowed " "paths."),
        ("/sitemap.xml", "Sitemap found. Enumerates site structure."),
        ("/.env", "CRITICAL: Environment file exposed! May contain secrets."),
        (
            "/.git/HEAD",
            "CRITICAL: Git repository exposed! Source code " "leakage possible.",
        ),
        ("/admin/", "Admin panel login page found."),
        ("/backup/", "Backup directory found."),
        ("/config.php", "Configuration file found."),
        ("/wp-login.php", "WordPress login found."),
        ("/phpinfo.php", "PHP Info page found. Leaks configuration details."),
        ("/test.php", "Test script found."),
    ]

    for path, desc in interesting_files:
        try:
            full_url = urljoin(target_url, path)
            res = session.get(full_url, verify=False, timeout=3, allow_redirects=False)

            if res.status_code == 200:
                severity = "medium"
                if "CRITICAL" in desc:
                    severity = "critical"
                elif "Admin" in desc or "Backup" in desc:
                    severity = "high"
                else:
                    severity = "info"

                # Determine Metasploit modules based on file type
                msf_modules = []
                if "git" in path:
                    msf_modules.append("auxiliary/scanner/http/git_scanner")
                elif "env" in path:
                    # Generic placeholder
                    msf_modules.append("auxiliary/scanner/http/replace_engine_scanner")
                elif "admin" in path:
                    msf_modules.append("auxiliary/scanner/http/admin_dir_finder")
                elif "php" in path:
                    msf_modules.append("auxiliary/scanner/http/php_version")
                else:
                    msf_modules.append("auxiliary/scanner/http/files_dir")

                findings.append(
                    ScanResult(
                        vuln_type="Sensitive File Exposure",
                        severity=severity.upper(),
                        title=f"Interesting File Found: {path}",
                        description=f"{desc} (Status: 200 OK)",
                        affected_url=full_url,
                        remediation=(
                            "Remove the file if not needed, or "
                            "restrict access permissions."
                        ),
                        proof_of_concept=f"curl -v {full_url}",
                        metasploit_modules=msf_modules,
                    )
                )
        except Exception:
            pass

    # 3. HTTP Methods Test (OPTIONS)
    try:
        res_options = session.options(target_url, verify=False, timeout=5)
        allowed_methods = res_options.headers.get("Allow", "")

        if "TRACE" in allowed_methods or "TRACK" in allowed_methods:
            findings.append(
                ScanResult(
                    vuln_type="Dangerous HTTP Methods",
                    severity="MEDIUM",
                    title="HTTP TRACE/TRACK Methods Enabled",
                    description=(
                        "The server supports TRACE or TRACK methods, which "
                        "can be used for Cross-Site Tracing (XST) attacks."
                    ),
                    affected_url=target_url,
                    remediation=(
                        "Disable TRACE and TRACK methods in the web server "
                        "configuration."
                    ),
                    metasploit_modules=["auxiliary/scanner/http/http_methods"],
                )
            )
    except Exception:
        pass

    return findings
