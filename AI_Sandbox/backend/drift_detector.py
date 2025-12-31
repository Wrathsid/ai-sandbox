"""
Drift Detector
Compares two Defense Mode scans to detect configuration changes.

STRICT SCOPING:
- Only compares (user_id, target_id, scan_mode=DEFENSE)
- Never compares across users
- Never compares Attack vs Defense
- Only compares normalized configuration state
"""

from typing import Dict, List, Optional
from datetime import datetime


def detect_drift(
    user_id: str,
    target_id: str,
    current_scan: Dict,
    previous_scan: Optional[Dict]
) -> Dict:
    """
    Compare two Defense Mode scans for the same user/target.
    
    Args:
        user_id: User identifier
        target_id: Target URL or identifier
        current_scan: Current scan results dictionary
        previous_scan: Previous scan results dictionary (None if first scan)
        
    Returns:
        Dictionary with added, removed, and unchanged configurations
        
    Rules:
        - Only Defense Mode scans
        - Same user + same target
        - Normalized configuration comparison (not raw responses)
        
    Raises:
        ValueError: If scans don't meet requirements
    """
    
    # Validation: Only Defense Mode
    if current_scan.get('mode') != 'defense':
        raise ValueError("Drift detection only works for Defense Mode scans")
    
    if previous_scan and previous_scan.get('mode') != 'defense':
        raise ValueError("Cannot compare Attack and Defense mode scans")
    
    # Validation: Same user
    if previous_scan and previous_scan.get('user_id') != user_id:
        raise ValueError("Cannot compare scans across different users")
    
    # Validation: Same target
    if previous_scan and previous_scan.get('target_url') != current_scan.get('target_url'):
        raise ValueError("Cannot compare scans of different targets")
    
    # If no previous scan, this is the baseline
    if not previous_scan:
        return {
            'has_drift': False,
            'is_first_scan': True,
            'added': [],
            'removed': [],
            'unchanged': [],
            'summary': '✨ First scan - establishing baseline'
        }
    
    # Extract configurations from both scans
    prev_config = _extract_configuration(previous_scan)
    curr_config = _extract_configuration(current_scan)
    
    # Compute drift
    added = []
    removed = []
    unchanged = []
    
    # Check headers
    prev_headers = set(prev_config['headers'].keys())
    curr_headers = set(curr_config['headers'].keys())
    
    for header in (curr_headers - prev_headers):
        added.append(f"▲ {header} header added")
    
    for header in (prev_headers - curr_headers):
        removed.append(f"▼ {header} header removed")
    
    for header in (prev_headers & curr_headers):
        if prev_config['headers'][header] != curr_config['headers'][header]:
            added.append(f"▲ {header} header value changed")
        else:
            unchanged.append(f"● {header} header unchanged")
    
    # Check TLS version
    if prev_config.get('tls_version') != curr_config.get('tls_version'):
        if curr_config.get('tls_version'):
            added.append(f"▲ TLS version changed to {curr_config['tls_version']}")
        else:
            removed.append(f"▼ TLS version no longer detected")
    
    # Check cookie flags
    prev_cookies = prev_config.get('cookie_flags', {})
    curr_cookies = curr_config.get('cookie_flags', {})
    
    for flag in ['secure', 'httponly', 'samesite']:
        prev_val = prev_cookies.get(flag, False)
        curr_val = curr_cookies.get(flag, False)
        
        if prev_val != curr_val:
            if curr_val:
                added.append(f"▲ Cookie {flag} flag enabled")
            else:
                removed.append(f"▼ Cookie {flag} flag disabled")
    
    # Generate summary
    has_drift = bool(added or removed)
    
    if has_drift:
        summary = f"{len(added)} additions, {len(removed)} removals detected"
    else:
        summary = "✅ No configuration drift detected"
    
    return {
        'has_drift': has_drift,
        'is_first_scan': False,
        'added': added,
        'removed': removed,
        'unchanged': unchanged[:5],  # Limit unchanged to first 5 for brevity
        'summary': summary,
        'previous_scan_date': previous_scan.get('timestamp'),
        'current_scan_date': current_scan.get('timestamp')
    }


def _extract_configuration(scan: Dict) -> Dict:
    """
    Extract normalized configuration from scan results.
    
    Args:
        scan: Scan results dictionary
        
    Returns:
        Normalized configuration dictionary
    """
    config = {
        'headers': {},
        'tls_version': None,
        'cookie_flags': {}
    }
    
    # Extract from findings
    findings = scan.get('findings', [])
    
    for finding in findings:
        title = finding.get('title', '').upper()
        poc = finding.get('proof_of_concept', '')
        
        # Extract security headers
        if 'HEADER' in title:
            if 'HSTS' in title:
                config['headers']['Strict-Transport-Security'] = 'present' if 'MISSING' not in title else 'absent'
            elif 'CSP' in title:
                config['headers']['Content-Security-Policy'] = 'present' if 'MISSING' not in title else 'absent'
            elif 'X-FRAME-OPTIONS' in title:
                config['headers']['X-Frame-Options'] = 'present' if 'MISSING' not in title else 'absent'
            elif 'X-CONTENT-TYPE-OPTIONS' in title:
                config['headers']['X-Content-Type-Options'] = 'present' if 'MISSING' not in title else 'absent'
        
        # Extract TLS version
        if 'TLS' in title and 'VERSION' in poc:
            # Parse TLS version from proof of concept
            if 'TLS 1.3' in poc:
                config['tls_version'] = 'TLS 1.3'
            elif 'TLS 1.2' in poc:
                config['tls_version'] = 'TLS 1.2'
        
        # Extract cookie flags
        if 'COOKIE' in title:
            if 'SECURE' in title:
                config['cookie_flags']['secure'] = 'MISSING' not in title
            if 'HTTPONLY' in title:
                config['cookie_flags']['httponly'] = 'MISSING' not in title
            if 'SAMESITE' in title:
                config['cookie_flags']['samesite'] = 'MISSING' not in title
    
    return config


def format_drift_report(drift_data: Dict) -> str:
    """
    Format drift data into human-readable report.
    
    Args:
        drift_data: Output from detect_drift()
        
    Returns:
        Formatted markdown string
    """
    lines = []
    
    if drift_data['is_first_scan']:
        lines.append("# Configuration Drift: First Scan")
        lines.append("")
        lines.append(drift_data['summary'])
        return "\n".join(lines)
    
    lines.append("# Configuration Drift Analysis")
    lines.append(f"**Status**: {drift_data['summary']}")
    lines.append("")
    
    if drift_data['added']:
        lines.append("## ▲ Additions")
        for item in drift_data['added']:
            lines.append(f"- {item}")
        lines.append("")
    
    if drift_data['removed']:
        lines.append("## ▼ Removals")
        for item in drift_data['removed']:
            lines.append(f"- {item}")
        lines.append("")
    
    if not drift_data['has_drift'] and drift_data['unchanged']:
        lines.append("## ● Unchanged")
        for item in drift_data['unchanged'][:3]:  # Show only first 3
            lines.append(f"- {item}")
        lines.append("")
    
    if drift_data.get('previous_scan_date'):
        lines.append(f"**Previous Scan**: {drift_data['previous_scan_date']}")
        lines.append(f"**Current Scan**: {drift_data['current_scan_date']}")
    
    return "\n".join(lines)
