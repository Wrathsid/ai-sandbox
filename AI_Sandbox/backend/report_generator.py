"""
Report Generator
Generates executive summaries and formatted reports for demos and reviews.

Purpose: Create one-page summaries suitable for professors, demos, and audits.
"""

from typing import Dict, List, Optional
from datetime import datetime
from io import BytesIO


def generate_pdf_report(scan_results: Dict) -> BytesIO:
    """
    Generate PDF report from scan results.

    Args:
        scan_results: Full scan results dictionary

    Returns:
        BytesIO buffer containing PDF data
    """
    # For now, return a simple text-based PDF placeholder
    # In production, you would use reportlab or weasyprint
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    # Title
    title = Paragraph("Security Scan Report", styles["Title"])
    story.append(title)
    story.append(Spacer(1, 12))

    # Metadata
    metadata = scan_results.get("metadata", {})
    story.append(
        Paragraph(
            f"<b>Target:</b> {scan_results.get('target_url', 'N/A')}", styles["Normal"]
        )
    )
    story.append(
        Paragraph(
            f"<b>Date:</b> {scan_results.get('timestamp', 'N/A')}", styles["Normal"]
        )
    )
    story.append(
        Paragraph(f"<b>Mode:</b> {scan_results.get('mode', 'N/A')}", styles["Normal"])
    )
    story.append(Spacer(1, 12))

    # Findings summary
    findings = scan_results.get("findings", [])
    story.append(
        Paragraph(f"<b>Total Findings:</b> {len(findings)}", styles["Heading2"])
    )
    story.append(Spacer(1, 12))

    # Build PDF
    doc.build(story)
    buffer.seek(0)
    return buffer


def generate_executive_summary(
    scan_results: Dict,
    drift_data: Optional[Dict] = None,
    posture_data: Optional[Dict] = None,
) -> Dict:
    """
    Generate one-page executive summary from scan results.

    Args:
        scan_results: Full scan results dictionary
        drift_data: Optional drift analysis (from drift_detector)
        posture_data: Optional posture score (from posture_scorer)

    Returns:
        Dictionary with executive summary data
    """

    findings = scan_results.get("findings", [])

    # Count by severity
    severity_counts = {
        "CRITICAL": 0,
        "HIGH": 0,
        "MEDIUM": 0,
        "LOW": 0,
        "INFO": 0,
        "MISCONFIGURATION": 0,
        "VULNERABILITY": 0,
    }

    for finding in findings:
        sev = finding.get("severity", "INFO")
        if sev in severity_counts:
            severity_counts[sev] += 1

    # Get highest risk finding
    highest_risk = None
    risk_order = [
        "CRITICAL",
        "HIGH",
        "VULNERABILITY",
        "MEDIUM",
        "LOW",
        "MISCONFIGURATION",
        "INFO",
    ]

    for severity in risk_order:
        matching = [f for f in findings if f.get("severity") == severity]
        if matching:
            highest_risk = {
                "title": matching[0].get("title"),
                "severity": matching[0].get("severity"),
                "affected_url": matching[0].get("affected_url"),
            }
            break

    # Get top 3 remediation priorities
    top_priorities = _get_top_priorities(findings)

    # Build summary
    summary = {
        "scan_metadata": {
            "date": scan_results.get("timestamp", datetime.utcnow().isoformat()),
            "target": scan_results.get("target_url"),
            "mode": scan_results.get("mode", "unknown"),
            "intensity": scan_results.get("intensity", "unknown"),
            "duration": scan_results.get("duration", "N/A"),
        },
        "findings_summary": {
            "total": len(findings),
            "by_severity": severity_counts,
            "highest_risk": highest_risk,
        },
        "top_3_priorities": top_priorities,
        "drift_summary": drift_data.get("summary")
        if drift_data
        else "First scan - no comparison",
        "posture_score": posture_data if posture_data else None,
    }

    return summary


def _get_top_priorities(findings: List[Dict]) -> List[Dict]:
    """
    Extract top 3 remediation priorities from findings.

    Priority order:
    1. Exploitable vulnerabilities (CRITICAL/HIGH)
    2. Misconfigurations with security impact
    3. Missing defensive controls
    """
    priorities = []

    # Priority 1: Critical/High vulnerabilities
    critical_high = [
        f
        for f in findings
        if f.get("severity") in ["CRITICAL", "HIGH", "VULNERABILITY"]
        and f.get("confidence") == "HIGH"
    ]

    for finding in critical_high[:2]:  # Top 2 critical/high
        priorities.append(
            {
                "title": finding.get("title"),
                "severity": finding.get("severity"),
                "remediation_summary": finding.get(
                    "remediation", "See detailed report"
                ).split("\n")[0][:100],
            }
        )

    # Priority 2: High-impact misconfigurations
    if len(priorities) < 3:
        misconfigs = [
            f
            for f in findings
            if f.get("severity") == "MISCONFIGURATION"
            and any(
                keyword in f.get("title", "").upper()
                for keyword in ["HSTS", "CSP", "TLS", "S3"]
            )
        ]

        for finding in misconfigs:
            if len(priorities) >= 3:
                break
            priorities.append(
                {
                    "title": finding.get("title"),
                    "severity": finding.get("severity"),
                    "remediation_summary": finding.get(
                        "remediation", "See detailed report"
                    ).split("\n")[0][:100],
                }
            )

    # Priority 3: Fill remaining with INFO findings if needed
    if len(priorities) < 3:
        remaining = [
            f
            for f in findings
            if f not in critical_high and f.get("severity") == "INFO"
        ]
        for finding in remaining:
            if len(priorities) >= 3:
                break
            priorities.append(
                {
                    "title": finding.get("title"),
                    "severity": finding.get("severity"),
                    "remediation_summary": finding.get(
                        "remediation", "See detailed report"
                    ).split("\n")[0][:100],
                }
            )

    return priorities[:3]  # Ensure max 3


def format_executive_summary_markdown(summary: Dict) -> str:
    """
    Format executive summary as markdown for artifacts.

    Args:
        summary: Output from generate_executive_summary()

    Returns:
        Formatted markdown string
    """
    lines = []

    # Header
    lines.append("# Security Scan - Executive Summary")
    lines.append("")
    lines.append(f"**Target**: {summary['scan_metadata']['target']}")
    lines.append(f"**Scan Date**: {summary['scan_metadata']['date']}")
    lines.append(f"**Mode**: {summary['scan_metadata']['mode'].title()}")
    lines.append(f"**Duration**: {summary['scan_metadata']['duration']}")
    lines.append("")
    lines.append("---")
    lines.append("")

    # Findings Summary
    lines.append("## Findings Summary")
    lines.append("")
    lines.append(f"**Total Findings**: {summary['findings_summary']['total']}")
    lines.append("")

    sev_counts = summary["findings_summary"]["by_severity"]
    if sev_counts["CRITICAL"] > 0:
        lines.append(f"- 🔴 **CRITICAL**: {sev_counts['CRITICAL']}")
    if sev_counts["HIGH"] > 0:
        lines.append(f"- 🟠 **HIGH**: {sev_counts['HIGH']}")
    if sev_counts["VULNERABILITY"] > 0:
        lines.append(f"- 🔴 **VULNERABILITY**: {sev_counts['VULNERABILITY']}")
    if sev_counts["MEDIUM"] > 0:
        lines.append(f"- 🟡 **MEDIUM**: {sev_counts['MEDIUM']}")
    if sev_counts["LOW"] > 0:
        lines.append(f"- 🔵 **LOW**: {sev_counts['LOW']}")
    if sev_counts["MISCONFIGURATION"] > 0:
        lines.append(f"- ⚙️ **MISCONFIGURATION**: {sev_counts['MISCONFIGURATION']}")
    if sev_counts["INFO"] > 0:
        lines.append(f"- ℹ️ **INFO**: {sev_counts['INFO']}")

    lines.append("")

    # Highest Risk
    if summary["findings_summary"]["highest_risk"]:
        hr = summary["findings_summary"]["highest_risk"]
        lines.append("## Highest Risk Finding")
        lines.append("")
        lines.append(f"**{hr['title']}**")
        lines.append(f"- Severity: {hr['severity']}")
        lines.append(f"- Affected: `{hr['affected_url']}`")
        lines.append("")

    # Top Priorities
    if summary["top_3_priorities"]:
        lines.append("## Top 3 Remediation Priorities")
        lines.append("")
        for i, priority in enumerate(summary["top_3_priorities"], 1):
            lines.append(f"### {i}. {priority['title']}")
            lines.append(f"**Severity**: {priority['severity']}")
            lines.append(f"**Quick Fix**: {priority['remediation_summary']}")
            lines.append("")

    # Posture Score (Defense Mode only)
    if summary.get("posture_score"):
        ps = summary["posture_score"]
        lines.append("## Defense Posture Score")
        lines.append("")
        lines.append(
            f"**Score**: {ps['score']}/100 ({ps['rating']} {ps.get('rating_icon', '')})"
        )
        lines.append("")

    # Drift Summary
    if summary.get("drift_summary"):
        lines.append("## Changes Since Last Scan")
        lines.append("")
        lines.append(summary["drift_summary"])
        lines.append("")

    # Not Tested Section
    lines.append("---")
    lines.append("")
    lines.append(get_not_tested_section())

    return "\n".join(lines)


def get_not_tested_section() -> str:
    """
    Return the 'Not Tested' transparency section.

    This section is added to ALL reports to explicitly state what
    the scanner does NOT test. Builds trust through honesty.
    """
    return """## Not Tested

> [!NOTE]
> **Scope Limitations**
> 
> This scanner performs automated technical security testing only.
> The following are **NOT tested** and require additional assessment:

- **Business Logic**: Application-specific workflows and authorization rules
- **Authorization Edge Cases**: Complex permission hierarchies beyond standard IDOR
- **Zero-Day Vulnerabilities**: Unknown exploits not in public databases
- **Social Engineering**: Phishing, pretexting, or human manipulation
- **Physical Security**: Data center access, hardware tampering
- **Insider Threats**: Malicious actions by trusted users
- **API-Specific Logic**: Custom API authentication or rate limiting
- **Third-Party Dependencies**: Vulnerabilities in external libraries (require SCA tools)

> [!IMPORTANT]
> This is a **technical security scanner**, not a full penetration test.
> For production systems, supplement with manual testing and code review.
"""


def save_executive_summary(summary: Dict, output_path: str):
    """
    Save executive summary to markdown file.

    Args:
        summary: Output from generate_executive_summary()
        output_path: Path to save markdown file
    """
    markdown = format_executive_summary_markdown(summary)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(markdown)

    print(f"Executive summary saved to: {output_path}")
