import io
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)



def generate_pdf_report(scan_results):
    """
    Generates a PDF report for the security scan results.
    Returns: BytesIO object containing the PDF.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=letter,
        rightMargin=72, leftMargin=72,
        topMargin=72, bottomMargin=72
    )
    
    styles = getSampleStyleSheet()
    title_style = styles['Heading1']
    subtitle_style = styles['Heading2']
    h3_style = styles['Heading3']
    normal_style = styles['Normal']
    
    # Custom Styles
    code_style = ParagraphStyle(
        'Code',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=8,
        backColor=colors.whitesmoke,
        borderColor=colors.lightgrey,
        borderWidth=0.5,
        borderPadding=5,
        spaceBefore=5,
        spaceAfter=5
    )

    story = []

    # --- Header ---
    story.append(Paragraph("Security Scan Report", title_style))
    story.append(Spacer(1, 12))
    
    target = scan_results.get('target_url', 'Unknown Target')
    scan_id = scan_results.get('scan_id', 'N/A')
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    story.append(Paragraph(f"<b>Target:</b> {target}", normal_style))
    story.append(Paragraph(f"<b>Scan ID:</b> {scan_id}", normal_style))
    story.append(Paragraph(f"<b>Date:</b> {timestamp}", normal_style))
    story.append(Spacer(1, 24))

    # --- Executive Summary ---
    story.append(Paragraph("Executive Summary", subtitle_style))
    story.append(Spacer(1, 12))
    
    findings = scan_results.get('findings', [])
    stats = scan_results.get('statistics', {}).get('severity_counts', {})
    
    # Calculate totals if not present
    if not stats:
        stats = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0, 'info': 0}
        for f in findings:
            severity = f.get('severity', 'INFO').lower()
            stats[severity] = stats.get(severity, 0) + 1

    # Summary Table
    data = [
        ['Severity', 'Count'],
        ['CRITICAL', stats.get('critical', 0)],
        ['HIGH', stats.get('high', 0)],
        ['MEDIUM', stats.get('medium', 0)],
        ['LOW', stats.get('low', 0)],
        ['INFO', stats.get('info', 0)]
    ]
    
    t = Table(data, colWidths=[3*inch, 2*inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        # Severity Colors
        ('TEXTCOLOR', (0, 1), (0, 1), colors.red),      # Critical
        ('TEXTCOLOR', (0, 2), (0, 2), colors.orange),   # High
        ('TEXTCOLOR', (0, 3), (0, 3), colors.gold),     # Medium
        ('TEXTCOLOR', (0, 4), (0, 4), colors.blue),     # Low
    ]))
    story.append(t)
    story.append(Spacer(1, 24))

    # --- Detailed Findings ---
    story.append(Paragraph(f"Detailed Findings ({len(findings)})", subtitle_style))
    story.append(Spacer(1, 12))

    if not findings:
        story.append(Paragraph("No vulnerabilities detected.", normal_style))
    
    for i, finding in enumerate(findings, 1):
        title = finding.get('title', 'Unknown Issue')
        severity = finding.get('severity', 'INFO').upper()
        description = finding.get('description', '')
        url = finding.get('affected_url', '')
        remediation = finding.get('remediation', '')
        
        # Color for severity
        sev_color = colors.black
        if severity == 'CRITICAL':
            sev_color = colors.red
        elif severity == 'HIGH':
            sev_color = colors.orange
        elif severity == 'MEDIUM':
            sev_color = colors.gold
        elif severity == 'LOW':
            sev_color = colors.blue
        
        # Heading
        story.append(Paragraph(f"{i}. {title}", h3_style))
        sev_text = (
            f"<b>Severity:</b> "
            f"<font color='{sev_color}'>{severity}</font>"
        )
        story.append(Paragraph(sev_text, normal_style))
        

        if url:
            story.append(
                Paragraph(f"<b>Affected Resource:</b> {url}", code_style)
            )

        story.append(Spacer(1, 6))
        story.append(Paragraph("<b>Description:</b>", normal_style))
        story.append(Paragraph(description, normal_style))

        if remediation:
            story.append(Spacer(1, 6))
            story.append(Paragraph("<b>Remediation:</b>", normal_style))
            story.append(Paragraph(remediation, normal_style))

        story.append(Spacer(1, 12))
        # Separator
        story.append(Paragraph("_" * 60, normal_style))
        story.append(Spacer(1, 12))

    # Build PDF
    doc.build(story)
    buffer.seek(0)
    return buffer
