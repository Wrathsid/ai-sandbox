"""
Sensitive File Discovery Module
Hunts for exposed files that contain credentials, configurations, or
sensitive data
"""

import logging
from typing import List

try:
    from backend.security_scanner import ScanResult
except ImportError:
    from security_scanner import ScanResult
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)

# High-value target files that attackers look for
SENSITIVE_FILES = [
    # Environment and configuration
    ".env",
    ".env.local",
    ".env.production",
    "env",
    "config.php",
    "wp-config.php",
    "configuration.php",
    "settings.php",
    "database.yml",
    "config.yml",
    "config.json",
    "app.config",
    "web.config",
    # Version control
    ".git/HEAD",
    ".git/config",
    ".gitignore",
    ".svn/entries",
    # SSH keys
    "id_rsa",
    "id_dsa",
    ".ssh/id_rsa",
    ".ssh/authorized_keys",
    # Docker
    "docker-compose.yml",
    "Dockerfile",
    ".dockerignore",
    # Database dumps
    "dump.sql",
    "database.sql",
    "backup.sql",
    "db.sql",
    # Logs
    "error.log",
    "access.log",
    "debug.log",
    "application.log",
    # Backups
    "backup.zip",
    "backup.tar.gz",
    "backup.tar",
    "site.zip",
    # Admin/Debug pages
    "phpinfo.php",
    "info.php",
    "test.php",
    "admin.php",
    "login.php",
    # Cloud provider metadata
    "instance-data.json",
    "userdata.sh",
]

# Common backup extensions
BACKUP_EXTENSIONS = [".bak", ".old", ".orig", ".save", ".swp", "~", ".tmp"]

# Technology-specific endpoints
TECH_ENDPOINTS = {
    "Spring Boot": [
        "/actuator",
        "/actuator/health",
        "/actuator/env",
        "/actuator/metrics",
        "/actuator/mappings",
        "/actuator/configprops",
        "/actuator/heapdump",
    ],
    "Django": [
        "/__debug__/",
        "/admin/",
        "/static/admin/",
    ],
    "Laravel": [
        "/.env",
        "/storage/logs/laravel.log",
        "/public/.env",
    ],
    "WordPress": [
        "/wp-admin/",
        "/wp-config.php",
        "/wp-content/debug.log",
        "/xmlrpc.php",
    ],
    "ASP.NET": [
        "/web.config",
        "/app.config",
        "/trace.axd",
    ],
}


def scan_sensitive_files(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Scan for exposed sensitive files and directories
    """
    findings = []

    logger.info("Scanning for sensitive files and directories")

    parsed_url = urlparse(target_url)
    base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"

    # 1. Check for common sensitive files
    findings.extend(_check_sensitive_files(base_url, session, intensity))

    # 2. Check for backup versions of discovered pages
    if intensity in ["active", "aggressive"]:
        findings.extend(_check_backup_files(crawled_urls, session))

    # 3. Check for technology-specific endpoints
    if intensity == "aggressive":
        findings.extend(_check_tech_endpoints(base_url, session))

    return findings


def _check_sensitive_files(base_url: str, session, intensity: str) -> List[ScanResult]:
    """Check for common sensitive files"""
    findings = []

    # Limit scope based on intensity - Scale properly
    if intensity == "passive":
        files_to_check = SENSITIVE_FILES[:10]  # Low: minimal files
    elif intensity == "active":
        files_to_check = SENSITIVE_FILES[:30]  # Medium: moderate files
    else:  # aggressive
        files_to_check = SENSITIVE_FILES  # High: all files

    for file_path in files_to_check:
        # Try both root and common subdirectories
        test_urls = [
            urljoin(base_url, file_path),
            urljoin(base_url, f"/{file_path}"),
        ]

        for test_url in test_urls:
            try:
                response = session.get(
                    test_url, timeout=5, verify=False, allow_redirects=False
                )

                # Check if file exists (200 or 403 indicates it exists)
                if response.status_code == 200:
                    findings.append(
                        ScanResult(
                            vuln_type="Sensitive File Exposure",
                            severity=(
                                "CRITICAL"
                                if any(
                                    x in file_path for x in [".env", "id_rsa", "config"]
                                )
                                else "HIGH"
                            ),
                            title=f"Exposed Sensitive File: {file_path}",
                            description=(
                                f'The sensitive file "{file_path}" is publicly '
                                f"accessible. This file may contain credentials, "
                                f"API keys, or configuration secrets."
                            ),
                            affected_url=test_url,
                            proof_of_concept=(
                                f"GET {test_url}\nHTTP {response.status_code}\n\n"
                                f"File size: {len(response.content)} bytes\n"
                                f"Preview: {response.text[:200]}..."
                            ),
                            remediation=(
                                "1. Immediately remove or restrict access to "
                                "this file.\n"
                                "2. Rotate any exposed credentials.\n"
                                "3. Use .htaccess or web server config to "
                                "deny access to sensitive files.\n"
                                "4. Never commit sensitive files to public "
                                "repositories."
                            ),
                            cvss_score=(
                                9.1
                                if ".env" in file_path or "id_rsa" in file_path
                                else 7.5
                            ),
                            cwe_id="CWE-552",
                        )
                    )
                    logger.warning(f"Sensitive file exposed: {test_url}")

                elif response.status_code == 403:
                    # File exists but is forbidden - still a finding
                    findings.append(
                        ScanResult(
                            vuln_type="Sensitive File Discovery",
                            severity="MEDIUM",
                            title=f"Sensitive File Exists (Protected): " f"{file_path}",
                            description=(
                                f'The file "{file_path}" exists on the server '
                                f"but is protected by access controls."
                            ),
                            affected_url=test_url,
                            proof_of_concept=(
                                f"GET {test_url}\nHTTP 403 Forbidden\n\n"
                                f"File exists but access is denied."
                            ),
                            remediation=(
                                "Verify that access controls are properly "
                                "configured. Consider renaming or moving the "
                                "file."
                            ),
                            cvss_score=3.7,
                            cwe_id="CWE-552",
                        )
                    )

            except Exception as e:
                logger.debug(f"Error checking {test_url}: {e}")
                continue

    return findings


def _check_backup_files(crawled_urls: List[str], session) -> List[ScanResult]:
    """Check for backup versions of discovered files"""
    findings = []
    tested = set()

    # Only check HTML pages
    html_urls = [
        url
        for url in crawled_urls
        if not url.split(".")[-1] in ["jpg", "png", "css", "js"]
    ]

    for url in html_urls[:50]:  # Limit to avoid too many requests
        parsed = urlparse(url)
        path = parsed.path

        # Skip root
        if path in ["/", ""]:
            continue

        for ext in BACKUP_EXTENSIONS:
            backup_url = url + ext

            if backup_url in tested:
                continue
            tested.add(backup_url)

            try:
                response = session.get(
                    backup_url, timeout=5, verify=False, allow_redirects=False
                )

                if response.status_code == 200:
                    findings.append(
                        ScanResult(
                            vuln_type="Backup File Exposure",
                            severity="HIGH",
                            title="Exposed Backup File",
                            description=(
                                "A backup version of a page was discovered. "
                                "Backup files often contain source code, "
                                "comments, or sensitive information not present "
                                "in production."
                            ),
                            affected_url=backup_url,
                            proof_of_concept=f"GET {backup_url}\nHTTP 200 OK\n\n"
                            f"Original URL: {url}\n"
                            f"Backup file size: {len(response.content)} bytes",
                            remediation=(
                                "Remove all backup files from the web root. Use "
                                "version control instead of file backups."
                            ),
                            cvss_score=6.5,
                            cwe_id="CWE-530",
                        )
                    )
                    logger.warning(f"Backup file found: {backup_url}")

            except Exception as e:
                logger.debug(f"Error checking backup {backup_url}: {e}")
                continue

    return findings


def _check_tech_endpoints(base_url: str, session) -> List[ScanResult]:
    """Check for technology-specific endpoints"""
    findings = []

    for tech_name, endpoints in TECH_ENDPOINTS.items():
        for endpoint in endpoints:
            test_url = urljoin(base_url, endpoint)

            try:
                response = session.get(
                    test_url, timeout=5, verify=False, allow_redirects=True
                )

                if response.status_code == 200:
                    # Check for specific indicators
                    is_valid = False

                    if tech_name == "Spring Boot" and "actuator" in endpoint:
                        is_valid = (
                            '"status"' in response.text
                            or "application" in response.text
                        )
                    elif tech_name == "Django" and "debug" in endpoint:
                        is_valid = "django-debug-toolbar" in response.text.lower()
                    else:
                        is_valid = len(response.content) > 100

                    if is_valid:
                        findings.append(
                            ScanResult(
                                vuln_type="Exposed Debug/Admin Endpoint",
                                severity="HIGH",
                                title=f"{tech_name} Debug Endpoint Exposed",
                                description=(
                                    f"A {tech_name} debug or admin endpoint is "
                                    f"publicly accessible. These endpoints can "
                                    f"reveal sensitive configuration and system "
                                    f"information."
                                ),
                                affected_url=test_url,
                                proof_of_concept=f"GET {test_url}\nHTTP 200 OK\n\n"
                                f"Technology: {tech_name}\n"
                                f"Response preview:\n{response.text[:300]}...",
                                remediation=(
                                    f"Disable or restrict access to {tech_name} "
                                    f"debug endpoints in production. Use "
                                    f"authentication and IP whitelisting."
                                ),
                                cvss_score=7.5,
                                cwe_id="CWE-215",
                            )
                        )
                        logger.warning(f"{tech_name} endpoint exposed: {test_url}")

            except Exception as e:
                logger.debug(f"Error checking {test_url}: {e}")
                continue

    return findings
