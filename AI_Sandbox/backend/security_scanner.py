"""
Security Scanner - Core Module
Performs real security assessments against web applications
For EDUCATIONAL use only - authorized targets only!
"""

import requests
import time
import json
import re
import logging
import uuid
import urllib3
from urllib.parse import urlparse, urljoin, parse_qs, urlencode
from typing import Dict, List, Tuple, Optional
from bs4 import BeautifulSoup
from datetime import datetime, timezone
import concurrent.futures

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
        cwe_id: str = ""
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
            "discovered_at": self.discovered_at
        }


class SecurityScanner:
    """Main security scanning engine"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'SecurityScanner/1.0 (Educational Testing)'
        })
        self.timeout = 10
        self.findings = []
        self.crawled_urls = set()
        self.forms = []
        self.scan_progress = {
            'total_modules': 0,
            'completed_modules': 0,
            'current_module': '',
            'requests_sent': 0,
            'vulnerabilities_found': 0
        }

    def scan(self, target_url: str, mode: str = 'attack', intensity: str = 'active') -> Dict:
        """
        Main scanning function
        
        Args:
            target_url: The target URL to scan
            mode: 'attack' or 'defense'
            intensity: 'passive', 'active', or 'aggressive'
        
        Returns:
            Dictionary containing scan results and metadata
        """
        logger.info(f"Starting scan: {target_url} (mode={mode}, intensity={intensity})")
        
        scan_start = datetime.now(timezone.utc)
        scan_id = str(uuid.uuid4())
        self.findings = []
        
        try:
            # Step 1: Validate target
            if not self._validate_target(target_url):
                return {
                    'success': False,
                    'error': 'Invalid or unreachable target URL'
                }
            
            # Step 2: Initial reconnaissance
            self._crawl_site(target_url, max_depth=2 if intensity != 'passive' else 1)
            
            # Step 3: Run appropriate scans based on mode
            if mode == 'attack':
                self._run_attack_scans(target_url, intensity)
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
                    'discovered_at': f.discovered_at # Include discovered_at from original ScanResult
                }
                for f in self.findings
            ]
            
            # NEW: Calculate security posture score
            security_score = None
            try:
                from security_posture import calculate_security_score
                security_score = calculate_security_score(findings_as_dicts)
                logger.info(f"Security Posture Score: {security_score.get('overall', 0)}/100")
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
                'critical': sum(1 for f in enriched_findings if f['severity'] == 'CRITICAL'),
                'high': sum(1 for f in enriched_findings if f['severity'] == 'HIGH'),
                'medium': sum(1 for f in enriched_findings if f['severity'] == 'MEDIUM'),
                'low': sum(1 for f in enriched_findings if f['severity'] == 'LOW'),
                'info': sum(1 for f in enriched_findings if f['severity'] == 'INFO')
            }
            
            return {
                'success': True,
                'scan_id': scan_id,
                'target_url': target_url,
                'mode': mode,
                'intensity': intensity,
                'findings': enriched_findings,  # Now with threat intelligence
                'security_score': security_score,  # NEW: Security posture score
                'statistics': {
                    'total_findings': len(enriched_findings),
                    'severity_counts': severity_counts,
                    'urls_crawled': len(self.crawled_urls), # Kept original key name
                    'forms_found': len(self.forms),
                    'requests_sent': self.scan_progress['requests_sent'], # Kept original key name
                    'scan_duration_seconds': round((datetime.now(timezone.utc) - scan_start).total_seconds(), 2),
                    'modules_executed': self.scan_progress['completed_modules'],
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

    def _validate_target(self, url: str) -> bool:
        """Validate target URL format and attempt connection"""
        # First, validate URL format
        try:
            parsed = urlparse(url)
            if not parsed.scheme or not parsed.netloc:
                logger.error(f"Invalid URL format: {url}")
                return False
            
            # Attempt connection but be permissive - allow scan even if temporarily unreachable
            try:
                response = self.session.get(url, timeout=self.timeout, verify=False, allow_redirects=True)
                self.scan_progress['requests_sent'] += 1
                # Accept any response, including errors - we'll discover issues during scanning
                logger.info(f"Target responded with status: {response.status_code}")
                return True
            except requests.exceptions.Timeout:
                logger.warning(f"Target timed out but URL format is valid - proceeding with scan")
                return True  # Allow scan to proceed, timeout might be temporary
            except requests.exceptions.ConnectionError as e:
                # For AWS infrastructure, connection might fail from localhost but be valid
                if 'amazonaws.com' in url or 'elb.amazonaws.com' in url:
                    logger.warning(f"AWS URL not reachable from localhost but allowing scan: {e}")
                    return True
                logger.error(f"Connection failed: {e}")
                return False
            except Exception as e:
                logger.warning(f"Connection attempt failed but URL is valid: {e}")
                return True  # Be permissive - allow scan to proceed
        except Exception as e:
            logger.error(f"Target validation failed: {e}")
            return False

    def _crawl_site(self, base_url: str, max_depth: int = 2):
        """Crawl the site to discover URLs and forms"""
        logger.info(f"Crawling site: {base_url}")
        self.scan_progress['current_module'] = 'Site Crawling'
        
        to_crawl = [(base_url, 0)]
        
        while to_crawl:
            url, depth = to_crawl.pop(0)
            
            if url in self.crawled_urls or depth > max_depth:
                continue
            
            self.crawled_urls.add(url)
            
            try:
                response = self.session.get(url, timeout=self.timeout, verify=False)
                self.scan_progress['requests_sent'] += 1
                
                if 'text/html' not in response.headers.get('Content-Type', ''):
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
                            to_crawl.append((next_url, depth + 1))
            
            except Exception as e:
                logger.debug(f"Failed to crawl {url}: {e}")
                continue
        
        logger.info(f"Crawled {len(self.crawled_urls)} URLs, found {len(self.forms)} forms")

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
            for input_elem in form_elem.find_all(['input', 'textarea', 'select']):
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

    def _run_attack_scans(self, target_url: str, intensity: str):
        """Run attack-mode scans"""
        logger.info(f"Running attack scans (intensity: {intensity})")
        
        # Import attack modules
        from attack_modules.sql_injection import test_sql_injection
        from attack_modules.xss_detector import test_xss
        from attack_modules.csrf_tester import test_csrf
        from attack_modules.security_headers import check_security_headers
        from attack_modules.ssl_tls import analyze_ssl_tls
        from attack_modules.aws_scanner import scan_aws_misconfigurations
        
        # Import NEW OWASP Top 10 modules
        from attack_modules.broken_access_control import test_access_control
        from attack_modules.ssrf_detector import test_ssrf
        from attack_modules.deserialization_tester import test_deserialization
        from attack_modules.logging_analyzer import analyze_logging
        
        # Import NEW advanced attack modules
        from attack_modules.auth_bypass import test_auth_bypass
        from attack_modules.api_security import test_api_security
        
        # Import NEW AWS advanced attacker modules
        from attack_modules.credential_exfiltration import exfiltrate_credentials
        from attack_modules.aws_resource_enum import enumerate_aws_resources
        from attack_modules.privilege_escalation import scan_privilege_escalation
        from attack_modules.s3_vulnerability_scanner import scan_s3_vulnerabilities
        
        # Import new reconnaissance modules
        from attack_modules.s3_discovery import discover_s3_buckets
        from attack_modules.subdomain_enum import enumerate_subdomains
        from attack_modules.port_scanner import scan_ports
        from attack_modules.cloudfront_analyzer import analyze_cloudfront
        from attack_modules.cert_intelligence import analyze_certificate
        
        # Reconnaissance modules (run first to gather intel)
        recon_modules = [
            ('Certificate Intelligence', analyze_certificate),
            ('Subdomain Enumeration', enumerate_subdomains),
            ('S3 Bucket Discovery', discover_s3_buckets),
            ('Port Scanning', scan_ports),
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
        ]
        
        # Add AWS scanner for AWS-hosted sites
        parsed_url = urlparse(target_url)
        if 'amazonaws.com' in parsed_url.netloc or 'cloudfront.net' in parsed_url.netloc:
            attack_modules.append(('AWS Security Scan', scan_aws_misconfigurations))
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
                    self.scan_progress['vulnerabilities_found'] = len(self.findings)
                
                self.scan_progress['completed_modules'] += 1
            
            except Exception as e:
                logger.error(f"Attack module '{module_name}' failed: {e}")
                continue

    def _run_defense_analysis(self, target_url: str):
        """Run defense-mode analysis"""
        logger.info("Running defense analysis")
        
        from attack_modules.security_headers import check_security_headers
        from attack_modules.ssl_tls import analyze_ssl_tls
        from attack_modules.aws_scanner import scan_aws_misconfigurations
        
        defense_modules = [
            ('Security Headers Analysis', check_security_headers),
            ('SSL/TLS Configuration', analyze_ssl_tls),
        ]
        
        # Add AWS recommendations for AWS-hosted sites
        parsed_url = urlparse(target_url)
        if 'amazonaws.com' in parsed_url.netloc or 'cloudfront.net' in parsed_url.netloc:
            defense_modules.append(('AWS Security Review', scan_aws_misconfigurations))
        
        self.scan_progress['total_modules'] = len(defense_modules)
        
        for module_name, analyze_func in defense_modules:
            self.scan_progress['current_module'] = module_name
            logger.info(f"Running: {module_name}")
            
            try:
                results = analyze_func(
                    target_url=target_url,
                    session=self.session,
                    forms=self.forms,
                    crawled_urls=list(self.crawled_urls),
                    intensity='passive'  # Always passive for defense mode
                )
                
                if results:
                    self.findings.extend(results)
                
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
            'progress_percentage': round(progress_percentage, 1),
            'current_module': self.scan_progress['current_module'],
            'completed_modules': completed,
            'total_modules': total,
            'requests_sent': self.scan_progress['requests_sent'],
            'vulnerabilities_found': self.scan_progress['vulnerabilities_found']
        }
