"""
S3 Bucket Discovery Module
Attempts to discover publicly accessible S3 buckets related to target domain
"""

import requests

from urllib.parse import urlparse
from security_scanner import ScanResult


def discover_s3_buckets(target_url: str, session, **kwargs) -> list:
    """
    Discover S3 buckets using common naming patterns
    """
    findings = []
    parsed = urlparse(target_url)
    domain = parsed.netloc.replace('www.', '')

    # Extract company/org name from domain
    base_name = domain.split('.')[0]

    # Common S3 bucket naming patterns
    patterns = [
        base_name,
        f"{base_name}-backups",
        f"{base_name}-backup",
        f"{base_name}-logs",
        f"{base_name}-assets",
        f"{base_name}-static",
        f"{base_name}-uploads",
        f"{base_name}-files",
        f"{base_name}-images",
        f"{base_name}-public",
        f"{base_name}-private",
        f"{base_name}-dev",
        f"{base_name}-staging",
        f"{base_name}-prod",
        f"{base_name}-production",
        f"dev-{base_name}",
        f"staging-{base_name}",
        f"prod-{base_name}",
        domain.replace('.', '-'),
    ]

    # Check if target domain itself is on S3 (not just any AWS service)
    # S3 URL patterns:
    # - bucket-name.s3.region.amazonaws.com
    # - bucket-name.s3-website-region.amazonaws.com  
    # - s3.region.amazonaws.com/bucket-name
    is_s3 = False
    if ('.s3.' in domain or '.s3-website' in domain or 
            domain.startswith('s3.') or domain.startswith('s3-')):
        is_s3 = True
    
    # Explicitly exclude ALB, ELB, CloudFront, and other AWS services
    if ('.elb.amazonaws.com' in domain or 
            '.cloudfront.net' in domain or
            '.execute-api.' in domain or
            '.lambda-url.' in domain):
        is_s3 = False
    
    if is_s3:
        findings.append(
            ScanResult(
                vuln_type="S3 Bucket Detected",
                severity="INFO",
                title="Target is hosted on AWS S3",
                description=(
                    f"The target domain {domain} appears to be an S3 bucket "
                    f"or CloudFront distribution backed by S3."
                ),
                affected_url=target_url,
                remediation=(
                    "Ensure S3 bucket has proper access controls and is not "
                    "publicly listable."
                ),
                cvss_score=0.0))

    checked_buckets = set()

    for bucket_name in patterns:
        if bucket_name in checked_buckets:
            continue
        checked_buckets.add(bucket_name)

        # Try to access bucket
        s3_url = f"https://{bucket_name}.s3.amazonaws.com"

        try:
            response = session.get(s3_url, timeout=5, allow_redirects=False)

            # Bucket exists and is publicly accessible
            if response.status_code == 200:
                if 'ListBucketResult' in response.text:
                    severity = "CRITICAL"
                    title = f"Public S3 Bucket Found: {bucket_name}"
                    description = (
                        f"S3 bucket '{bucket_name}' is publicly accessible "
                        f"and listable. Anyone can view all files in this "
                        f"bucket."
                    )
                    cvss_score = 9.1
                else:
                    severity = "HIGH"
                    title = f"Public S3 Bucket Found: {bucket_name}"
                    description = (
                        f"S3 bucket '{bucket_name}' exists and responds, "
                        f"though listing may be disabled."
                    )
                    cvss_score = 7.5

                findings.append(
                    ScanResult(
                        vuln_type="Public S3 Bucket",
                        severity=severity,
                        title=title,
                        description=description,
                        affected_url=s3_url,
                        proof_of_concept=f"GET {s3_url}\nHTTP {response.status_code}",
                        remediation=(
                            "Set bucket policy to deny public access. Use "
                            "'Block Public Access' settings in S3 console."
                        ),
                        cvss_score=cvss_score,
                        cwe_id="CWE-639"))

            # Bucket exists but access denied (good security)
            elif response.status_code == 403:
                findings.append(
                    ScanResult(
                        vuln_type="S3 Bucket Discovery",
                        severity="INFO",
                        title=f"S3 Bucket Exists (Protected): {bucket_name}",
                        description=(
                            f"S3 bucket '{bucket_name}' exists but is "
                            f"properly configured to deny public access."
                        ),
                        affected_url=s3_url,
                        proof_of_concept=f"GET {s3_url}\nHTTP 403 Forbidden",
                        remediation=("No action needed - bucket is properly "
                                     "secured."),
                        cvss_score=0.0))

        except requests.exceptions.RequestException:
            # Bucket doesn't exist or network error
            pass

    # Also check for buckets in different regions
    regions = [
        'us-east-1',
        'us-west-2',
        'eu-west-1',
        'ap-southeast-1',
        'ap-south-1']
    for region in regions:
        bucket_name = f"{base_name}-{region}"
        if bucket_name in checked_buckets:
            continue

        try:
            s3_url = f"https://{bucket_name}.s3.{region}.amazonaws.com"
            response = session.get(s3_url, timeout=3, allow_redirects=False)

            if response.status_code in [200, 403]:
                findings.append(
                    ScanResult(
                        vuln_type="S3 Bucket Discovery",
                        severity=("INFO" if response.status_code == 403
                                  else "HIGH"),
                        title=f"S3 Bucket Found in {region}: {bucket_name}",
                        description=(f"S3 bucket '{bucket_name}' exists in "
                                     f"region {region}."),
                        affected_url=s3_url,
                        remediation="Review bucket permissions and content.",
                        cvss_score=(7.5 if response.status_code == 200
                                    else 0.0)))
        except BaseException:
            pass

    return findings
