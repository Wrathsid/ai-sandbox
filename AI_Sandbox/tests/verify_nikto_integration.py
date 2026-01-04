import sys
import os
import requests
from unittest.mock import MagicMock, Mock

# Add backend to path
sys.path.append(os.path.abspath('backend'))

from attack_modules.nikto_scanner import run_nikto_scan

def test_nikto_logic():
    print("Testing Nikto Scanner Logic...")
    
    # Mock session
    session = MagicMock()
    
    # Mock responses
    # 1. Server Header
    mock_response_header = Mock()
    mock_response_header.headers = {'Server': 'Apache/2.4.41', 'X-Powered-By': 'PHP/7.4'}
    mock_response_header.status_code = 200
    
    # 2. Files (robots.txt found, others 404)
    def side_effect_get(url, **kwargs):
        if 'robots.txt' in url:
            r = Mock()
            r.status_code = 200
            return r
        elif 'admin' in url:
            r = Mock()
            r.status_code = 200 # Found admin
            return r
        if url.endswith('/'): # Base URL check
            return mock_response_header
        
        r = Mock()
        r.status_code = 404
        return r

    session.get.side_effect = side_effect_get
    
    # 3. HTTP Methods
    mock_options = Mock()
    mock_options.headers = {'Allow': 'GET, POST, TRACE'}
    session.options.return_value = mock_options

    findings = run_nikto_scan('http://example.com', session)
    
    # Verification
    print(f"Findings found: {len(findings)}")
    for f in findings:
        print(f"[{f['severity']}] {f['title']}")
        if 'metasploit_modules' in f:
            print(f"  Metasploit: {f['metasploit_modules']}")
        else:
            print("  FAILED: metsaploit_modules key missing")

    # Assertions
    has_header = any(f['title'].startswith('Server Header') for f in findings)
    has_php = any('PHP' in f['title'] for f in findings)
    has_robots = any('robots.txt' in f['title'] for f in findings)
    has_trace = any('TRACE' in f['title'] for f in findings)
    
    if has_header and has_php and has_robots and has_trace:
        print("\nSUCCESS: All simulated checks passed!")
    else:
        print("\nFAILURE: Some checks missing.")
        print(f"Header: {has_header}, PHP: {has_php}, Robots: {has_robots}, Trace: {has_trace}")

if __name__ == "__main__":
    test_nikto_logic()
