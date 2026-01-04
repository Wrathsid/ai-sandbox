"""
Directory Brute-Force Scanner
Discovers hidden directories and files using wordlist-based enumeration
Similar to DirBuster, GoBuster, and FFuF
"""

import logging
from typing import List, Set

try:
    from backend.security_scanner import ScanResult
except ImportError:
    from security_scanner import ScanResult
from urllib.parse import urljoin, urlparse
import concurrent.futures

logger = logging.getLogger(__name__)

# Common directory/file wordlist for discovery
COMMON_PATHS = [
    # Admin panels
    "admin",
    "administrator",
    "admin.php",
    "admin/",
    "wp-admin/",
    "phpmyadmin/",
    "cpanel",
    "webadmin",
    "controlpanel",
    "adminpanel",
    "admin-console",
    # API endpoints
    "api",
    "api/",
    "api/v1",
    "api/v2",
    "rest",
    "graphql",
    "swagger",
    "api-docs",
    "docs",
    "openapi.json",
    "swagger.json",
    "swagger-ui",
    # Common files
    "robots.txt",
    "sitemap.xml",
    "security.txt",
    ".well-known/security.txt",
    "humans.txt",
    "crossdomain.xml",
    "clientaccesspolicy.xml",
    # Backup/temp
    "backup",
    "backups",
    "backup/",
    "old",
    "temp",
    "tmp",
    "test",
    "dev",
    "stage",
    "staging",
    "demo",
    # Config/sensitive
    "config",
    "settings",
    "conf",
    "configuration",
    ".git",
    ".svn",
    ".env",
    ".DS_Store",
    # Upload directories
    "upload",
    "uploads",
    "files",
    "media",
    "images",
    "img",
    "assets",
    "static",
    "public",
    # Logs
    "logs",
    "log",
    "console",
    "debug",
    # Framework specific
    "vendor",
    "node_modules",
    "bower_components",
    "app",
    "src",
    "scripts",
    "js",
    "css",
    # Database
    "db",
    "database",
    "sql",
    "mysql",
    "phpmyadmin",
    # Status/health
    "status",
    "health",
    "healthcheck",
    "ping",
    "metrics",
    "actuator",
    "server-status",
    "server-info",
    # Authentication
    "login",
    "signin",
    "signup",
    "register",
    "auth",
    "logout",
    "password",
    "forgot-password",
]

# File extensions to try
EXTENSIONS = ["", ".php", ".html", ".txt", ".json", ".xml", ".bak", ".old"]


def scan_directories(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Brute-force common directories and files
    """
    findings = []

    logger.info("Starting directory brute-force scan")

    parsed_url = urlparse(target_url)
    base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"

    # Limit paths based on intensity
    if intensity == "passive":
        limit = 10  # Low: minimal paths
    elif intensity == "active":
        limit = 25  # Medium: moderate paths
    else:  # aggressive
        limit = None  # High: all paths
    paths_to_test = COMMON_PATHS[:limit] if limit else COMMON_PATHS

    # Build full URL list
    test_urls = set()
    for path in paths_to_test:
        # Try with and without extensions - Scale properly by intensity
        if intensity == "passive":
            ext_list = EXTENSIONS[:2]  # Low: minimal extensions
        elif intensity == "active":
            ext_list = EXTENSIONS[:4]  # Medium: moderate extensions
        else:  # aggressive
            ext_list = EXTENSIONS  # High: all extensions
        for ext in ext_list:
            test_url = urljoin(base_url, path + ext)
            test_urls.add(test_url)

    logger.info(f"Testing {len(test_urls)} paths...")

    # Use multi-threading for speed (if aggressive mode)
    if intensity == "aggressive":
        findings.extend(_parallel_scan(test_urls, session))
    else:
        findings.extend(_sequential_scan(test_urls, session))

    return findings


def _sequential_scan(test_urls: Set[str], session) -> List[ScanResult]:
    """Sequential scanning (safer but slower)"""
    findings = []

    for test_url in test_urls:
        result = _test_path(test_url, session)
        if result:
            findings.append(result)

    return findings


def _parallel_scan(test_urls: Set[str], session) -> List[ScanResult]:
    """Parallel scanning for aggressive mode"""
    findings = []

    # Use ThreadPoolExecutor for concurrent requests
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(_test_path, url, session): url for url in test_urls}

        for future in concurrent.futures.as_completed(futures):
            try:
                result = future.result()
                if result:
                    findings.append(result)
            except Exception as e:
                logger.debug(f"Error in parallel scan: {e}")

    return findings


def _test_path(test_url: str, session) -> ScanResult:
    """Test a single path"""
    try:
        response = session.get(test_url, timeout=5, verify=False, allow_redirects=False)

        # Check for various success indicators
        if response.status_code == 200:
            # Filter out false positives (custom 404 pages)
            if len(response.content) < 100:
                return None

            # Check if it's meaningful content
            content_type = response.headers.get("Content-Type", "")

            # Determine severity based on path
            severity = _determine_severity(test_url, response)

            return ScanResult(
                vuln_type="Directory/File Discovery",
                severity=severity,
                title=f'Discovered: {test_url.split("/")[-1]}',
                description=(
                    "A potentially sensitive directory or file was discovered "
                    "through brute-force enumeration."
                ),
                affected_url=test_url,
                proof_of_concept=(
                    f"GET {test_url}\nHTTP {response.status_code}\n\n"
                    f"Content-Type: {content_type}\n"
                    f"Size: {len(response.content)} bytes\n"
                    f"Preview: {response.text[:200]}..."
                ),
                remediation=(
                    "Review discovered paths and ensure they should be "
                    "publicly accessible. Implement proper authentication and "
                    "access controls. Use .htaccess or web server config to "
                    "deny access to sensitive directories."
                ),
                cvss_score=_get_cvss_score(test_url),
                cwe_id="CWE-548",
            )

        elif response.status_code == 403:
            # Forbidden - file exists but protected
            return ScanResult(
                vuln_type="Protected Resource Discovery",
                severity="LOW",
                title=f'Protected: {test_url.split("/")[-1]}',
                description=(
                    "A protected resource was discovered. Access is denied "
                    "but the path exists."
                ),
                affected_url=test_url,
                proof_of_concept=f"GET {test_url}\nHTTP 403 Forbidden",
                remediation="Verify access controls are correctly configured.",
                cvss_score=2.0,
                cwe_id="CWE-548",
            )

        elif response.status_code == 401:
            # Requires authentication
            return ScanResult(
                vuln_type="Authentication Required",
                severity="MEDIUM",
                title=f'Auth Required: {test_url.split("/")[-1]}',
                description=("A resource requiring authentication was " "discovered."),
                affected_url=test_url,
                proof_of_concept=f"GET {test_url}\nHTTP 401 Unauthorized",
                remediation="Ensure strong authentication is enforced.",
                cvss_score=4.0,
                cwe_id="CWE-548",
            )

    except Exception as e:
        logger.debug(f"Error testing {test_url}: {e}")

    return None


def _determine_severity(url: str, response) -> str:
    """Determine severity based on discovered path"""
    url_lower = url.lower()

    # Critical paths
    if any(
        x in url_lower
        for x in ["admin", ".git", ".env", "config", "backup", "database"]
    ):
        return "HIGH"

    # Medium risk
    if any(x in url_lower for x in ["api", "upload", "temp", "log"]):
        return "MEDIUM"

    # Low risk (informational)
    return "LOW"


def _get_cvss_score(url: str) -> float:
    """Get CVSS score based on path"""
    url_lower = url.lower()

    if any(x in url_lower for x in [".git", ".env", "admin", "phpmyadmin"]):
        return 7.5
    elif any(x in url_lower for x in ["backup", "config", "database"]):
        return 6.5
    elif any(x in url_lower for x in ["api", "upload", "log"]):
        return 5.0
    else:
        return 3.0
