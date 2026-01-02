"""
Security Headers Analysis Module
Checks for missing or misconfigured security headers
"""

import logging
from typing import List
from security_scanner import ScanResult

logger = logging.getLogger(__name__)


# Security headers and their recommended configurations
SECURITY_HEADERS = {'Content-Security-Policy': {'severity': 'MEDIUM',
                                                'description': (
                                                    'Content Security Policy '
                                                    'helps prevent XSS '
                                                    'attacks'),
                                                'recommendation': (
                                                    "default-src 'self'; "
                                                    "script-src 'self'; "
                                                    "object-src 'none';"
                                                )},
                    'X-Frame-Options': {'severity': 'MEDIUM',
                                        'description': ('Protects against '
                                                        'clickjacking '
                                                        'attacks'),
                                        'recommendation': ('SAMEORIGIN or '
                                                           'DENY')},
                    'X-Content-Type-Options': {'severity': 'LOW',
                                               'description': ('Prevents '
                                                               'MIME type '
                                                               'sniffing'),
                                               'recommendation': 'nosniff'},
                    'Strict-Transport-Security': {'severity': 'HIGH',
                                                  'description': (
                                                      'Enforces HTTPS '
                                                      'connections'),
                                                  'recommendation': (
                                                      'max-age=31536000; '
                                                      'includeSubDomains'
                                                  )},
                    'X-XSS-Protection': {'severity': 'LOW',
                                         'description': ('Enables XSS '
                                                         'filtering in older '
                                                         'browsers'),
                                         'recommendation': '1; mode=block'},
                    'Referrer-Policy': {'severity': 'LOW',
                                        'description': (
                                            'Controls referrer information'),
                                        'recommendation': (
                                            'strict-origin-when-'
                                            'cross-origin')},
                    'Permissions-Policy': {'severity': 'LOW',
                                           'description': (
                                               'Controls which browser '
                                               'features can be used'),
                                           'recommendation': (
                                               'geolocation=(), '
                                               'microphone=(), '
                                               'camera=()')}}


def _detect_infrastructure(url: str) -> dict:
    """
    Detect infrastructure type from URL patterns

    Returns:
        dict: {'type': 'aws_alb'|'aws_cloudfront'|'other', 'detected': bool}
    """
    url_lower = url.lower()

    # AWS Detection patterns
    if ('.elb.amazonaws.com' in url_lower or
            'elasticloadbalancing' in url_lower):
        return {'type': 'aws_alb', 'detected': True,
                'service': 'Application Load Balancer'}
    elif '.cloudfront.net' in url_lower:
        return {
            'type': 'aws_cloudfront',
            'detected': True,
            'service': 'CloudFront'}
    elif 's3.amazonaws.com' in url_lower or 's3-website' in url_lower:
        return {
            'type': 'aws_s3',
            'detected': True,
            'service': 'S3 Static Website'}
    elif '.amazonaws.com' in url_lower:
        return {
            'type': 'aws_other',
            'detected': True,
            'service': 'AWS Service'}

    return {'type': 'other', 'detected': False, 'service': 'Unknown'}


def _generate_aws_remediation(
        header_name: str,
        recommendation: str,
        target_url: str) -> str:
    """
    Generate AWS-specific remediation steps with detailed implementation
    guidance

    Args:
        header_name: Name of the security header
        recommendation: Recommended header value
        target_url: The target URL being scanned

    Returns:
        str: Detailed multi-step remediation guidance
    """
    infra = _detect_infrastructure(target_url)

    if not infra['detected']:
        # Generic remediation for non-AWS targets
        return (
            f"Add the following header to your web server configuration:\n"
            f"{header_name}: {recommendation}"
        )

    # AWS-Specific Remediation
    remediation_parts = []

    # Header
    remediation_parts.append(f"AWS Infrastructure Detected: {infra['service']}")
    remediation_parts.append("")
    remediation_parts.append(
        "⚠️ Important: AWS Load Balancers cannot add custom response headers "
        "directly."
    )
    remediation_parts.append(
        "You must configure headers at your backend application or use "
        "CloudFront."
    )
    remediation_parts.append("")

    # Option 1: Backend Configuration
    remediation_parts.append(
        "═══ OPTION 1: Configure at Backend (Recommended) ═══")
    remediation_parts.append("")
    remediation_parts.append("A) For Nginx Backend:")
    remediation_parts.append(
        "   Edit: /etc/nginx/nginx.conf or /etc/nginx/sites-available/default")
    remediation_parts.append("   Add inside http or server block:")
    remediation_parts.append(
        f"   add_header {header_name} \"{recommendation}\";")
    remediation_parts.append("   Reload: sudo nginx -s reload")
    remediation_parts.append("")

    remediation_parts.append("B) For Apache Backend:")
    remediation_parts.append(
        "   Edit: /etc/apache2/apache2.conf or .htaccess")
    remediation_parts.append("   Add:")
    remediation_parts.append(
        f"   Header set {header_name} \"{recommendation}\"")
    remediation_parts.append("   Restart: sudo systemctl restart apache2")
    remediation_parts.append("")

    remediation_parts.append("C) For Node.js/Express Backend:")
    remediation_parts.append("   Add middleware:")
    remediation_parts.append("   app.use((req, res, next) => {")
    remediation_parts.append(
        f"     res.setHeader('{header_name}', '{recommendation}');"
    )
    remediation_parts.append("     next();")
    remediation_parts.append("   });")
    remediation_parts.append("")

    # Option 2: CloudFront (if not already using it)
    if infra['type'] != 'aws_cloudfront':
        remediation_parts.append(
            "═══ OPTION 2: Use CloudFront for Header Injection ═══")
        remediation_parts.append("")
        remediation_parts.append(
            "1. Create a CloudFront distribution with your ALB as origin")
        remediation_parts.append(
            "2. Create a Response Headers Policy in CloudFront console:")
        remediation_parts.append(
            "   - Navigate to: CloudFront > Policies > Response headers")
        remediation_parts.append("   - Click 'Create policy'")
        remediation_parts.append(f"   - Add custom header: {header_name}")
        remediation_parts.append(f"   - Value: {recommendation}")
        remediation_parts.append(
            "3. Attach policy to your CloudFront distribution")
        remediation_parts.append(
            "4. Update DNS to point to CloudFront (not ALB)")
        remediation_parts.append("")

    # Option 3: Lambda@Edge
    remediation_parts.append(
        "═══ OPTION 3: Lambda@Edge for Dynamic Headers ═══")
    remediation_parts.append("")
    remediation_parts.append(
        "Create a Lambda@Edge function to modify responses:")
    remediation_parts.append("exports.handler = async (event) => {")
    remediation_parts.append(
        "  const response = event.Records[0].cf.response;")
    remediation_parts.append(
        f"  response.headers['{header_name.lower()}'] = [{{")
    remediation_parts.append(f"    key: '{header_name}',")
    remediation_parts.append(f"    value: '{recommendation}'")
    remediation_parts.append("  }];")
    remediation_parts.append("  return response;")
    remediation_parts.append("};")
    remediation_parts.append("")

    # Testing & Verification
    remediation_parts.append("═══ TESTING & VERIFICATION ═══")
    remediation_parts.append("")
    remediation_parts.append("1. Test locally (if using backend config):")
    remediation_parts.append("   curl -I http://localhost (check for header)")
    remediation_parts.append("")
    remediation_parts.append("2. Test production:")
    remediation_parts.append(f"   curl -I {target_url}")
    remediation_parts.append(f"   Look for: {header_name}")
    remediation_parts.append("")
    remediation_parts.append("3. Verify with browser DevTools:")
    remediation_parts.append("   - Open Network tab")
    remediation_parts.append("   - Reload page")
    remediation_parts.append("   - Check Response Headers")
    remediation_parts.append("")
    remediation_parts.append(
        "4. Re-scan with this security scanner to confirm fix")

    return "\n".join(remediation_parts)


def check_security_headers(
    target_url: str,
    session,
    forms: List,
    crawled_urls: List[str],
    intensity: str
) -> List[ScanResult]:
    """
    Check for missing or misconfigured security headers
    EXECUTION-BASED INTENSITY: Different headers checked per intensity
    """
    findings = []

    logger.info(f"Checking security headers (intensity: {intensity})")

    try:
        response = session.get(target_url, timeout=10, verify=False)
        headers = response.headers

        # EXECUTION GATING: Select headers to check based on intensity
        if intensity == 'passive':
            # LOW: Only critical headers (1-2 checks)
            headers_to_check = {
                'Strict-Transport-Security': SECURITY_HEADERS['Strict-Transport-Security']
            }
            logger.info("Passive: Checking 1 critical header (HSTS)")
            
        elif intensity == 'active':
            # MEDIUM: Standard security headers (3-4 checks)
            headers_to_check = {
                'Strict-Transport-Security': SECURITY_HEADERS['Strict-Transport-Security'],
                'Content-Security-Policy': SECURITY_HEADERS['Content-Security-Policy'],
                'X-Frame-Options': SECURITY_HEADERS['X-Frame-Options'],
                'X-Content-Type-Options': SECURITY_HEADERS['X-Content-Type-Options']
            }
            logger.info("Active: Checking 4 standard security headers")
            
        else:  # aggressive
            # HIGH: All security headers (7 checks)
            headers_to_check = SECURITY_HEADERS
            logger.info("Aggressive: Checking all 7 security headers")

        # Check each selected security header
        for header_name, header_info in headers_to_check.items():
            if header_name not in headers:
                findings.append(
                    ScanResult(
                        vuln_type='Missing Security Header',
                        severity=header_info['severity'],
                        title=f'Missing {header_name} Header',
                        description=(f'{header_info["description"]}. This '
                                     f'header is not set.'),
                        affected_url=target_url,
                        proof_of_concept=(
                            f'Response headers:\n{dict(headers)}\n\n'
                            f'{header_name} header is missing.'
                        ),
                        remediation=_generate_aws_remediation(
                            header_name,
                            header_info['recommendation'],
                            target_url),
                        cvss_score=_get_cvss_for_severity(
                            header_info['severity']),
                        cwe_id='CWE-693',
                        confidence='HIGH',
                        requires_manual_review=False))

        # Check for information disclosure headers (only in aggressive mode)
        if intensity == 'aggressive':
            disclosure_headers = [
                'Server',
                'X-Powered-By',
                'X-AspNet-Version',
                'X-AspNetMvc-Version']
            for header in disclosure_headers:
                if header in headers:
                    # Check if this is AWS ALB server header (cannot be changed)
                    is_aws_alb = (header == 'Server' and 'awselb' in headers[header].lower())
                    
                    remediation_text = (
                        f'**AWS Limitation**: The Server header "awselb/2.0" is automatically '
                        f'set by AWS Application Load Balancer and cannot be removed or modified. '
                        f'This is not actionable.'
                    ) if is_aws_alb else (
                        f'Remove or obfuscate the {header} header to reduce information leakage. '
                        f'Configure your web server or application framework to suppress this header.'
                    )
                    
                    description_text = (
                        f'The {header} header reveals server information: {headers[header]}. '
                        f'Note: This is an AWS ALB default header that cannot be changed.'
                    ) if is_aws_alb else (
                        f'The {header} header reveals server/framework information that could aid attackers.'
                    )
                    
                    findings.append(
                        ScanResult(
                            vuln_type='Information Disclosure',
                            severity='INFO',
                            title=f'Server Information Disclosure: {header}' + (' (AWS Default)' if is_aws_alb else ''),
                            description=description_text,
                            affected_url=target_url,
                            proof_of_concept=f'{header}: {headers[header]}',
                            remediation=remediation_text,
                            cvss_score=0.0,
                            cwe_id='CWE-200',
                            confidence='HIGH',
                            requires_manual_review=False))

        # Check CORS configuration (only in active/aggressive)
        if intensity in ['active', 'aggressive']:
            if 'Access-Control-Allow-Origin' in headers:
                cors_value = headers['Access-Control-Allow-Origin']
                if cors_value == '*':
                    findings.append(
                        ScanResult(
                            vuln_type='CORS Misconfiguration',
                            severity='MEDIUM',
                            title='Overly Permissive CORS Policy',
                            description=('Access-Control-Allow-Origin is set to '
                                         'wildcard (*), allowing any origin.'),
                            affected_url=target_url,
                            proof_of_concept=(
                                f'Access-Control-Allow-Origin: {cors_value}'),
                            remediation=('Restrict CORS to specific trusted '
                                         'origins instead of using wildcard.'),
                            cvss_score=5.3,
                            cwe_id='CWE-942',
                            confidence='HIGH',
                            requires_manual_review=False))

    except Exception as e:
        logger.error(f"Error checking security headers: {e}")

    logger.info(f"Security headers check complete: {len(findings)} findings")
    return findings


def _get_cvss_for_severity(severity: str) -> float:
    """Map severity to CVSS score"""
    severity_map = {
        'CRITICAL': 9.0,
        'HIGH': 7.5,
        'MEDIUM': 5.0,
        'LOW': 3.0,
        'INFO': 0.0
    }
    return severity_map.get(severity, 0.0)
