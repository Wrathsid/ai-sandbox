"""
Security Logging and Monitoring Analysis Module
Tests for OWASP A09:2021 - Security Logging and Monitoring Failures
"""

import logging
from typing import List
from security_scanner import ScanResult

logger = logging.getLogger(__name__)


def analyze_logging(
    target_url: str,
    session,
    forms: List,
    crawled_urls: List[str],
    intensity: str
) -> List[ScanResult]:
    """
    Analyze security logging and monitoring capabilities
    
    Tests:
    - Missing security event logging
    - Log injection vulnerabilities
    - Insufficient monitoring coverage
    """
    findings = []
    
    logger.info("Analyzing security logging and monitoring")
    
    try:
        # Test 1: Check for verbose error messages (indication of poor logging practices)
        try:
            # Trigger errors to see logging behavior
            test_urls = [
                f"{target_url}/nonexistent-page-12345",
                f"{target_url}/../../../",
                f"{target_url}?id='OR'1'='1",
            ]
            
            for test_url in test_urls[:2]:
                try:
                    response = session.get(test_url, timeout=10, verify=False)
                    
                    # Check for sensitive information disclosure in errors
                    error_indicators = [
                        'stack trace',
                        'traceback',
                        'exception',
                        'sql error',
                        'database error',
                        'line ',
                        'file ',
                        'Warning:',
                        'Notice:',
                        'Fatal error:',
                    ]
                    
                    if any(indicator.lower() in response.text.lower() for indicator in error_indicators):
                        # Also check if actual paths or code are exposed
                        if any(path in response.text.lower() for path in ['/var/', '/usr/', '/home/', 'c:\\', 'c:/']):
                            findings.append(ScanResult(
                                vuln_type='Security Logging',
                                severity='MEDIUM',
                                title='Excessive Error Information Disclosure',
                                description='The application exposes detailed error information including file paths and stack traces. This indicates poor error handling and potential logging issues.',
                                affected_url=test_url,
                                proof_of_concept=f'Error page exposes system paths and internal application structure',
                                remediation='''1. Implement custom error pages that don't expose technical details
2. Log detailed errors server-side, show generic messages to users
3. Disable debug mode in production
4. Configure proper error handling middleware
5. Set up centralized logging with appropriate detail levels''',
                                cvss_score=5.3,
                                cwe_id='CWE-209'
                            ))
                            break
                except:
                    continue
        except:
            pass
        
        # Test 2: Log Injection Vulnerability
        if intensity in ['active', 'aggressive']:
            log_injection_payloads = [
                'test\n[CRITICAL] Fake alert',
                'user\r\nADMIN logged in',
                'test%0a[ERROR] Injected Log Entry',
            ]
            
            # Test URL parameters for log injection
            for payload in log_injection_payloads[:1 if intensity == 'active' else 2]:
                try:
                    test_url = f"{target_url}?user={payload}"
                    response = session.get(test_url, timeout=5, verify=False)
                    
                    # If the payload is reflected back (especially in logs), it's vulnerable
                    if payload.replace('%0a', '\n').replace('\n', '') in response.text:
                        findings.append(ScanResult(
                            vuln_type='Security Logging',
                            severity='MEDIUM',
                            title='Log Injection Vulnerability',
                            description='The application may be vulnerable to log injection, allowing attackers to forge log entries or hide malicious activities.',
                            affected_url=test_url,
                            proof_of_concept=f'Payload: {payload}\nPayload reflected in response, likely logged without sanitization',
                            remediation='''1. Sanitize all user input before logging
2. Encode newlines and special characters
3. Use structured logging (JSON format)
4. Implement log validation and integrity checks
5. Monitor logs for injection attempts''',
                            cvss_score=5.0,
                            cwe_id='CWE-117'
                        ))
                        break
                except:
                    continue
        
        # Test 3: Check for common monitoring/logging endpoints
        monitoring_endpoints = [
            '/healthcheck',
            '/health',
            '/status',
            '/metrics',
            '/actuator',
            '/actuator/health',
        ]
        
        accessible_endpoints = []
        for endpoint in monitoring_endpoints[:3 if intensity == 'passive' else 6]:
            try:
                test_url = f"{target_url}{endpoint}"
                response = session.get(test_url, timeout=5, verify=False)
                
                if response.status_code == 200:
                    accessible_endpoints.append(endpoint)
            except:
                continue
        
        # If monitoring endpoints are publicly accessible without auth
        if len(accessible_endpoints) > 0:
            findings.append(ScanResult(
                vuln_type='Security Logging',
                severity='LOW',
                title='Publicly Accessible Monitoring Endpoints',
                description=f'Application monitoring/health endpoints are publicly accessible: {", ".join(accessible_endpoints)}. While not directly exploitable, this provides reconnaissance information to attackers.',
                affected_url=f"{target_url}{accessible_endpoints[0]}",
                proof_of_concept=f'Accessible endpoints: {", ".join(accessible_endpoints)}',
                remediation='''1. Restrict access to monitoring endpoints using authentication
2. Use IP whitelisting for administrative interfaces
3. Implement rate limiting on status endpoints
4. Minimize information exposed in public health checks
5. Use separate internal monitoring systems''',
                cvss_score=3.0,
                cwe_id='CWE-532'
            ))
    
    except Exception as e:
        logger.error(f"Logging analysis failed: {e}")
    
    return findings
