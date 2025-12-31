#!/usr/bin/env python3
"""
Batch Update Scanner Modules with Confidence Levels
Adds confidence and requires_manual_review to all ScanResult  calls
"""

import re
import os
from pathlib import Path

# Module classifications (ChatGPT guidelines)
CLASSIFICATIONS = {
    # Auth modules - Default INFO, require proof
    'auth_bypass.py': {'default_severity': 'INFO', 'default_confidence': 'LOW', 'manual_review': True},
    'broken_access_control.py': {'default_severity': 'INFO', 'default_confidence': 'LOW', 'manual_review': True},
    'csrf_tester.py': {'default_severity': 'MISCONFIGURATION', 'default_confidence': 'MEDIUM', 'manual_review': True},
    'jwt_analyzer.py': {'default_severity': 'MISCONFIGURATION', 'default_confidence': 'MEDIUM', 'manual_review': False},
    
    # Config modules - INFO or MISCONFIGURATION
    'security_headers.py': {'default_severity': None, 'default_confidence': 'HIGH', 'manual_review': False},  # Already correct
    'ssl_tls.py': {'default_severity': None, 'default_confidence': 'HIGH', 'manual_review': False},  # Facts
    'cors_advanced.py': {'default_severity': 'MISCONFIGURATION', 'default_confidence': 'MEDIUM', 'manual_review': False},
    
    # AWS modules
    's3_discovery.py': {'default_severity': None, 'default_confidence': 'HIGH', 'manual_review': False},  # Needs logic change
    'cloudfront_analyzer.py': {'default_severity': None, 'default_confidence': 'HIGH', 'manual_review': False},  # Already good
    'cert_intelligence.py': {'default_severity': None, 'default_confidence': 'HIGH', 'manual_review': False},  # Already good
    'waf_detection.py': {'default_severity': 'INFO', 'default_confidence': 'HIGH', 'manual_review': False},
    
    # Standard testing - Add confidence only
    'directory_bruteforce.py': {'default_severity': None, 'default_confidence': 'HIGH', 'manual_review': False},
    'sensitive_files.py': {'default_severity': None, 'default_confidence': 'HIGH', 'manual_review': False},
    'deserialization.py': {'default_severity': None, 'default_confidence': 'MEDIUM', 'manual_review': False},
    'ssrf_detector.py': {'default_severity': None, 'default_confidence': 'HIGH', 'manual_review': False},
    'api_security.py': {'default_severity': None, 'default_confidence': 'MEDIUM', 'manual_review': False},
    'logging_analyzer.py': {'default_severity': None, 'default_confidence': 'HIGH', 'manual_review': False},
    'credential_exfiltration.py': {'default_severity': None, 'default_confidence': 'HIGH', 'manual_review': False},
}

def add_confidence_to_scanresult(content, filename):
    """Add confidence and requires_manual_review to ScanResult calls"""
    
    config = CLASSIFICATIONS.get(filename, {'default_confidence': 'HIGH', 'manual_review': False})
    confidence = config['default_confidence']
    manual_review = config['manual_review']
    
    # Pattern to match ScanResult( ... ) calls
    # We need to add confidence and requires_manual_review if not present
    
    def replace_scanresult(match):
        full_match = match.group(0)
        
        # Skip if already has confidence
        if 'confidence=' in full_match:
            return full_match
        
        # Find the closing parenthesis
        # Add confidence and requires_manual_review before it
        if full_match.rstrip().endswith('))'):
            # Multiple closing parens
            insert_pos = full_match.rfind('))')
            new_content = (
                full_match[:insert_pos] +
                f",\n                                confidence='{confidence}',\n"
                f"                                requires_manual_review={manual_review}" +
                full_match[insert_pos:]
            )
        elif full_match.rstrip().endswith(')'):
            insert_pos = full_match.rfind(')')
            new_content = (
                full_match[:insert_pos] +
                f",\n                                confidence='{confidence}',\n"
                f"                                requires_manual_review={manual_review}" +
                full_match[insert_pos:]
            )
        else:
            return full_match
        
        return new_content
    
    # Match ScanResult calls (multiline)
    pattern = r'ScanResult\([^)]*(?:\([^)]*\)[^)]*)*\)'
    updated_content = re.sub(pattern, replace_scanresult, content, flags=re.DOTALL)
    
    return updated_content

def process_module(filepath):
    """Process a single module file"""
    filename = os.path.basename(filepath)
    
    if filename not in CLASSIFICATIONS:
        print(f"⏭️  Skipping {filename} (not in classification list)")
        return False
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check if already updated
    if 'confidence=' in content and 'requires_manual_review=' in content:
        print(f"✅ {filename} already updated")
        return False
    
    updated_content = add_confidence_to_scanresult(content, filename)
    
    if updated_content != content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(updated_content)
        print(f"✅ Updated {filename}")
        return True
    else:
        print(f"⚠️  No changes for {filename}")
        return False

def main():
    """Main execution"""
    modules_dir = Path(__file__).parent.parent / 'backend' / 'attack_modules'
    
    updated_count = 0
    for py_file in sorted(modules_dir.glob('*.py')):
        if py_file.name.startswith('__'):
            continue
        
        if process_module(py_file):
            updated_count += 1
    
    print(f"\n✅ Updated {updated_count} modules")

if __name__ == '__main__':
    main()
