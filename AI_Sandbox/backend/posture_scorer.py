"""
Defense Posture Scorer
Calculates security posture score (0-100) from Defense Mode findings.

This is PURE AGGREGATION - no new vulnerabilities are detected.
Score is based on presence/absence of defensive controls only.
"""

from typing import List, Dict


def calculate_posture_score(findings: List[Dict]) -> Dict:
    """
    Calculate 0-100 security posture score from Defense Mode findings.

    Args:
        findings: List of finding dictionaries from Defense Mode scan

    Returns:
        Dictionary with score, rating, and breakdown

    Rules:
        - Start at 100, deduct points for missing controls
        - Deductions are predefined (no guesswork)
        - Only applies to Defense Mode findings
        - No new vulnerabilities are created
    """

    # Start with perfect score
    score = 100

    # Predefined deductions (no machine learning, no guessing)
    deduction_log = []

    # Define deduction values
    DEDUCTIONS = {
        "missing_hsts": 15,
        "missing_csp": 10,
        "missing_x_frame_options": 8,
        "missing_x_content_type_options": 5,
        "weak_tls": 12,
        "insecure_cookies": 10,
        "public_s3_bucket": 20,
        "missing_cors_policy": 8,
        "verbose_errors": 5,
        "no_referrer_policy": 5,
    }

    # Analyze findings to determine deductions
    for finding in findings:
        title = finding.get("title", "").upper()
        severity = finding.get("severity", "")

        # Only deduct for INFO and MISCONFIGURATION (not VULNERABILITY)
        # This is a posture score, not a vulnerability count
        if severity not in ["INFO", "MISCONFIGURATION"]:
            continue

        # HSTS Missing
        if "HSTS" in title and "MISSING" in title:
            if "missing_hsts" not in [d["key"] for d in deduction_log]:
                score -= DEDUCTIONS["missing_hsts"]
                deduction_log.append(
                    {
                        "key": "missing_hsts",
                        "points": DEDUCTIONS["missing_hsts"],
                        "reason": "Missing HTTP Strict Transport Security (HSTS)",
                    }
                )

        # CSP Missing
        if "CSP" in title or "CONTENT SECURITY POLICY" in title:
            if "MISSING" in title or "NOT SET" in title:
                if "missing_csp" not in [d["key"] for d in deduction_log]:
                    score -= DEDUCTIONS["missing_csp"]
                    deduction_log.append(
                        {
                            "key": "missing_csp",
                            "points": DEDUCTIONS["missing_csp"],
                            "reason": "Missing Content Security Policy (CSP)",
                        }
                    )

        # X-Frame-Options Missing
        if "X-FRAME-OPTIONS" in title and "MISSING" in title:
            if "missing_x_frame_options" not in [d["key"] for d in deduction_log]:
                score -= DEDUCTIONS["missing_x_frame_options"]
                deduction_log.append(
                    {
                        "key": "missing_x_frame_options",
                        "points": DEDUCTIONS["missing_x_frame_options"],
                        "reason": "Missing X-Frame-Options header",
                    }
                )

        # X-Content-Type-Options Missing
        if "X-CONTENT-TYPE-OPTIONS" in title and "MISSING" in title:
            if "missing_x_content_type_options" not in [
                d["key"] for d in deduction_log
            ]:
                score -= DEDUCTIONS["missing_x_content_type_options"]
                deduction_log.append(
                    {
                        "key": "missing_x_content_type_options",
                        "points": DEDUCTIONS["missing_x_content_type_options"],
                        "reason": "Missing X-Content-Type-Options header",
                    }
                )

        # TLS Issues
        if ("TLS" in title or "SSL" in title) and ("WEAK" in title or "OLD" in title):
            if "weak_tls" not in [d["key"] for d in deduction_log]:
                score -= DEDUCTIONS["weak_tls"]
                deduction_log.append(
                    {
                        "key": "weak_tls",
                        "points": DEDUCTIONS["weak_tls"],
                        "reason": "Weak or outdated TLS configuration",
                    }
                )

        # Insecure Cookies
        if "COOKIE" in title and ("SECURE" in title or "HTTPONLY" in title):
            if "insecure_cookies" not in [d["key"] for d in deduction_log]:
                score -= DEDUCTIONS["insecure_cookies"]
                deduction_log.append(
                    {
                        "key": "insecure_cookies",
                        "points": DEDUCTIONS["insecure_cookies"],
                        "reason": "Cookies missing Secure or HttpOnly flags",
                    }
                )

        # Public S3 Bucket
        if "S3" in title and "PUBLIC" in title:
            if "public_s3_bucket" not in [d["key"] for d in deduction_log]:
                score -= DEDUCTIONS["public_s3_bucket"]
                deduction_log.append(
                    {
                        "key": "public_s3_bucket",
                        "points": DEDUCTIONS["public_s3_bucket"],
                        "reason": "S3 bucket is publicly accessible",
                    }
                )

        # CORS Policy
        if "CORS" in title and ("MISSING" in title or "PERMISSIVE" in title):
            if "missing_cors_policy" not in [d["key"] for d in deduction_log]:
                score -= DEDUCTIONS["missing_cors_policy"]
                deduction_log.append(
                    {
                        "key": "missing_cors_policy",
                        "points": DEDUCTIONS["missing_cors_policy"],
                        "reason": "Missing or overly permissive CORS policy",
                    }
                )

        # Referrer Policy
        if "REFERRER-POLICY" in title and "MISSING" in title:
            if "no_referrer_policy" not in [d["key"] for d in deduction_log]:
                score -= DEDUCTIONS["no_referrer_policy"]
                deduction_log.append(
                    {
                        "key": "no_referrer_policy",
                        "points": DEDUCTIONS["no_referrer_policy"],
                        "reason": "Missing Referrer-Policy header",
                    }
                )

    # Clamp score to 0-100
    score = max(0, min(100, score))

    # Determine rating
    if score >= 85:
        rating = "Excellent"
        rating_icon = "🟢"
    elif score >= 70:
        rating = "Good"
        rating_icon = "🟡"
    else:
        rating = "Needs Improvement"
        rating_icon = "🔴"

    return {
        "score": score,
        "rating": rating,
        "rating_icon": rating_icon,
        "max_score": 100,
        "deductions": deduction_log,
        "total_deducted": sum(d["points"] for d in deduction_log),
    }


def format_posture_report(posture_data: Dict) -> str:
    """
    Format posture score into human-readable report.

    Args:
        posture_data: Output from calculate_posture_score()

    Returns:
        Formatted markdown string
    """
    lines = []
    lines.append(f"# Defense Posture Score: {posture_data['score']}/100")
    lines.append(f"**Rating**: {posture_data['rating_icon']} {posture_data['rating']}")
    lines.append("")

    if posture_data["deductions"]:
        lines.append("## Scoring Breakdown")
        lines.append("")
        for deduction in posture_data["deductions"]:
            lines.append(f"- **-{deduction['points']} points**: {deduction['reason']}")
        lines.append("")
        lines.append(f"**Total Deducted**: {posture_data['total_deducted']} points")
    else:
        lines.append("✅ **Perfect Score** - All defensive controls in place!")

    return "\n".join(lines)
