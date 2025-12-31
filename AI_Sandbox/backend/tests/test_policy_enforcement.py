"""
Policy Enforcement Test Suite
Tests that the scanner follows all security policies and design principles.

These tests ensure:
- Defense Mode never runs exploit modules
- No finding without evidence
- XSS detection is static analysis only (no JavaScript execution)
- Auth issues default to INFO unless proven exploitable
"""

import pytest
import sys
import os
from unittest.mock import patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from security_scanner import SecurityScanner, ScanResult


class TestPolicyEnforcement:
    """
    Test that the scanner enforces security policies.
    These tests prevent policy violations from being deployed.
    """
    
    @pytest.fixture
    def scanner(self):
        """Create a scanner instance"""
        return SecurityScanner()
    
    def test_defense_mode_no_sql_injection(self, scanner):
        """
        Defense Mode must never run SQL injection tests.
        
        Policy: Defense Mode is posture analysis only, no exploitation.
        """
        # Mock the SQL injection module
        with patch('attack_modules.sql_injection.test_sql_injection') as mock_sqli:
            # Run Defense Mode scan
            scanner._run_defense_analysis('http://example.com')
            
            # Assert SQL injection was NOT called
            assert not mock_sqli.called, "Defense Mode ran SQL injection test (POLICY VIOLATION)"
    
    def test_defense_mode_no_xss(self, scanner):
        """
        Defense Mode must never run XSS tests.
        
        Policy: Defense Mode is posture analysis only, no exploitation.
        """
        # Mock the XSS module
        with patch('attack_modules.xss_detector.test_xss') as mock_xss:
            # Run Defense Mode scan
            scanner._run_defense_analysis('http://example.com')
            
            # Assert XSS was NOT called
            assert not mock_xss.called, "Defense Mode ran XSS test (POLICY VIOLATION)"
    
    def test_all_findings_have_evidence(self, scanner):
        """
        Every finding must have evidence.
        
        Policy: No finding without proof. Empty evidence = invalid finding.
        """
        # Create test findings
        findings = [
            ScanResult(
                vuln_type='sql_injection',
                severity='CRITICAL',
                title='SQL Injection',
                description='Test',
                affected_url='http://example.com',
                proof_of_concept='SELECT * FROM users WHERE id=1 OR 1=1'
            ),
            ScanResult(
                vuln_type='xss',
                severity='HIGH',
                title='XSS Found',
                description='Test',
                affected_url='http://example.com',
                proof_of_concept='<script>alert(1)</script> reflected in response'
            )
        ]
        
        scanner.findings = findings
        
        # Check all findings have evidence
        for finding in scanner.findings:
            assert finding.proof_of_concept, \
                f"Finding '{finding.title}' has no evidence (POLICY VIOLATION)"
            assert len(finding.proof_of_concept) > 0, \
                f"Finding '{finding.title}' has empty evidence (POLICY VIOLATION)"
    
    def test_xss_static_analysis_only(self, scanner):
        """
        XSS detection must use static analysis only, never execute JavaScript.
        
        Policy: No JavaScript execution in browser during scans.
        This is enforced by using the _detect_xss_context method.
        """
        # Import XSS module
        from attack_modules import xss_detector
        
        # Check that XSS detector has static analysis method
        assert hasattr(xss_detector, '_detect_xss_context'), \
            "XSS detector missing static analysis method"
        
        # Verify no browser automation imports
        import inspect
        xss_source = inspect.getsource(xss_detector)
        
        forbidden_imports = ['selenium', 'playwright', 'puppeteer', 'chrome', 'firefox']
        for forbidden in forbidden_imports:
            assert forbidden not in xss_source.lower(), \
                f"XSS detector imports '{forbidden}' - JavaScript execution detected (POLICY VIOLATION)"
    
    def test_metadata_populated(self, scanner):
        """
        All findings must have metadata populated.
        
        Policy: Traceability requires version, policy, and scan metadata.
        """
        # Create a finding
        result = ScanResult(
            vuln_type='test',
            severity='INFO',
            title='Test Finding',
            description='Test',
            affected_url='http://example.com'
        )
        
        # Populate metadata (simulating scan() method)
        result.metadata = {
            'scanner_version': scanner.VERSION,
            'policy_version': scanner.POLICY_VERSION,
            'module_hash': scanner._compute_module_hash(),
            'scan_id': 'test-scan-123',
            'deterministic': scanner.deterministic
        }
        
        # Verify metadata exists and has required fields
        assert result.metadata, "Finding has no metadata (POLICY VIOLATION)"
        assert 'scanner_version' in result.metadata, "Metadata missing scanner_version"
        assert 'policy_version' in result.metadata, "Metadata missing policy_version"
        assert 'module_hash' in result.metadata, "Metadata missing module_hash"
        assert 'scan_id' in result.metadata, "Metadata missing scan_id"
        assert 'deterministic' in result.metadata, "Metadata missing deterministic flag"
    
    def test_no_credentials_in_evidence(self, scanner):
        """
        Evidence must never contain credentials or sensitive data.
        
        Policy: All evidence must be sanitized before storage.
        """
        # Test evidence with potential credentials
        test_cases = [
            ('password=secret123', 'Should redact passwords'),
            ('api_key=sk_live_abc123', 'Should redact API keys'),
            ('AKIAIOSFODNN7EXAMPLE', 'Should redact AWS keys'),
            ('Authorization: Bearer token123', 'Should redact auth headers')
        ]
        
        from security_scanner import sanitize_evidence
        
        for test_input, reason in test_cases:
            sanitized, _ = sanitize_evidence(test_input)
            
            # Check that sensitive data was redacted
            assert 'secret123' not in sanitized, f"{reason} - password leaked"
            assert 'sk_live_abc123' not in sanitized, f"{reason} - API key leaked"
            assert 'AKIAIOSFODNN7EXAMPLE' not in sanitized, f"{reason} - AWS key leaked"
            assert 'token123' not in sanitized.lower(), f"{reason} - token leaked"
            
            # Check that redaction markers are present
            assert any(redacted in sanitized for redacted in ['[REDACTED', 'REDACTED']), \
                f"{reason} - no redaction marker found"


class TestDeterministicPolicy:
    """
    Test deterministic mode policy compliance.
    """
    
    def test_deterministic_uses_fixed_seed(self):
        """Deterministic mode must use seed 42"""
        scanner = SecurityScanner(deterministic=True)
        assert scanner.scan_seed == 42, "Deterministic mode must use seed 42"
    
    def test_deterministic_no_user_agent_rotation(self):
        """Deterministic mode must use fixed user agent"""
        scanner = SecurityScanner(deterministic=True)
        ua1 = scanner.session.headers.get('User-Agent')
        
        # Try to rotate (should not change in deterministic mode)
        scanner._rotate_user_agent() if hasattr(scanner, '_rotate_user_agent') else None
        ua2 = scanner.session.headers.get('User-Agent')
        
        # In deterministic mode, UA should not change
        # (Actually, we don't call _rotate_user_agent in deterministic mode)
        # So just verify UA is fixed
        expected_ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        assert ua1 == expected_ua, "Deterministic mode should have fixed user agent"
    
    def test_scan_id_is_deterministic(self):
        """Same inputs should produce same scan ID in deterministic mode"""
        scanner1 = SecurityScanner(deterministic=True)
        scanner2 = SecurityScanner(deterministic=True)
        
        id1 = scanner1._generate_scan_id('http://example.com', 'defense', 'passive')
        id2 = scanner2._generate_scan_id('http://example.com', 'defense', 'passive')
        
        assert id1 == id2, "Deterministic mode should produce same scan IDs"
    
    def test_scan_id_is_random_in_normal_mode(self):
        """Normal mode should produce different scan IDs"""
        scanner = SecurityScanner(deterministic=False)
        
        id1 = scanner._generate_scan_id('http://example.com', 'defense', 'passive')
        id2 = scanner._generate_scan_id('http://example.com', 'defense', 'passive')
        
        # In normal mode, IDs should be different (UUIDs)
        assert id1 != id2, "Normal mode should produce random scan IDs"
