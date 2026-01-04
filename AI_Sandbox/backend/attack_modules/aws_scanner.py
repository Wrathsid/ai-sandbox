"""
AWS Security Scanner Module
Checks for AWS-specific security misconfigurations
"""

import logging

from typing import List
from security_scanner import ScanResult
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def scan_aws_misconfigurations(
    target_url: str, session, forms: List, crawled_urls: List[str], intensity: str
) -> List[ScanResult]:
    """
    Scan for AWS-specific security issues
    """
    findings = []

    logger.info("Scanning for AWS misconfigurations")

    parsed = urlparse(target_url)
    hostname = parsed.netloc

    # Check if it's an AWS service
    aws_services = {
        "s3.amazonaws.com": "S3",
        "s3-website": "S3 Static Website",
        "cloudfront.net": "CloudFront",
        "elasticbeanstalk.com": "Elastic Beanstalk",
        "elb.amazonaws.com": "Elastic Load Balancer",
        "execute-api": "API Gateway",
    }

    detected_service = None
    for pattern, service_name in aws_services.items():
        if pattern in hostname:
            detected_service = service_name
            break

    if not detected_service:
        return findings

    # S3 Bucket specific checks
    if "S3" in detected_service:
        findings.extend(_check_s3_bucket(target_url, session, hostname))

    # CloudFront specific checks
    if "cloudfront.net" in hostname:
        findings.extend(_check_cloudfront(target_url, session))

    # API Gateway specific checks
    if "execute-api" in hostname:
        findings.extend(_check_api_gateway(target_url, session))

    # General AWS checks
    findings.extend(_check_aws_general(target_url, session))

    return findings


def _check_s3_bucket(url: str, session, hostname: str) -> List[ScanResult]:
    """Check S3 bucket for public access and misconfigurations"""
    findings = []

    try:
        # Extract bucket name
        bucket_name = None
        if ".s3.amazonaws.com" in hostname:
            bucket_name = hostname.split(".s3.amazonaws.com")[0]
        elif ".s3-website" in hostname:
            bucket_name = hostname.split(".s3-website")[0]

        if not bucket_name:
            return findings

        # Check if bucket allows listing
        list_url = f"https://{bucket_name}.s3.amazonaws.com/"
        try:
            response = session.get(list_url, timeout=10, verify=False)
            if response.status_code == 200 and "<?xml" in response.text:
                findings.append(
                    ScanResult(
                        vuln_type="AWS S3 Misconfiguration",
                        severity="CRITICAL",
                        title="Publicly Accessible S3 Bucket",
                        description=(
                            f'The S3 bucket "{bucket_name}" is publicly listable. '
                            f"Anyone can enumerate and potentially access files."
                        ),
                        affected_url=list_url,
                        proof_of_concept=(
                            f"GET {list_url}\n\nStatus: 200 OK\n\nBucket contents "
                            f"are publicly accessible."
                        ),
                        remediation=(
                            "Configure bucket policy to block public access. "
                            'Enable "Block all public access" setting in S3 '
                            "console. Use CloudFront with Origin Access Identity "
                            "for public content."
                        ),
                        cvss_score=9.1,
                        cwe_id="CWE-668",
                    )
                )
        except BaseException:
            pass

        # Check for versioning
        # Note: This would require AWS API access, so we'll add as a
        # recommendation
        findings.append(
            ScanResult(
                vuln_type="AWS S3 Best Practice",
                severity="INFO",
                title="Verify S3 Bucket Versioning",
                description=(
                    "Ensure S3 bucket versioning is enabled for " "data recovery."
                ),
                affected_url=url,
                proof_of_concept="",
                remediation=(
                    "Enable versioning in S3 bucket settings. "
                    "Enable MFA Delete for additional protection."
                ),
                cvss_score=0.0,
                cwe_id="CWE-665",
            )
        )

    except Exception as e:
        logger.debug(f"Error checking S3 bucket: {e}")

    return findings


def _check_cloudfront(url: str, session) -> List[ScanResult]:
    """Check CloudFront distribution security"""
    findings = []

    try:
        response = session.get(url, timeout=10, verify=False)

        # Check if HTTPS is enforced
        if response.url.startswith("http://"):
            findings.append(
                ScanResult(
                    vuln_type="AWS CloudFront Misconfiguration",
                    severity="HIGH",
                    title="CloudFront Not Enforcing HTTPS",
                    description=("CloudFront distribution allows HTTP connections."),
                    affected_url=url,
                    proof_of_concept=(
                        "HTTP request succeeded without redirect to HTTPS."
                    ),
                    remediation=(
                        "Configure CloudFront to redirect HTTP to HTTPS or "
                        "use HTTPS only."
                    ),
                    cvss_score=7.4,
                    cwe_id="CWE-319",
                )
            )

        # Check for custom SSL certificate
        if "cloudfront.net" in urlparse(url).netloc:
            findings.append(
                ScanResult(
                    vuln_type="AWS CloudFront Best Practice",
                    severity="INFO",
                    title="Consider Using Custom Domain",
                    description=(
                        "Using default CloudFront domain. Consider using a "
                        "custom domain with ACM certificate."
                    ),
                    affected_url=url,
                    proof_of_concept="",
                    remediation=(
                        "Set up a custom domain with AWS Certificate Manager "
                        "(ACM) for professional appearance and branding."
                    ),
                    cvss_score=0.0,
                    cwe_id="CWE-1008",
                )
            )

    except Exception as e:
        logger.debug(f"Error checking CloudFront: {e}")

    return findings


def _check_api_gateway(url: str, session) -> List[ScanResult]:
    """Check API Gateway security"""
    findings = []

    try:
        response = session.get(url, timeout=10, verify=False)

        # Check for authentication
        if response.status_code == 200:
            findings.append(
                ScanResult(
                    vuln_type="AWS API Gateway Security",
                    severity="MEDIUM",
                    title="Potentially Unauthenticated API Endpoint",
                    description=(
                        "API endpoint returned data without authentication. "
                        "Verify authorization is properly configured."
                    ),
                    affected_url=url,
                    proof_of_concept=(
                        f"GET {url} returned 200 OK without credentials."
                    ),
                    remediation=(
                        "Implement API Gateway authorization using Lambda "
                        "authorizers, Cognito User Pools, or IAM "
                        "authentication."
                    ),
                    cvss_score=6.5,
                    cwe_id="CWE-306",
                )
            )

    except Exception as e:
        logger.debug(f"Error checking API Gateway: {e}")

    return findings


def _check_aws_general(url: str, session) -> List[ScanResult]:
    """General AWS security best practices"""
    findings = []

    # Check response headers for AWS-specific security
    try:
        response = session.get(url, timeout=10, verify=False)
        headers = response.headers

        # Check for WAF
        if "x-amz-cf-id" in headers:
            # CloudFront is being used
            findings.append(
                ScanResult(
                    vuln_type="AWS Security Best Practice",
                    severity="INFO",
                    title="Consider AWS WAF",
                    description=(
                        "Consider implementing AWS WAF for " "CloudFront ",
                        "distribution to protect against common web " "exploits.",
                    ),
                    affected_url=url,
                    proof_of_concept="",
                    remediation=(
                        "Enable AWS WAF with managed rule groups for "
                        "OWASP Top 10 protection."
                    ),
                    cvss_score=0.0,
                    cwe_id="CWE-693",
                )
            )

    except Exception as e:
        logger.debug(f"Error in general AWS check: {e}")

    return findings
