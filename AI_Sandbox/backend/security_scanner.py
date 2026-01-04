"""
Security Scanner - Core Module
Performs real security assessments against web applications
For EDUCATIONAL use only - authorized targets only!
"""

import requests
import logging
import uuid
import urllib3
from urllib.parse import urlparse, urljoin
from typing import Dict, List, Optional
from bs4 import BeautifulSoup
from datetime import datetime, timezone
import random  # Added for deterministic mode

# Disable SSL warnings for testing
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = logging.getLogger(__name__)

# Request budgets per intensity level
INTENSITY_BUDGETS = {
    "passive": 15,  # Minimal probing
    "active": 50,  # Standard scanning
    "aggressive": 120,  # Deep analysis
}


class ScanResult:
    """Represents a single security finding"""

    def __init__(
        self,
        vuln_type: str,
        severity: str,
        title: str,
        description: str,
        affected_url: str,
        proof_of_concept: str = "",
        remediation: str = "",
        cvss_score: float = 0.0,
        cwe_id: str = "",
        metasploit_modules: List[str] = None,
        confidence: str = "HIGH",  # HIGH / MEDIUM / LOW
        requires_manual_review: bool = False,  # For auth/business logic
    ):
        self.vuln_type = vuln_type
        self.severity = severity
        self.title = title
        self.description = description
        self.affected_url = affected_url
        self.proof_of_concept = proof_of_concept
        self.remediation = remediation
        self.cvss_score = cvss_score
        self.cwe_id = cwe_id
        self.metasploit_modules = metasploit_modules or []
        self.confidence = confidence  # Proof-based verification
        self.requires_manual_review = requires_manual_review  # Auth/business logic
        self.discovered_at = datetime.now(timezone.utc).isoformat()
        self.metadata = {}  # Will be populated by scanner with version info

    def to_dict(self):
        return {
            "vuln_type": self.vuln_type,
            "severity": self.severity,
            "title": self.title,
            "description": self.description,
            "affected_url": self.affected_url,
            "proof_of_concept": self.proof_of_concept,
            "remediation": self.remediation,
            "cvss_score": self.cvss_score,
            "cwe_id": self.cwe_id,
            "metasploit_modules": self.metasploit_modules,
            "confidence": self.confidence,  # Proof-based verification
            "requires_manual_review": self.requires_manual_review,
            "discovered_at": self.discovered_at,
            "metadata": self.metadata,  # Scan versioning and traceability
        }


def sanitize_evidence(body: str, headers: str = None) -> tuple:
    """
    Sanitize evidence to prevent credential/PII leakage

    Following ChatGPT security guidelines:
    - Redact passwords, API keys, tokens
    - Redact AWS keys, Stripe keys
    - Redact Authorization and Cookie headers
    - Limit body length to 200 chars
    """
    import re

    patterns = [
        (
            r'(password|passwd|pwd)["\']?\s*[:=]\s*["\']?[^\s"\']+',
            "[REDACTED-PASSWORD]",
        ),
        (
            r'(api[_-]?key|apikey|token)["\']?\s*[:=]\s*["\']?[^\s"\']+',
            "[REDACTED-API-KEY]",
        ),
        (r"AKIA[0-9A-Z]{16}", "[REDACTED-AWS-KEY]"),
        (r"(Authorization|Cookie):\s*[^\r\n]+", r"\1: [REDACTED]"),
        (r"(sk|pk)_live_[a-zA-Z0-9]{24,}", "[REDACTED-STRIPE-KEY]"),
        (r"(Bearer|Basic)\s+[A-Za-z0-9\-._~+/]+=*", r"\1 [REDACTED]"),
    ]

    # Sanitize body
    for pattern, replacement in patterns:
        body = re.sub(pattern, replacement, body, flags=re.IGNORECASE)

    # Sanitize headers if provided
    if headers:
        for pattern, replacement in patterns:
            headers = re.sub(pattern, replacement, headers, flags=re.IGNORECASE)

    # Limit body length
    sanitized_body = body[:200] if len(body) > 200 else body

    return (sanitized_body, headers)


class SecurityScanner:
    """Main security scanning engine"""

    VERSION = "1.0.0"
    POLICY_VERSION = "2025-12-30"

    def __init__(self, deterministic=False):
        self.session = requests.Session()
        self.deterministic = deterministic

        # Enable deterministic mode for reproducibility
        if deterministic:
            random.seed(42)  # Fixed seed for reproducible scans
            self.scan_seed = 42
            # For deterministic mode, use a fixed user agent instead of rotating
            self.session.headers.update(
                {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                }
            )
        else:
            self.scan_seed = None
            self._rotate_user_agent()  # Randomize user agent only if not deterministic

        self.timeout = 10
        self.findings = []
        self.crawled_urls = set()
        self.forms = []
        self.target_status = {
            "available": False,
            "status_code": None,
            "server": None,
            "error": None,
        }
        self.scan_progress = {
            "total_modules": 0,
            "completed_modules": 0,
            "current_module": "",
            "requests_sent": 0,
            "vulnerabilities_found": 0,
        }

        # Request budgeting for intensity control
        self.request_budget = 0
        self.budget_exhausted = False

        # Target analysis results
        self.target_analysis = None
        self.executed_modules = []
        self.skipped_modules = []

    def _compute_module_hash(self) -> str:
        """
        Compute hash of all attack module files for verification.
        Ensures scan reproducibility and module integrity.
        """
        import hashlib
        import os

        module_dir = "attack_modules"
        if not os.path.exists(module_dir):
            return "no-modules"

        # Get all Python files in attack_modules directory
        module_files = sorted([f for f in os.listdir(module_dir) if f.endswith(".py")])

        # Compute combined hash
        hasher = hashlib.sha256()
        for filename in module_files:
            filepath = os.path.join(module_dir, filename)
            try:
                with open(filepath, "rb") as f:
                    hasher.update(f.read())
            except:
                pass  # Skip files that can't be read

        return hasher.hexdigest()[:16]  # First 16 chars for brevity

    def _generate_scan_id(self, url: str, mode: str, intensity: str) -> str:
        """
        Generate deterministic or random scan ID based on mode.
        Deterministic mode: Hash of (url + mode + intensity + seed)
        Normal mode: Random UUID
        """
        if self.deterministic:
            import hashlib

            data = f"{url}|{mode}|{intensity}|{self.scan_seed}"
            scan_hash = hashlib.sha256(data.encode()).hexdigest()[:16]
            return f"scan-{scan_hash}"
        else:
            return str(uuid.uuid4())

    def _rotate_user_agent(self):
        """Rotate user agent to evade detection"""
        import random

        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) "
            "Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) "
            "Version/17.1 Safari/605.1.15",
        ]
        self.session.headers.update({"User-Agent": random.choice(user_agents)})

    def _check_budget(self) -> bool:
        """
        Verify request budget not exceeded

        Returns:
            True if budget allows more requests, False if exhausted
        """
        if self.request_budget == 0:
            return True  # No budget set yet

        if self.scan_progress["requests_sent"] >= self.request_budget:
            if not self.budget_exhausted:
                logger.warning(
                    f"Request budget exhausted: {self.scan_progress['requests_sent']}/"
                    f"{self.request_budget} requests sent"
                )
                self.budget_exhausted = True
            return False
        return True

    def scan(
        self,
        target_url: str,
        mode: str = "attack",
        intensity: str = "active",
        deep_packet_inspection: bool = False,
        api_fuzzing: bool = False,
        **kwargs,
    ) -> Dict:
        """
        Main scanning function

        Args:
            target_url: The target URL to scan
            mode: 'attack' or 'defense'
            intensity: 'passive', 'active', or 'aggressive'
            deep_packet_inspection: Enable deep packet inspection (attack mode only)
            api_fuzzing: Enable API fuzzing tests (attack mode only)

        Returns:
            Dictionary containing scan results and metadata
        """
        logger.info(
            f"Starting scan: {target_url} "
            f"(mode={mode}, intensity={intensity}, "
            f"dpi={deep_packet_inspection}, fuzzing={api_fuzzing})"
        )

        scan_start = datetime.now(timezone.utc)
        scan_id = self._generate_scan_id(target_url, mode, intensity)
        module_hash = self._compute_module_hash()
        self.findings = []
        self.executed_modules = []
        self.skipped_modules = []

        # Set request budget based on intensity
        self.request_budget = INTENSITY_BUDGETS.get(intensity, 50)
        self.budget_exhausted = False
        logger.info(
            f"Request budget for '{intensity}' intensity: {self.request_budget}"
        )

        # Defense mode is intentionally disabled
        if mode == "defense":
            logger.info("Defense mode requested but is currently disabled")
            return {
                "success": False,
                "mode": "defense",
                "message": "Defense mode is temporarily disabled. Posture analysis engine is under development.",
                "findings": [],
                "statistics": {
                    "total_checks": 0,
                    "severity_counts": {
                        "critical": 0,
                        "high": 0,
                        "medium": 0,
                        "low": 0,
                        "info": 0,
                    },
                },
                "target_url": target_url,
                "scan_id": scan_id,
            }

        # Set scan timeout (4 minutes max)
        self.scan_timeout_seconds = 240
        self.scan_start_time = scan_start

        try:
            # Step 1: Validate target and check availability
            availability = self._check_service_availability(target_url)
            self.target_status = availability

            if not self._validate_target(target_url):
                return {
                    "success": False,
                    "error": "Invalid or unreachable target URL",
                    "target_status": self.target_status,
                }

            # Step 2: Analyze target type (static vs dynamic)
            from target_analyzer import detect_target_type

            self.target_analysis = detect_target_type(target_url, self.session)

            logger.info(
                f"Target: {self.target_analysis['type'].upper()} "
                f"({self.target_analysis['platform']}, "
                f"confidence: {self.target_analysis['confidence']})"
            )

            # Step 3: Initial reconnaissance
            # Hacker-grade: Use deeper crawling for aggressive scans
            crawl_depth = {
                "passive": 1,
                "active": 2,
                "aggressive": 5,  # NEW: Much deeper for penetration testing
            }.get(intensity, 2)
            self._crawl_site(target_url, max_depth=crawl_depth)

            # Step 3: Run appropriate scans based on mode
            if mode == "attack":
                self._run_attack_scans(
                    target_url,
                    intensity,
                    deep_packet_inspection=deep_packet_inspection,
                    api_fuzzing=api_fuzzing,
                )
            else:  # defense mode
                self._run_defense_analysis(target_url)

            # Consolidate findings (serialize dataclass to dict)
            # Populate metadata for traceability
            findings_as_dicts = []
            for f in self.findings:
                # Populate metadata before serialization
                f.metadata = {
                    "scanner_version": self.VERSION,
                    "policy_version": self.POLICY_VERSION,
                    "module_hash": module_hash,
                    "scan_id": scan_id,
                    "deterministic": self.deterministic,
                }

                findings_as_dicts.append(
                    {
                        "vuln_type": f.vuln_type,
                        "severity": f.severity,
                        "title": f.title,
                        "description": f.description,
                        "affected_url": f.affected_url,
                        "proof_of_concept": f.proof_of_concept,
                        "remediation": f.remediation,
                        "cvss_score": f.cvss_score,
                        "cwe_id": f.cwe_id,
                        "metasploit_modules": f.metasploit_modules,
                        "discovered_at": f.discovered_at,
                        "metadata": f.metadata,  # Include metadata in output
                    }
                )

            # NEW: Calculate security posture score
            security_score = None
            try:
                from security_posture import calculate_security_score

                security_score = calculate_security_score(findings_as_dicts)
                logger.info(
                    f"Security Posture Score: "
                    f"{security_score.get('overall', 0)}/100"
                )
            except Exception as e:
                logger.error(f"Security score calculation failed: {e}")

            # NEW: Enrich findings with threat intelligence
            enriched_findings = findings_as_dicts
            try:
                from threat_intel import enrich_findings_with_threat_intel

                enriched_findings = enrich_findings_with_threat_intel(findings_as_dicts)
                logger.info("Findings enriched with threat intelligence")
            except Exception as e:
                logger.error(f"Threat intelligence enrichment failed: {e}")

            # Prepare statistics
            severity_counts = {
                "critical": sum(
                    1 for f in enriched_findings if f["severity"] == "CRITICAL"
                ),
                "high": sum(1 for f in enriched_findings if f["severity"] == "HIGH"),
                "medium": sum(
                    1 for f in enriched_findings if f["severity"] == "MEDIUM"
                ),
                "low": sum(1 for f in enriched_findings if f["severity"] == "LOW"),
                "info": sum(1 for f in enriched_findings if f["severity"] == "INFO"),
            }

            # Initialize defense metrics
            risk_level = None
            compliance_score = None
            posture_score = None

            # Defense Mode: Transform findings to focus on security posture
            if mode == "defense":
                enriched_findings = self._transform_for_defense_mode(enriched_findings)

                # Calculate defensive metrics
                risk_level = self._calculate_risk_level(severity_counts)
                compliance_score = self._calculate_compliance_score(enriched_findings)

                # Add to security_score (rename for defense mode clarity)
                posture_score = security_score

            result = {
                "success": True,
                "scan_id": scan_id,
                "target_url": target_url,
                "mode": mode,
                "intensity": intensity,
                "target_status": self.target_status,  # NEW: Include availability
                "findings": enriched_findings,  # Now with threat intelligence
                "security_score": security_score,  # NEW: Security score
                "statistics": {
                    "total_findings": len(enriched_findings),
                    "severity_counts": severity_counts,
                    # Kept original key name
                    "urls_crawled": len(self.crawled_urls),
                    "forms_found": len(self.forms),
                    # Kept original key name
                    "requests_sent": self.scan_progress["requests_sent"],
                    "scan_duration_seconds": round(
                        (datetime.now(timezone.utc) - scan_start).total_seconds(), 2
                    ),
                    "modules_executed": self.scan_progress["completed_modules"],
                    "total_modules": self.scan_progress["total_modules"],
                },
                # TRANSPARENCY METADATA (proves intensity is real)
                "scan_metadata": {
                    "mode": mode,
                    "intensity": intensity,
                    "target_type": self.target_analysis["type"]
                    if self.target_analysis
                    else "unknown",
                    "platform": self.target_analysis["platform"]
                    if self.target_analysis
                    else "unknown",
                    "detection_confidence": self.target_analysis["confidence"]
                    if self.target_analysis
                    else "unknown",
                    "request_budget": self.request_budget,
                    "budget_exhausted": self.budget_exhausted,
                    "modules_executed": len(self.executed_modules),
                    "modules_skipped": len(self.skipped_modules),
                    "execution_details": self.executed_modules,
                    "skipped_details": self.skipped_modules,
                    "detection_indicators": self.target_analysis["indicators"]
                    if self.target_analysis
                    else [],
                },
                "completed_at": datetime.now(timezone.utc).isoformat(),
            }

            # Add defense-specific metrics
            if mode == "defense":
                result["risk_level"] = risk_level
                result["compliance_score"] = compliance_score
                result["posture_score"] = posture_score

            return result

        except Exception as e:
            logger.error(f"Scan failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "partial_findings": [f.to_dict() for f in self.findings],
            }

    def _check_service_availability(self, url: str) -> dict:
        """Check if target is actually serving content"""
        try:
            response = self.session.get(
                url, timeout=self.timeout, verify=False, allow_redirects=True
            )

            status_code = response.status_code
            available = 200 <= status_code < 400

            return {
                "available": available,
                "status_code": status_code,
                "server": response.headers.get("Server", "Unknown"),
                "error": None if available else f"HTTP {status_code}",
            }
        except requests.exceptions.Timeout:
            return {
                "available": False,
                "status_code": None,
                "server": None,
                "error": "Connection timeout",
            }
        except requests.exceptions.ConnectionError as e:
            return {
                "available": False,
                "status_code": None,
                "server": None,
                "error": f"Connection error: {str(e)[:100]}",
            }
        except Exception as e:
            return {
                "available": False,
                "status_code": None,
                "server": None,
                "error": f"Error: {str(e)[:100]}",
            }

    def _validate_target(self, url: str) -> bool:
        """Validate target URL format and check availability"""
        # First, validate URL format
        try:
            parsed = urlparse(url)
            if not parsed.scheme or not parsed.netloc:
                logger.error(f"Invalid URL format: {url}")
                return False

            # Attempt connection with proper error handling
            try:
                response = self.session.get(
                    url, timeout=self.timeout, verify=False, allow_redirects=True
                )
                self.scan_progress["requests_sent"] += 1

                # Check for server errors (5xx) - target is down
                if response.status_code >= 500:
                    logger.error(
                        f"Target unavailable - server error {response.status_code}. "
                        f"Backend is down or misconfigured. Cannot scan."
                    )
                    return False

                # Check for client errors (4xx) - warn but may continue for some
                if response.status_code >= 400:
                    if response.status_code == 404:
                        logger.warning(
                            f"Target URL returns 404 - verify the URL is correct. "
                            f"Will attempt limited scan."
                        )
                        return True  # Allow scan - might find other paths
                    elif response.status_code == 403:
                        logger.warning(
                            f"Target returns 403 Forbidden - access restricted. "
                            f"Will attempt scan with limited scope."
                        )
                        return True  # Allow scan - might find accessible paths
                    else:
                        logger.error(
                            f"Target returns client error {response.status_code}. "
                            f"Cannot scan effectively."
                        )
                        return False

                # Success - target is accessible
                logger.info(
                    f"Target validated successfully "
                    f"(status: {response.status_code})"
                )
                return True

            except requests.exceptions.Timeout:
                logger.error(
                    "Target timed out - server not responding. "
                    "Check if URL is correct and server is reachable."
                )
                return False

            except requests.exceptions.SSLError as e:
                # SSL errors should be reported but allow scan to continue
                logger.warning(
                    f"SSL certificate error: {e}. "
                    f"Will continue scan with SSL verification disabled."
                )
                return True  # Allow scan - SSL module will report this

            except requests.exceptions.ConnectionError as e:
                # Check if it's a DNS resolution issue
                if "Name or service not known" in str(
                    e
                ) or "nodename nor servname provided" in str(e):
                    logger.error(f"DNS resolution failed - domain does not exist: {e}")
                    return False

                # For AWS infrastructure, connection might fail from certain
                # networks but URL is still valid
                if "amazonaws.com" in url or "elb.amazonaws.com" in url:
                    # Only bypass if it's a connection refused (service down)
                    # not DNS or other network errors
                    if "Connection refused" in str(e) or "Connection reset" in str(e):
                        logger.warning(
                            f"AWS endpoint connection failed: {e}. "
                            f"Service may be down."
                        )
                        return False
                    logger.warning(
                        f"AWS URL may not be reachable from this network. "
                        f"Allowing scan attempt: {e}"
                    )
                    return True

                logger.error(f"Connection failed: {e}")
                return False

            except Exception as e:
                logger.error(f"Unexpected error during validation: {e}")
                return False

        except Exception as e:
            logger.error(f"Target validation failed: {e}")
            return False

    def _crawl_site(self, base_url: str, max_depth: int = 2):
        """Crawl the site to discover URLs and forms"""
        logger.info(f"Crawling site: {base_url} (max_depth={max_depth})")
        self.scan_progress["current_module"] = "Site Crawling"

        # Hacker-grade: Prioritize URLs with parameters (potential injection
        # points)
        to_crawl = [(base_url, 0)]
        parametrized_urls = []  # High-priority targets

        while to_crawl:
            url, depth = to_crawl.pop(0)

            if url in self.crawled_urls or depth > max_depth:
                continue

            self.crawled_urls.add(url)

            try:
                response = self.session.get(url, timeout=self.timeout, verify=False)
                self.scan_progress["requests_sent"] += 1

                if "text/html" not in response.headers.get("Content-Type", ""):
                    continue

                soup = BeautifulSoup(response.text, "html.parser")

                # Extract forms
                forms = soup.find_all("form")
                for form in forms:
                    form_data = self._parse_form(form, url)
                    if form_data:
                        self.forms.append(form_data)

                # Extract links
                if depth < max_depth:
                    for link in soup.find_all("a", href=True):
                        next_url = urljoin(url, str(link["href"]))
                        parsed = urlparse(next_url)
                        base_parsed = urlparse(base_url)

                        # Only crawl same domain
                        if parsed.netloc == base_parsed.netloc:
                            # Hacker-grade: Prioritize URLs with query
                            # parameters
                            if "?" in next_url:
                                parametrized_urls.append((next_url, depth + 1))
                            else:
                                to_crawl.append((next_url, depth + 1))

            except Exception as e:
                logger.debug(f"Failed to crawl {url}: {e}")
                continue

            # Process prioritized parametrized URLs first
            if parametrized_urls:
                to_crawl = parametrized_urls + to_crawl
                parametrized_urls = []

        logger.info(
            f"Crawled {len(self.crawled_urls)} URLs, " f"found {len(self.forms)} forms"
        )

    def _parse_form(self, form_elem, url: str) -> Optional[Dict]:
        """Parse HTML form to extract fields"""
        try:
            action = form_elem.get("action", "")
            method = form_elem.get("method", "get").lower()

            # Get absolute action URL
            if action:
                action_url = urljoin(url, action)
            else:
                action_url = url

            # Extract input fields
            inputs = []
            for input_elem in form_elem.find_all(["input", "textarea", "select"]):
                input_name = input_elem.get("name")
                input_type = input_elem.get("type", "text")

                if input_name:
                    inputs.append({"name": input_name, "type": input_type})

            if not inputs:
                return None

            return {
                "url": action_url,
                "method": method,
                "inputs": inputs,
                "source_url": url,
            }

        except Exception as e:
            logger.debug(f"Failed to parse form: {e}")
            return None

    def _run_attack_scans(
        self,
        target_url: str,
        intensity: str,
        deep_packet_inspection: bool = False,
        api_fuzzing: bool = False,
    ):
        """Run attack-mode scans"""
        logger.info(f"Running attack scans (intensity: {intensity})")

        # Import attack modules
        from attack_modules.sql_injection import test_sql_injection
        from attack_modules.xss_detector import test_xss
        from attack_modules.csrf_tester import test_csrf
        from attack_modules.security_headers import check_security_headers
        from attack_modules.ssl_tls import analyze_ssl_tls
        from attack_modules.aws_scanner import scan_aws_misconfigurations

        # NEW: Hacker-grade file hunter
        from attack_modules.sensitive_files import scan_sensitive_files

        # Import NEW advanced penetration testing modules
        # NEW: DirBuster-like scanning
        from attack_modules.directory_bruteforce import scan_directories
        from attack_modules.waf_detection import detect_waf  # NEW: WAF

        # NEW: JWT security analysis
        from attack_modules.jwt_analyzer import analyze_jwt_tokens

        # NEW: Advanced CORS exploitation
        from attack_modules.cors_advanced import test_advanced_cors

        # Import NEW OWASP Top 10 modules
        from attack_modules.broken_access_control import test_access_control
        from attack_modules.ssrf_detector import test_ssrf
        from attack_modules.deserialization_tester import test_deserialization
        from attack_modules.logging_analyzer import analyze_logging

        # Import NEW advanced attack modules
        from attack_modules.auth_bypass import test_auth_bypass
        from attack_modules.api_security import test_api_security

        # Import NEW AWS advanced attacker modules
        from attack_modules.exposed_credentials_detector import (
            detect_exposed_credentials,
        )
        from attack_modules.aws_resource_enum import enumerate_aws_resources
        from attack_modules.privilege_escalation import scan_privilege_escalation
        from attack_modules.s3_vulnerability_scanner import scan_s3_vulnerabilities

        # Import new reconnaissance modules
        from attack_modules.s3_discovery import discover_s3_buckets

        # DISABLED: subdomain_enum - FALSE POSITIVES
        # Flags ALL discovered subdomains as vulnerabilities
        # from attack_modules.subdomain_enum import enumerate_subdomains
        # REMOVED: Port Scanner - container limitations prevent accurate port scanning
        # from attack_modules.port_scanner import scan_ports
        from attack_modules.cloudfront_analyzer import analyze_cloudfront
        from attack_modules.cert_intelligence import analyze_certificate

        # Reconnaissance modules (run first to gather intel)
        recon_modules = [
            # NEW: Detect protective controls first
            ("WAF Detection", detect_waf),
            ("Certificate Intelligence", analyze_certificate),
            # ('Subdomain Enumeration', enumerate_subdomains),  # DISABLED: false positives
            ("S3 Bucket Discovery", discover_s3_buckets),
            # REMOVED: Port Scanning - container limitations
            # ('Port Scanning', scan_ports),
            ("Sensitive File Discovery", scan_sensitive_files),
            # NEW: DirBuster-style scan
            ("Directory Brute-Force", scan_directories),
        ]

        # Core security testing modules
        attack_modules = [
            ("Security Headers Check", check_security_headers),
            ("SSL/TLS Analysis", analyze_ssl_tls),
            ("SQL Injection Test", test_sql_injection),
            ("XSS Detection", test_xss),
            ("CSRF Test", test_csrf),
            ("Broken Access Control", test_access_control),  # NEW OWASP
            ("SSRF Detection", test_ssrf),  # NEW OWASP
            ("Deserialization Test", test_deserialization),  # NEW OWASP
            ("Security Logging Analysis", analyze_logging),  # NEW OWASP
            ("Authentication Bypass", test_auth_bypass),  # NEW Advanced
            ("API Security Test", test_api_security),  # NEW Advanced
            # NEW: JWT vulnerabilities
            ("JWT Token Analysis", analyze_jwt_tokens),
            ("Advanced CORS Test", test_advanced_cors),  # NEW: CORS exploit
        ]

        # REMOVED: Nikto and Nmap - produce false positives and simulated results
        # from attack_modules.nikto_scanner import run_nikto_scan
        # from attack_modules.nmap_scanner import run_nmap_scan
        # recon_modules.insert(0, ('Nikto Server Analysis', run_nikto_scan))
        # recon_modules.insert(1, ('Nmap Network Scan', run_nmap_scan))

        # DISABLED: Deep Packet Inspection - produces false positives
        # - Flags slow network as "timing attack vector" (line 134)
        # - Flags missing keep-alive as vulnerability (subjective)
        # if deep_packet_inspection:
        #     from attack_modules.deep_packet_inspection import deep_packet_inspection as dpi_module
        #     recon_modules.insert(0, ('Deep Packet Inspection', dpi_module))

        # DISABLED: API Fuzzing - produces false positives
        # - Flags ANY discovered API as "info disclosure" (line 59)
        # - Flags > 5 HTTP methods as excessive (subjective)
        # - Flags 500 errors as vulns (could be normal error handling)
        # if api_fuzzing:
        #     from attack_modules.api_fuzzing import api_fuzzing as fuzzing_module
        #     attack_modules.insert(0, ('API Fuzzing', fuzzing_module))

        # Add AWS scanner for AWS-hosted sites
        parsed_url = urlparse(target_url)
        if (
            "amazonaws.com" in parsed_url.netloc
            or "cloudfront.net" in parsed_url.netloc
        ):
            attack_modules.append(("AWS Security Scan", scan_aws_misconfigurations))
            recon_modules.append(("CloudFront Analysis", analyze_cloudfront))

            # Add advanced AWS attacker modules for AWS targets
            attack_modules.extend(
                [
                    ("Exposed Credentials Detection", detect_exposed_credentials),
                    ("AWS Resource Enumeration", enumerate_aws_resources),
                    ("IAM Privilege Escalation", scan_privilege_escalation),
                    ("S3 Vulnerability Scan", scan_s3_vulnerabilities),
                ]
            )

        # Combine all modules
        all_modules_unfiltered = recon_modules + attack_modules

        # CRITICAL: Filter modules based on intensity to ensure different behavior
        # This ensures Low/Medium/High actually execute differently, not just pass a parameter

        if intensity == "passive":
            # LOW (PASSIVE): Only passive, read-only checks. NO exploitation.
            logger.info("PASSIVE mode: Running passive modules only (no exploitation)")
            all_modules = [
                # Passive infrastructure checks only
                ("WAF Detection", detect_waf),
                ("Security Headers Check", check_security_headers),
                ("SSL/TLS Analysis", analyze_ssl_tls),
                ("Certificate Intelligence", analyze_certificate),
                ("Security Logging Analysis", analyze_logging),
            ]

            # Add AWS passive checks if applicable
            if (
                "amazonaws.com" in parsed_url.netloc
                or "cloudfront.net" in parsed_url.netloc
            ):
                all_modules.extend(
                    [
                        ("AWS Security Scan", scan_aws_misconfigurations),
                        ("CloudFront Analysis", analyze_cloudfront),
                        ("Exposed Credentials Detection", detect_exposed_credentials),
                    ]
                )

            logger.info(
                f"Passive mode: {len(all_modules)} modules (vs {len(all_modules_unfiltered)} in aggressive)"
            )

        elif intensity == "active":
            # MEDIUM (ACTIVE): Standard confirmations, moderate testing
            logger.info("ACTIVE mode: Running standard modules with confirmations")
            all_modules = [
                # Passive checks
                ("WAF Detection", detect_waf),
                ("Security Headers Check", check_security_headers),
                ("SSL/TLS Analysis", analyze_ssl_tls),
                ("Certificate Intelligence", analyze_certificate),
                ("Security Logging Analysis", analyze_logging),
                # Active testing with confirmations
                ("SQL Injection Test", test_sql_injection),
                ("XSS Detection", test_xss),
                ("CSRF Test", test_csrf),
                ("Broken Access Control", test_access_control),
                ("SSRF Detection", test_ssrf),
                ("Advanced CORS Test", test_advanced_cors),
                ("JWT Token Analysis", analyze_jwt_tokens),
                # Moderate recon
                ("Sensitive File Discovery", scan_sensitive_files),
                ("S3 Bucket Discovery", discover_s3_buckets),
            ]

            # Add AWS modules
            if (
                "amazonaws.com" in parsed_url.netloc
                or "cloudfront.net" in parsed_url.netloc
            ):
                all_modules.extend(
                    [
                        ("AWS Security Scan", scan_aws_misconfigurations),
                        ("CloudFront Analysis", analyze_cloudfront),
                        ("Exposed Credentials Detection", detect_exposed_credentials),
                        ("AWS Resource Enumeration", enumerate_aws_resources),
                    ]
                )

            logger.info(
                f"Active mode: {len(all_modules)} modules (vs {len(all_modules_unfiltered)} in aggressive)"
            )

        else:  # intensity == 'aggressive'
            # HIGH (AGGRESSIVE): Full module set with deep testing
            logger.info("AGGRESSIVE mode: Running ALL modules with deep testing")
            all_modules = all_modules_unfiltered  # Run everything
            logger.info(f"Aggressive mode: {len(all_modules)} modules (full suite)")

        # Smart module filtering based on target availability
        if not self.target_status.get("available", False):
            # Target is unavailable (5xx or connection error)
            # Only run infrastructure-level modules
            logger.warning(
                f"Target unavailable (status: {self.target_status.get('status_code')}). "
                f"Running infrastructure-only scan."
            )

            infrastructure_modules = [
                ("Security Headers Check", check_security_headers),
                ("SSL/TLS Analysis", analyze_ssl_tls),
                ("Certificate Intelligence", analyze_certificate),
                # REMOVED: Port Scanning - container limitations
                # ('Port Scanning', scan_ports),
                ("WAF Detection", detect_waf),
            ]

            all_modules = infrastructure_modules
            logger.info(
                f"Skipping {len(recon_modules) + len(attack_modules) - len(infrastructure_modules)} "
                f"content-dependent modules due to target unavailability"
            )

        # STATIC SITE FILTERING: Skip irrelevant modules for static sites
        if self.target_analysis and self.target_analysis["type"] == "static":
            confidence = self.target_analysis["confidence"]
            platform = self.target_analysis["platform"]

            # Define modules to skip for static sites
            static_skip_modules = [
                "SQL Injection Test",
                "XSS Detection",
                "CSRF Test",
                "SSRF Detection",
                "Deserialization Test",
                "Authentication Bypass",
                "Broken Access Control",
                "API Security Test",
            ]

            # Handle confidence levels
            if confidence == "high":
                # Strict filtering - skip all injection modules
                logger.info(
                    f"Static site detected (platform: {platform}, confidence: {confidence}) - "
                    f"skipping injection/exploitation modules"
                )
                filtered_modules = [
                    (name, func)
                    for name, func in all_modules
                    if name not in static_skip_modules
                ]

                # Track skipped modules
                for name in static_skip_modules:
                    if any(m[0] == name for m in all_modules):
                        self.skipped_modules.append(
                            {
                                "name": name,
                                "reason": f"Static {platform} site detected (no server-side code)",
                            }
                        )

                all_modules = filtered_modules
                logger.info(f"Filtered to {len(all_modules)} modules for static site")

            elif confidence == "medium":
                # Limited probing allowed
                logger.warning(
                    f"Medium confidence static detection ({platform}) - "
                    f"limited probing enabled"
                )
                # Don't skip modules, but they'll get fewer requests due to budget

            # Cap aggressive behavior for static sites
            if intensity == "aggressive" and confidence in ["high", "medium"]:
                logger.info(
                    "Aggressive + Static = Deep config analysis "
                    "(no fuzzing/validation phase)"
                )
                # Validation phase will be skipped in module execution

        self.scan_progress["total_modules"] = len(all_modules)

        for module_name, test_func in all_modules:
            # Type hint for mypy
            if not callable(test_func):
                continue

            # Check scan timeout before each module
            elapsed = (
                datetime.now(timezone.utc) - self.scan_start_time
            ).total_seconds()
            if elapsed > self.scan_timeout_seconds:
                logger.warning(
                    f"Scan timeout reached ({self.scan_timeout_seconds}s). "
                    f"Returning partial results with {len(self.findings)} findings."
                )
                break

            # Check request budget
            if not self._check_budget():
                logger.warning(
                    f"Request budget exhausted. Stopping scan with {len(self.findings)} findings."
                )
                break

            self.scan_progress["current_module"] = module_name
            logger.info(f"Running: {module_name}")

            # Track execution start
            module_start_time = datetime.now(timezone.utc)
            requests_before = self.scan_progress["requests_sent"]

            try:
                results = test_func(
                    target_url=target_url,
                    session=self.session,
                    forms=self.forms,
                    crawled_urls=list(self.crawled_urls),
                    intensity=intensity,
                )

                if results:
                    self.findings.extend(results)
                    self.scan_progress["vulnerabilities_found"] = len(self.findings)

                self.scan_progress["completed_modules"] += 1

                # Track module execution stats
                module_duration = (
                    datetime.now(timezone.utc) - module_start_time
                ).total_seconds()
                module_requests = self.scan_progress["requests_sent"] - requests_before

                self.executed_modules.append(
                    {
                        "name": module_name,
                        "duration": round(module_duration, 2),
                        "requests": module_requests,
                        "findings": len(results) if results else 0,
                    }
                )

            except Exception as e:
                logger.error(f"Attack module '{module_name}' failed: {e}")
                continue

    def _run_defense_analysis(self, target_url: str):
        """
        Run defense-mode analysis

        ENHANCED: Now runs ALL attack modules in passive mode to provide
        comprehensive vulnerability assessment without intrusive testing
        """
        logger.info("Running comprehensive defense analysis")

        # Import all the same modules as attack mode
        from attack_modules.sql_injection import test_sql_injection
        from attack_modules.xss_detector import test_xss
        from attack_modules.csrf_tester import test_csrf
        from attack_modules.security_headers import check_security_headers
        from attack_modules.ssl_tls import analyze_ssl_tls
        from attack_modules.aws_scanner import scan_aws_misconfigurations
        from attack_modules.sensitive_files import scan_sensitive_files
        from attack_modules.directory_bruteforce import scan_directories
        from attack_modules.waf_detection import detect_waf
        from attack_modules.jwt_analyzer import analyze_jwt_tokens
        from attack_modules.cors_advanced import test_advanced_cors

        from attack_modules.broken_access_control import test_access_control
        from attack_modules.ssrf_detector import test_ssrf
        from attack_modules.deserialization_tester import test_deserialization
        from attack_modules.logging_analyzer import analyze_logging
        from attack_modules.auth_bypass import test_auth_bypass
        from attack_modules.api_security import test_api_security

        # Reconnaissance modules
        from attack_modules.s3_discovery import discover_s3_buckets
        from attack_modules.subdomain_enum import enumerate_subdomains

        # REMOVED: Port Scanner - container limitations
        # from attack_modules.port_scanner import scan_ports
        from attack_modules.cloudfront_analyzer import analyze_cloudfront
        from attack_modules.cert_intelligence import analyze_certificate

        # AWS-specific modules (if applicable)
        from attack_modules.exposed_credentials_detector import (
            detect_exposed_credentials,
        )
        from attack_modules.aws_resource_enum import enumerate_aws_resources
        from attack_modules.privilege_escalation import scan_privilege_escalation
        from attack_modules.s3_vulnerability_scanner import scan_s3_vulnerabilities

        # Build Defense Mode module list - POSTURE ANALYSIS ONLY
        # Per ChatGPT guidance: Defense Mode is NOT passive exploitation
        # Defense Mode checks "Is this control present?" not "Can this be exploited?"
        defense_modules = [
            # Security Controls (Read-Only Checks)
            ("WAF Detection", detect_waf),
            ("Security Headers Analysis", check_security_headers),
            ("SSL/TLS Configuration", analyze_ssl_tls),
            ("Certificate Intelligence", analyze_certificate),
            (
                "CORS Configuration Check",
                test_advanced_cors,
            ),  # Header check only, no exploitation
            # Configuration Analysis (Passive Observation)
            (
                "Sensitive File Exposure",
                scan_sensitive_files,
            ),  # Known paths only, no fuzzing
            ("Security Logging Analysis", analyze_logging),  # If passive observation
        ]

        # REMOVED FROM DEFENSE MODE (Exploitation attempts - belong in Attack Mode only):
        # - SQL Injection Vectors (active testing)
        # - XSS Vulnerabilities (payload testing)
        # - CSRF Protection (state-change testing)
        # - Broken Access Control (unauthorized access attempts)
        # - SSRF Vulnerabilities (payload callbacks)
        # - Deserialization Issues (exploit testing)
        # - Authentication Bypass (exploitation)
        # - API Security (if exploitative)
        # - Directory Enumeration (fuzzing/brute-force)
        # - JWT Token Security (ONLY passive in Defense: header inspection, alg=none detection,
        #                       structure analysis. NO cracking, brute-force, or replay attacks)

        # REMOVED: Nikto and Nmap from defense mode - false positives
        # from attack_modules.nikto_scanner import run_nikto_scan
        # from attack_modules.nmap_scanner import run_nmap_scan
        # defense_modules.insert(5, ('Nikto Configuration Scan', run_nikto_scan))
        # defense_modules.insert(6, ('Nmap Port Scan', run_nmap_scan))

        # Add AWS-specific modules if target is AWS (Passive Posture Analysis Only)
        parsed_url = urlparse(target_url)
        if (
            "amazonaws.com" in parsed_url.netloc
            or "cloudfront.net" in parsed_url.netloc
        ):
            defense_modules.extend(
                [
                    (
                        "AWS Security Review",
                        scan_aws_misconfigurations,
                    ),  # Configuration check
                    ("CloudFront Analysis", analyze_cloudfront),  # CDN configuration
                    (
                        "S3 Bucket Configuration",
                        discover_s3_buckets,
                    ),  # Public access check (already fixed for public ≠ vulnerable)
                    (
                        "AWS Credential Exposure",
                        detect_exposed_credentials,
                    ),  # Passive scan for exposed creds
                    # REMOVED: Exploitation attempts (belong in Attack Mode only)
                    # - AWS Resource Enumeration (may be intrusive)
                    # - IAM Privilege Escalation (active exploitation)
                    # - S3 Vulnerabilities (duplicate of S3 Bucket Configuration)
                ]
            )

        self.scan_progress["total_modules"] = len(defense_modules)

        # Run all modules in PASSIVE mode for safety
        for module_name, analyze_func in defense_modules:
            # Check scan timeout before each module
            elapsed = (
                datetime.now(timezone.utc) - self.scan_start_time
            ).total_seconds()
            if elapsed > self.scan_timeout_seconds:
                logger.warning(
                    f"Scan timeout reached ({self.scan_timeout_seconds}s). "
                    f"Returning partial results with {len(self.findings)} findings."
                )
                break

            self.scan_progress["current_module"] = module_name
            logger.info(f"Running: {module_name}")

            try:
                results = analyze_func(
                    target_url=target_url,
                    session=self.session,
                    forms=self.forms,
                    crawled_urls=list(self.crawled_urls),
                    intensity="passive",  # ALWAYS passive for defense mode
                )

                if results:
                    self.findings.extend(results)
                    self.scan_progress["vulnerabilities_found"] = len(self.findings)

                self.scan_progress["completed_modules"] += 1

            except Exception as e:
                logger.error(f"Defense module '{module_name}' failed: {e}")
                continue

    def get_progress(self) -> Dict:
        """Get current scan progress"""
        total = self.scan_progress["total_modules"]
        completed = self.scan_progress["completed_modules"]

        progress_percentage = (completed / total * 100) if total > 0 else 0

        return {
            "progress_percentage": round(progress_percentage, 1),
            "current_module": self.scan_progress["current_module"],
            "completed_modules": completed,
            "total_modules": total,
            "requests_sent": self.scan_progress["requests_sent"],
            "vulnerabilities_found": self.scan_progress["vulnerabilities_found"],
        }

    def _transform_for_defense_mode(self, findings: List[Dict]) -> List[Dict]:
        """Transform findings for defense mode - filter and reframe"""
        defense_findings = []

        # Configuration/Posture issues (always include)
        config_types = [
            "Security Headers",
            "SSL/TLS",
            "CORS",
            "Information Disclosure",
            "Security Misconfiguration",
            "Certificate Intelligence",
            "Subdomain Enumeration",
            "Infrastructure Mapping",
        ]

        for finding in findings:
            # Include all configuration findings
            if any(
                config_type.lower() in finding["vuln_type"].lower()
                for config_type in config_types
            ):
                defense_findings.append(finding)
            # Include HIGH/CRITICAL exploit findings (for awareness)
            elif finding["severity"] in ["HIGH", "CRITICAL"]:
                # Reframe as defensive recommendation
                finding = finding.copy()
                finding["title"] = f"[Action Required] {finding['title']}"
                finding[
                    "description"
                ] = f"Security Gap Detected: {finding['description']}"
                defense_findings.append(finding)
            # Filter out LOW-severity attack-specific findings
            elif finding["severity"] not in ["INFO", "LOW"]:
                defense_findings.append(finding)

        return defense_findings

    def _calculate_risk_level(self, severity_counts: Dict) -> str:
        """Calculate overall risk level based on severity distribution"""
        if severity_counts.get("critical", 0) > 0:
            return "CRITICAL"
        elif severity_counts.get("high", 0) >= 3:
            return "HIGH"
        elif (
            severity_counts.get("high", 0) > 0 or severity_counts.get("medium", 0) >= 5
        ):
            return "MEDIUM"
        elif severity_counts.get("medium", 0) > 0 or severity_counts.get("low", 0) >= 5:
            return "LOW"
        else:
            return "MINIMAL"

    def _calculate_compliance_score(self, findings: List[Dict]) -> int:
        """Calculate compliance score (0-100) based on security controls"""
        total_checks = 10  # Standard security controls
        passed_checks = total_checks

        # Deduct points for missing controls
        control_checks = {
            "Security Headers": -2,  # CSP, X-Frame-Options, etc.
            "SSL/TLS": -3,  # Certificate issues
            "CORS": -1,  # Misconfiguration
            "Information Disclosure": -1,  # Server banners
        }

        for finding in findings:
            for control, penalty in control_checks.items():
                if control.lower() in finding["vuln_type"].lower() and finding[
                    "severity"
                ] in ["HIGH", "CRITICAL"]:
                    passed_checks += penalty

        # Ensure score is between 0-100
        compliance_score = max(0, min(100, int((passed_checks / total_checks) * 100)))
        return compliance_score
