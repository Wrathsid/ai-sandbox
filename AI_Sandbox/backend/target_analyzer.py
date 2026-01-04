"""
Target Analyzer Module
Detects target type (static vs dynamic) and platform characteristics
"""

import logging
from typing import Dict
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def detect_target_type(target_url: str, session) -> Dict:
    """
    Detect if target is static or dynamic with confidence scoring

    Args:
        target_url: The target URL to analyze
        session: Requests session object

    Returns:
        {
            'type': 'static' | 'dynamic',
            'platform': 's3' | 'cloudfront' | 'cdn' | 'backend' | 'unknown',
            'confidence': 'high' | 'medium' | 'low',
            'indicators': [...],
            'recommended_modules': [...]
        }
    """
    indicators = []
    confidence = "low"
    platform = "unknown"
    target_type = "dynamic"  # Default assumption

    parsed_url = urlparse(target_url)
    hostname = parsed_url.netloc.lower()

    # HIGH CONFIDENCE: URL pattern analysis
    if "s3-website" in hostname or "s3.amazonaws.com" in hostname:
        target_type = "static"
        platform = "s3"
        confidence = "high"
        indicators.append("S3 static website hosting URL pattern detected")

    elif ".cloudfront.net" in hostname:
        target_type = "static"  # Likely static, but could be dynamic
        platform = "cloudfront"
        confidence = "medium"  # CloudFront can serve dynamic content
        indicators.append("CloudFront CDN detected")

    elif any(cdn in hostname for cdn in ["cdn.", "cloudflare", "fastly", "akamai"]):
        target_type = "static"
        platform = "cdn"
        confidence = "medium"
        indicators.append("CDN hosting detected")

    # Response-based detection (if URL patterns didn't give high confidence)
    if confidence != "high":
        try:
            response = session.get(target_url, timeout=10, verify=False)
            headers = response.headers

            # Check Server header
            server_header = headers.get("Server", "").lower()

            if "amazons3" in server_header or "s3" in server_header:
                target_type = "static"
                platform = "s3"
                confidence = "high"
                indicators.append(f'S3 server header: {headers.get("Server")}')

            elif "cloudfront" in server_header:
                indicators.append(f'CloudFront server: {headers.get("Server")}')
                # Keep medium confidence

            # DYNAMIC INDICATORS (high confidence)
            dynamic_indicators = []

            if "Set-Cookie" in headers:
                dynamic_indicators.append("Set-Cookie header (session management)")

            if "X-Powered-By" in headers:
                dynamic_indicators.append(
                    f'X-Powered-By: {headers.get("X-Powered-By")}'
                )

            if any(
                header in headers
                for header in ["X-AspNet-Version", "X-AspNetMvc-Version"]
            ):
                dynamic_indicators.append("ASP.NET framework detected")

            if "PHP" in headers.get("X-Powered-By", ""):
                dynamic_indicators.append("PHP backend detected")

            # If we have strong dynamic indicators, override
            if len(dynamic_indicators) >= 2:
                target_type = "dynamic"
                platform = "backend"
                confidence = "high"
                indicators.extend(dynamic_indicators)
            elif len(dynamic_indicators) == 1:
                target_type = "dynamic"
                platform = "backend"
                confidence = "medium"
                indicators.extend(dynamic_indicators)

            # Check content characteristics
            try:
                content_type = headers.get("Content-Type", "")
                if "text/html" in content_type:
                    # Parse HTML for dynamic indicators
                    from bs4 import BeautifulSoup

                    soup = BeautifulSoup(response.text, "html.parser")

                    # Check for forms (strong dynamic indicator)
                    forms = soup.find_all("form")
                    if forms:
                        target_type = "dynamic"
                        confidence = "high" if len(forms) > 1 else "medium"
                        indicators.append(
                            f"{len(forms)} form(s) detected (dynamic content)"
                        )

                    # Check for common static site generators
                    if soup.find(
                        "meta",
                        attrs={
                            "name": "generator",
                            "content": lambda x: x
                            and any(
                                gen in x.lower()
                                for gen in ["jekyll", "hugo", "gatsby", "next.js"]
                            ),
                        },
                    ):
                        target_type = "static"
                        confidence = "medium"
                        indicators.append("Static site generator meta tag detected")

            except Exception as e:
                logger.debug(f"Content analysis failed: {e}")

        except Exception as e:
            logger.warning(f"Response-based detection failed: {e}")
            # Fall back to URL-based detection

    # Determine recommended modules based on type
    if target_type == "static":
        recommended_modules = [
            "Security Headers Check",
            "SSL/TLS Analysis",
            "CORS Analysis",
            "S3 Vulnerability Scan",
            "CloudFront Analysis",
            "Certificate Intelligence",
        ]
    else:  # dynamic
        recommended_modules = [
            "Security Headers Check",
            "SSL/TLS Analysis",
            "SQL Injection Test",
            "XSS Detection",
            "CSRF Test",
            "Authentication Bypass",
            "API Security Test",
            "SSRF Detection",
        ]

    result = {
        "type": target_type,
        "platform": platform,
        "confidence": confidence,
        "indicators": indicators,
        "recommended_modules": recommended_modules,
    }

    logger.info(
        f"Target analysis: {target_type.upper()} site "
        f"(platform: {platform}, confidence: {confidence})"
    )
    logger.debug(f"Indicators: {', '.join(indicators)}")

    return result
