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


# Disable SSL warnings for testing
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = logging.getLogger(__name__)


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
        metasploit_modules: List[str] = None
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
        self.discovered_at = datetime.now(timezone.utc).isoformat()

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
            "discovered_at": self.discovered_at
        }


class SecurityScanner:
    """Main security scanning engine"""

    def __init__(self):
        self.session = requests.Session()
        self._rotate_user_agent()  # Randomize user agent
        self.timeout = 10
        self.findings = []
        self.crawled_urls = set()
        self.forms = []
        self.target_status = {
            'available': False,
            'status_code': None,
            'server': None,
            'error': None
        }
        self.scan_progress = {
            'total_modules': 0,
            'completed_modules': 0,
            'current_module': '',
            'requests_sent': 0,
            'vulnerabilities_found': 0
        }

    def _rotate_user_agent(self):
        """Rotate user agent to evade detection"""
        import random
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
            '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) '
            'Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
            'AppleWebKit/605.1.15 (KHTML, like Gecko) '
            'Version/17.1 Safari/605.1.15',
        ]
        self.session.headers.update({
            'User-Agent': random.choice(user_agents)
        })

    def scan(
            self,
            target_url: str,
            mode: str = 'attack',
            intensity: str = 'active',
            deep_packet_inspection: bool = False,
            api_fuzzing: bool = False,
            **kwargs) -> Dict:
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
            f"dpi={deep_packet_inspection}, fuzzing={api_fuzzing})")

        scan_start = datetime.now(timezone.utc)
        scan_id = str(uuid.uuid4())
        self.findings = []

        try:
            # Step 1: Validate target and check availability
            availability = self._check_service_availability(target_url)
            self.target_status = availability
            
            if not self._validate_target(target_url):
                return {
                    'success': False,
                    'error': 'Invalid or unreachable target URL',
                    'target_status': self.target_status
                }

            # Step 2: Initial reconnaissance
            # Hacker-grade: Use deeper crawling for aggressive scans
            crawl_depth = {
                'passive': 1,
                'active': 2,
                'aggressive': 5  # NEW: Much deeper for penetration testing
            }.get(intensity, 2)
            self._crawl_site(target_url, max_depth=crawl_depth)

            # Step 3: Run appropriate scans based on mode
            if mode == 'attack':
                self._run_attack_scans(
                    target_url,
                    intensity,
                    deep_packet_inspection=deep_packet_inspection,
                    api_fuzzing=api_fuzzing
                )
            else:  # defense mode
                self._run_defense_analysis(target_url)

            # Consolidate findings (serialize dataclass to dict)
            findings_as_dicts = [
                {
                    'vuln_type': f.vuln_type,
                    'severity': f.severity,
                    'title': f.title,
                    'description': f.description,
                    'affected_url': f.affected_url,
                    'proof_of_concept': f.proof_of_concept,
                    'remediation': f.remediation,
                    'cvss_score': f.cvss_score,
                    'cwe_id': f.cwe_id,
                    'metasploit_modules': f.metasploit_modules,
                    'discovered_at': f.discovered_at  # Include timing
                }
                for f in self.findings
            ]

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
                enriched_findings = enrich_findings_with_threat_intel(
                    findings_as_dicts)
                logger.info("Findings enriched with threat intelligence")
            except Exception as e:
                logger.error(f"Threat intelligence enrichment failed: {e}")

            # Prepare statistics
            severity_counts = {
                'critical': sum(
                    1 for f in enriched_findings
                    if f['severity'] == 'CRITICAL'
                ),
                'high': sum(
                    1 for f in enriched_findings
                    if f['severity'] == 'HIGH'
                ),
                'medium': sum(
                    1 for f in enriched_findings
                    if f['severity'] == 'MEDIUM'
                ),
                'low': sum(
                    1 for f in enriched_findings
                    if f['severity'] == 'LOW'
                ),
                'info': sum(
                    1 for f in enriched_findings
                    if f['severity'] == 'INFO'
                )
            }

            return {
                'success': True,
                'scan_id': scan_id,
                'target_url': target_url,
                'mode': mode,
                'intensity': intensity,
                'target_status': self.target_status,  # NEW: Include availability
                'findings': enriched_findings,  # Now with threat intelligence
                'security_score': security_score,  # NEW: Security score
                'statistics': {
                    'total_findings': len(enriched_findings),
                    'severity_counts': severity_counts,
                    # Kept original key name
                    'urls_crawled': len(self.crawled_urls),
                    'forms_found': len(self.forms),
                    # Kept original key name
                    'requests_sent': self.scan_progress['requests_sent'],
                    'scan_duration_seconds': round(
                        (datetime.now(timezone.utc) - scan_start)
                        .total_seconds(), 2
                    ),
                    'modules_executed': self.scan_progress[
                        'completed_modules'],
                    'total_modules': self.scan_progress['total_modules']
                },
                'completed_at': datetime.now(timezone.utc).isoformat()
            }

        except Exception as e:
            logger.error(f"Scan failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'partial_findings': [f.to_dict() for f in self.findings]
            }

    def _check_service_availability(self, url: str) -> dict:
        """Check if target is actually serving content"""
        try:
            response = self.session.get(
                url, timeout=self.timeout, verify=False, allow_redirects=True)
            
            status_code = response.status_code
            available = 200 <= status_code < 400
            
            return {
                'available': available,
                'status_code': status_code,
                'server': response.headers.get('Server', 'Unknown'),
                'error': None if available else f"HTTP {status_code}"
            }
        except requests.exceptions.Timeout:
            return {
                'available': False,
                'status_code': None,
                'server': None,
                'error': 'Connection timeout'
            }
        except requests.exceptions.ConnectionError as e:
            return {
                'available': False,
                'status_code': None,
                'server': None,
                'error': f'Connection error: {str(e)[:100]}'
            }
        except Exception as e:
            return {
                'available': False,
                'status_code': None,
                'server': None,
                'error': f'Error: {str(e)[:100]}'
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
                    url, timeout=self.timeout, verify=False,
                    allow_redirects=True
                )
                self.scan_progress['requests_sent'] += 1
                
                # Check for server errors (5xx) - target is down
                if response.status_code >= 500:
                    logger.error(
                        f"Target unavailable - server error {response.status_code}. "
                        f"Backend is down or misconfigured. Cannot scan.")
                    return False
                
                # Check for client errors (4xx) - warn but may continue for some
                if response.status_code >= 400:
                    if response.status_code == 404:
                        logger.warning(
                            f"Target URL returns 404 - verify the URL is correct. "
                            f"Will attempt limited scan.")
                        return True  # Allow scan - might find other paths
                    elif response.status_code == 403:
                        logger.warning(
                            f"Target returns 403 Forbidden - access restricted. "
                            f"Will attempt scan with limited scope.")
                        return True  # Allow scan - might find accessible paths
                    else:
                        logger.error(
                            f"Target returns client error {response.status_code}. "
                            f"Cannot scan effectively.")
                        return False
                
                # Success - target is accessible
                logger.info(
                    f"Target validated successfully "
                    f"(status: {response.status_code})")
                return True
                
            except requests.exceptions.Timeout:
                logger.error(
                    "Target timed out - server not responding. "
                    "Check if URL is correct and server is reachable.")
                return False
                
            except requests.exceptions.SSLError as e:
                # SSL errors should be reported but allow scan to continue
                logger.warning(
                    f"SSL certificate error: {e}. "
                    f"Will continue scan with SSL verification disabled.")
                return True  # Allow scan - SSL module will report this
                
            except requests.exceptions.ConnectionError as e:
                # Check if it's a DNS resolution issue
                if 'Name or service not known' in str(e) or \
                   'nodename nor servname provided' in str(e):
                    logger.error(
                        f"DNS resolution failed - domain does not exist: {e}")
                    return False
                
                # For AWS infrastructure, connection might fail from certain
                # networks but URL is still valid
                if 'amazonaws.com' in url or 'elb.amazonaws.com' in url:
                    # Only bypass if it's a connection refused (service down)
                    # not DNS or other network errors
                    if 'Connection refused' in str(e) or \
                       'Connection reset' in str(e):
                        logger.warning(
                            f"AWS endpoint connection failed: {e}. "
                            f"Service may be down.")
                        return False
                    logger.warning(
                        f"AWS URL may not be reachable from this network. "
                        f"Allowing scan attempt: {e}")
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
        self.scan_progress['current_module'] = 'Site Crawling'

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
                response = self.session.get(
                    url, timeout=self.timeout, verify=False)
                self.scan_progress['requests_sent'] += 1

                if 'text/html' not in response.headers.get('Content-Type',
                                                           ''):
                    continue

                soup = BeautifulSoup(response.text, 'html.parser')

                # Extract forms
                forms = soup.find_all('form')
                for form in forms:
                    form_data = self._parse_form(form, url)
                    if form_data:
                        self.forms.append(form_data)

                # Extract links
                if depth < max_depth:
                    for link in soup.find_all('a', href=True):
                        next_url = urljoin(url, str(link['href']))
                        parsed = urlparse(next_url)
                        base_parsed = urlparse(base_url)

                        # Only crawl same domain
                        if parsed.netloc == base_parsed.netloc:
                            # Hacker-grade: Prioritize URLs with query
                            # parameters
                            if '?' in next_url:
                                parametrized_urls.append((next_url,
                                                          depth + 1))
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
            f"Crawled {len(self.crawled_urls)} URLs, "
            f"found {len(self.forms)} forms"
        )

    def _parse_form(self, form_elem, url: str) -> Optional[Dict]:
        """Parse HTML form to extract fields"""
        try:
            action = form_elem.get('action', '')
            method = form_elem.get('method', 'get').lower()

            # Get absolute action URL
            if action:
                action_url = urljoin(url, action)
            else:
                action_url = url

            # Extract input fields
            inputs = []
            for input_elem in form_elem.find_all(
                    ['input', 'textarea', 'select']):
                input_name = input_elem.get('name')
                input_type = input_elem.get('type', 'text')

                if input_name:
                    inputs.append({
                        'name': input_name,
                        'type': input_type
                    })

            if not inputs:
                return None

            return {
                'url': action_url,
                'method': method,
                'inputs': inputs,
                'source_url': url
            }

        except Exception as e:
            logger.debug(f"Failed to parse form: {e}")
            return None

    def _run_attack_scans(
            self,
            target_url: str,
            intensity: str,
            deep_packet_inspection: bool = False,
            api_fuzzing: bool = False):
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
        from attack_modules.credential_exfiltration import (
            exfiltrate_credentials)
        from attack_modules.aws_resource_enum import enumerate_aws_resources
        from attack_modules.privilege_escalation import (
            scan_privilege_escalation)
        from attack_modules.s3_vulnerability_scanner import (
            scan_s3_vulnerabilities)

        # Import new reconnaissance modules
        from attack_modules.s3_discovery import discover_s3_buckets
        from attack_modules.subdomain_enum import enumerate_subdomains
        from attack_modules.port_scanner import scan_ports
        from attack_modules.cloudfront_analyzer import analyze_cloudfront
        from attack_modules.cert_intelligence import analyze_certificate

        # Reconnaissance modules (run first to gather intel)
        recon_modules = [
            # NEW: Detect protective controls first
            ('WAF Detection', detect_waf),
            ('Certificate Intelligence', analyze_certificate),
            ('Subdomain Enumeration', enumerate_subdomains),
            ('S3 Bucket Discovery', discover_s3_buckets),
            ('Port Scanning', scan_ports),
            ('Sensitive File Discovery', scan_sensitive_files),
            # NEW: DirBuster-style scan
            ('Directory Brute-Force', scan_directories),
        ]

        # Core security testing modules
        attack_modules = [
            ('Security Headers Check', check_security_headers),
            ('SSL/TLS Analysis', analyze_ssl_tls),
            ('SQL Injection Test', test_sql_injection),
            ('XSS Detection', test_xss),
            ('CSRF Test', test_csrf),
            ('Broken Access Control', test_access_control),  # NEW OWASP
            ('SSRF Detection', test_ssrf),  # NEW OWASP
            ('Deserialization Test', test_deserialization),  # NEW OWASP
            ('Security Logging Analysis', analyze_logging),  # NEW OWASP
            ('Authentication Bypass', test_auth_bypass),  # NEW Advanced
            ('API Security Test', test_api_security),  # NEW Advanced
            # NEW: JWT vulnerabilities
            ('JWT Token Analysis', analyze_jwt_tokens),
            ('Advanced CORS Test', test_advanced_cors),  # NEW: CORS exploit
        ]

        # Import and add Nikto-style scanner
        from attack_modules.nikto_scanner import run_nikto_scan
        from attack_modules.nmap_scanner import run_nmap_scan

        recon_modules.insert(
            0, ('Nikto Server Analysis', run_nikto_scan))  # Run early
        recon_modules.insert(
            1, ('Nmap Network Scan', run_nmap_scan))  # Run early
        
        # Add Deep Packet Inspection if enabled
        if deep_packet_inspection:
            from attack_modules.deep_packet_inspection import (
                deep_packet_inspection as dpi_module
            )
            recon_modules.insert(
                2, ('Deep Packet Inspection', dpi_module))
        
        # Add API Fuzzing if enabled
        if api_fuzzing:
            from attack_modules.api_fuzzing import api_fuzzing as fuzzing_module
            attack_modules.insert(
                0, ('API Fuzzing', fuzzing_module))  # Run early

        # Add AWS scanner for AWS-hosted sites
        parsed_url = urlparse(target_url)
        if ('amazonaws.com' in parsed_url.netloc or
                'cloudfront.net' in parsed_url.netloc):
            attack_modules.append(
                ('AWS Security Scan', scan_aws_misconfigurations))
            recon_modules.append(('CloudFront Analysis', analyze_cloudfront))

            # Add advanced AWS attacker modules for AWS targets
            attack_modules.extend([
                ('Credential Exfiltration', exfiltrate_credentials),
                ('AWS Resource Enumeration', enumerate_aws_resources),
                ('IAM Privilege Escalation', scan_privilege_escalation),
                ('S3 Vulnerability Scan', scan_s3_vulnerabilities),
            ])

        # Combine all modules
        all_modules = recon_modules + attack_modules
        
        # Smart module filtering based on target availability
        if not self.target_status.get('available', False):
            # Target is unavailable (5xx or connection error)
            # Only run infrastructure-level modules
            logger.warning(
                f"Target unavailable (status: {self.target_status.get('status_code')}). "
                f"Running infrastructure-only scan.")
            
            infrastructure_modules = [
                ('Security Headers Check', check_security_headers),
                ('SSL/TLS Analysis', analyze_ssl_tls),
                ('Certificate Intelligence', analyze_certificate),
                ('Port Scanning', scan_ports),
                ('WAF Detection', detect_waf),
            ]
            
            all_modules = infrastructure_modules
            logger.info(
                f"Skipping {len(recon_modules) + len(attack_modules) - len(infrastructure_modules)} "
                f"content-dependent modules due to target unavailability")
        
        self.scan_progress['total_modules'] = len(all_modules)

        for module_name, test_func in all_modules:
            # Type hint for mypy
            if not callable(test_func):
                continue
            self.scan_progress['current_module'] = module_name
            logger.info(f"Running: {module_name}")

            try:
                results = test_func(
                    target_url=target_url,
                    session=self.session,
                    forms=self.forms,
                    crawled_urls=list(self.crawled_urls),
                    intensity=intensity
                )

                if results:
                    self.findings.extend(results)
                    self.scan_progress['vulnerabilities_found'] = len(
                        self.findings)

                self.scan_progress['completed_modules'] += 1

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
        from attack_modules.port_scanner import scan_ports
        from attack_modules.cloudfront_analyzer import analyze_cloudfront
        from attack_modules.cert_intelligence import analyze_certificate

        # AWS-specific modules (if applicable)
        from attack_modules.credential_exfiltration import (
            exfiltrate_credentials
        )
        from attack_modules.aws_resource_enum import enumerate_aws_resources
        from attack_modules.privilege_escalation import (
            scan_privilege_escalation
        )
        from attack_modules.s3_vulnerability_scanner import (
            scan_s3_vulnerabilities
        )

        # Build comprehensive defense module list
        defense_modules = [
            # Security posture (always run)
            ('WAF Detection', detect_waf),
            ('Security Headers Analysis', check_security_headers),
            ('SSL/TLS Configuration', analyze_ssl_tls),
            ('Certificate Intelligence', analyze_certificate),

            # Vulnerability detection (passive)
            ('Sensitive File Exposure', scan_sensitive_files),
            ('Directory Enumeration', scan_directories),
            ('JWT Token Security', analyze_jwt_tokens),
            ('CORS Configuration', test_advanced_cors),
            ('SQL Injection Vectors', test_sql_injection),
            ('XSS Vulnerabilities', test_xss),
            ('CSRF Protection', test_csrf),
            ('Broken Access Control', test_access_control),
            ('SSRF Vulnerabilities', test_ssrf),
            ('Deserialization Issues', test_deserialization),
            ('Security Logging', analyze_logging),
            ('Authentication Bypass', test_auth_bypass),
            ('API Security', test_api_security),
        ]

        # Add Nikto for defense analysis too
        from attack_modules.nikto_scanner import run_nikto_scan
        from attack_modules.nmap_scanner import run_nmap_scan

        defense_modules.insert(5, ('Nikto Configuration Scan',
                                   run_nikto_scan))
        defense_modules.insert(6, ('Nmap Port Scan', run_nmap_scan))

        # Add AWS-specific modules if target is AWS
        parsed_url = urlparse(target_url)
        if ('amazonaws.com' in parsed_url.netloc or
                'cloudfront.net' in parsed_url.netloc):
            defense_modules.extend([
                ('AWS Security Review', scan_aws_misconfigurations),
                ('CloudFront Analysis', analyze_cloudfront),
                ('S3 Bucket Discovery', discover_s3_buckets),
                ('Subdomain Enumeration', enumerate_subdomains),
                ('Port Configuration', scan_ports),
                ('AWS Credential Exposure', exfiltrate_credentials),
                ('AWS Resource Enumeration', enumerate_aws_resources),
                ('IAM Privilege Escalation', scan_privilege_escalation),
                ('S3 Vulnerabilities', scan_s3_vulnerabilities),
            ])

        self.scan_progress['total_modules'] = len(defense_modules)

        # Run all modules in PASSIVE mode for safety
        for module_name, analyze_func in defense_modules:
            self.scan_progress['current_module'] = module_name
            logger.info(f"Running: {module_name}")

            try:
                results = analyze_func(
                    target_url=target_url,
                    session=self.session,
                    forms=self.forms,
                    crawled_urls=list(self.crawled_urls),
                    intensity='passive'  # ALWAYS passive for defense mode
                )

                if results:
                    self.findings.extend(results)
                    self.scan_progress['vulnerabilities_found'] = len(
                        self.findings)

                self.scan_progress['completed_modules'] += 1

            except Exception as e:
                logger.error(f"Defense module '{module_name}' failed: {e}")
                continue

    def get_progress(self) -> Dict:
        """Get current scan progress"""
        total = self.scan_progress['total_modules']
        completed = self.scan_progress['completed_modules']

        progress_percentage = (completed / total * 100) if total > 0 else 0

        return {
            'progress_percentage': round(
                progress_percentage,
                1),
            'current_module': self.scan_progress['current_module'],
            'completed_modules': completed,
            'total_modules': total,
            'requests_sent': self.scan_progress['requests_sent'],
            'vulnerabilities_found': self.scan_progress[
                'vulnerabilities_found']
        }
