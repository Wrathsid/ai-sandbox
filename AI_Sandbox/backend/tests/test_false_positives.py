"""
False-Positive Regression Test Suite
Tests that the scanner doesn't flag hardened production sites as vulnerable.

This prevents regression where the scanner starts generating false positives
after code changes. Tests run before deployment.
"""

import pytest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from security_scanner import SecurityScanner


class TestFalsePositives:
    """
    Test that the scanner doesn't generate false positives on hardened sites.
    Each test targets a well-known production site with strong security.
    """
    
    @pytest.fixture
    def scanner(self):
        """Create a deterministic scanner for reproducible tests"""
        return SecurityScanner(deterministic=True)
    
    def test_hardened_site_no_vulns(self, scanner):
        """
        GitHub (hardened production site) should show 0 VULNERABILITY findings.
        
        GitHub has:
        - Strong HSTS
        - Valid TLS 1.3
        - Content Security Policy
        - X-Frame-Options
        - All standard security headers
        
        Any VULNERABILITY finding here is a FALSE POSITIVE.
        INFO or MISCONFIGURATION findings are acceptable.
        """
        results = scanner.scan(
            target_url="https://github.com",
            mode="attack",
            intensity="active"
        )
        
        vulnerabilities = [
            f for f in results.get('findings', [])
            if f.get('severity') == "VULNERABILITY"
        ]
        
        assert len(vulnerabilities) == 0, \
            f"Hardened site flagged as vulnerable. False positives: {[v['title'] for v in vulnerabilities]}"
    
    def test_csp_strict_no_xss(self, scanner):
        """
        Google (strict CSP) should not report XSS vulnerabilities.
        
        Google has extremely strict CSP that prevents XSS execution.
        Any XSS VULNERABILITY finding here is a FALSE POSITIVE.
        
        INFO findings about CSP configuration are acceptable.
        """
        results = scanner.scan(
            target_url="https://google.com",
            mode="attack",
            intensity="active"
        )
        
        xss_findings = [
            f for f in results.get('findings', [])
            if "XSS" in f.get('title', '').upper() or "CROSS-SITE SCRIPTING" in f.get('title', '').upper()
        ]
        
        xss_vulns = [
            f for f in xss_findings
            if f.get('severity') in ["CRITICAL", "HIGH", "VULNERABILITY"]
        ]
        
        assert len(xss_vulns) == 0, \
            f"CSP-protected site flagged for XSS. False positives: {[v['title'] for v in xss_vulns]}"
    
    def test_https_only_no_tls_issues(self, scanner):
        """
        AWS (modern TLS 1.3) should not report TLS vulnerabilities.
        
        AWS uses TLS 1.3 with strong ciphers and HSTS.
        Any CRITICAL/HIGH TLS finding here is a FALSE POSITIVE.
        
        INFO findings about missing older TLS versions are acceptable.
        """
        results = scanner.scan(
            target_url="https://aws.amazon.com",
            mode="attack",
            intensity="active"
        )
        
        tls_findings = [
            f for f in results.get('findings', [])
            if "TLS" in f.get('title', '').upper() or "SSL" in f.get('title', '').upper()
        ]
        
        tls_vulns = [
            f for f in tls_findings
            if f.get('severity') in ["CRITICAL", "HIGH"]
        ]
        
        assert len(tls_vulns) == 0, \
            f"Modern TLS flagged as vulnerable. False positives: {[v['title'] for v in tls_vulns]}"


class TestReproducibility:
    """
    Test that deterministic mode produces identical results.
    Critical for academic reproducibility and audit purposes.
    """
    
    def test_same_scan_twice_identical(self):
        """
        Running the same scan twice should produce identical JSON output.
        """
        scanner1 = SecurityScanner(deterministic=True)
        scanner2 = SecurityScanner(deterministic=True)
        
        results1 = scanner1.scan(
            target_url="http://example.com",
            mode="defense",
            intensity="passive"
        )
        
        results2 = scanner2.scan(
            target_url="http://example.com",
            mode="defense",
            intensity="passive"
        )
        
        # Compare finding counts
        assert len(results1.get('findings', [])) == len(results2.get('findings', [])), \
            "Deterministic mode produced different finding counts"
        
        # Compare finding titles (order should be same)
        titles1 = [f.get('title') for f in results1.get('findings', [])]
        titles2 = [f.get('title') for f in results2.get('findings', [])]
        
        assert titles1 == titles2, \
            "Deterministic mode produced different findings or different order"
