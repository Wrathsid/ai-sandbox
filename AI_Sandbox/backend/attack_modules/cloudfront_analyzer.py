"""
CloudFront Analysis Module
Analyzes CloudFront distributions and configurations
"""


import re
from urllib.parse import urlparse
from security_scanner import ScanResult


def analyze_cloudfront(target_url: str, session, **kwargs) -> list:
    """
    Analyze CloudFront distribution configuration
    """
    findings = []
    parsed = urlparse(target_url)
    domain = parsed.netloc

    # Check if target uses CloudFront
    is_cloudfront = False
    cloudfront_headers = []

    try:
        response = session.head(
            target_url,
            timeout=10,
            verify=False,
            allow_redirects=True)

        # Check for CloudFront headers
        cf_indicators = {
            'x-amz-cf-id': 'CloudFront Request ID',
            'x-amz-cf-pop': 'CloudFront Edge Location',
            'x-cache': 'Cache Status',
            'via': 'Proxy Information'
        }

        for header, description in cf_indicators.items():
            if header in response.headers:
                is_cloudfront = True
                cloudfront_headers.append(
                    f"{header}: {response.headers[header]}")

        # Also check via DNS
        if '.cloudfront.net' in domain or 'cloudfront' in str(
                response.headers.get('via', '')):
            is_cloudfront = True

    except BaseException:
        pass

    if is_cloudfront:
        findings.append(
            ScanResult(
                vuln_type="CloudFront Detection",
                severity="INFO",
                title="CloudFront Distribution Detected",
                description=(
                    f"Target is using AWS CloudFront CDN. Headers: {
                    ', '.join(cloudfront_headers)}"
                ),
                affected_url=target_url,
                proof_of_concept="\n".join(cloudfront_headers),
                remediation=(
                    "Ensure CloudFront distribution is properly configured "
                    "with appropriate security settings."
                ),
                cvss_score=0.0))

        # Check for HTTPS enforcement
        try:
            http_response = session.get(
                target_url.replace(
                    'https://',
                    'http://'),
                timeout=5,
                verify=False,
                allow_redirects=False)
            if http_response.status_code != 301 and http_response.status_code != 302:
                findings.append(
                    ScanResult(
                        vuln_type="CloudFront Misconfiguration",
                        severity="MEDIUM",
                        title="CloudFront HTTP Not Redirected to HTTPS",
                        description=(
                            "CloudFront distribution allows HTTP traffic "
                            "without redirecting to HTTPS."
                        ),
                        affected_url=target_url.replace(
                            'https://',
                            'http://'),
                        proof_of_concept=f"HTTP Request: {
                            http_response.status_code}",
                        remediation=(
                            "Configure CloudFront to redirect all HTTP "
                            "traffic to HTTPS."
                        ),
                        cvss_score=5.3,
                        cwe_id="CWE-319"))
        except BaseException:
            pass

        # Check for default CloudFront domain exposure
        try:
            # Try to find CloudFront domain name
            if '.cloudfront.net' in domain:
                findings.append(
                    ScanResult(
                        vuln_type="Information Disclosure",
                        severity="LOW",
                        title="CloudFront Distribution Domain Exposed",
                        description=(
                            f"The CloudFront distribution domain {domain} is "
                            f"directly accessible. This may reveal "
                            f"infrastructure details."
                        ),
                        affected_url=f"https://{domain}",
                        remediation=(
                            "Consider restricting access to custom domain "
                            "only and hiding CloudFront domain."
                        ),
                        cvss_score=3.0))
        except BaseException:
            pass

    # Try to discover CloudFront distribution ID from headers/errors
    try:
        # Make invalid request to trigger error
        invalid_url = target_url + "/.well-known/invalid-cloudfront-test"
        error_response = session.get(invalid_url, timeout=5, verify=False)

        # Look for CloudFront error pages that might reveal distribution ID
        if 'CloudFront' in error_response.text:
            dist_id_match = re.search(
                r'Request ID: ([A-Za-z0-9_-]+)',
                error_response.text)
            if dist_id_match:
                findings.append(
                    ScanResult(
                        vuln_type="Information Disclosure",
                        severity="INFO",
                        title="CloudFront Request ID Exposed",
                        description=(
                            "CloudFront request IDs are visible in error "
                            "responses."
                        ),
                        affected_url=invalid_url,
                        proof_of_concept=f"Request ID: {
                            dist_id_match.group(1)}",
                        remediation=(
                            "This is normal CloudFront behavior. Ensure "
                            "custom error pages are configured."
                        ),
                        cvss_score=0.0))
    except BaseException:
        pass

    return findings
