import sys
import os
import requests
from unittest.mock import MagicMock, Mock, patch

# Add backend to path
sys.path.append(os.path.abspath('backend'))

from security_scanner import SecurityScanner, ScanResult

def verify_full_integration():
    print("Starting Full Integration Verification...")
    
    scanner = SecurityScanner()
    
    # Mock specific module executions to speed up test and avoid network
    # We want to verified that verify_nikto_scan IS called and results are integrated
    
    # Mocking session.get to return valid responses for crawling and nikto
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.text = "<html><body><form action='/login'></form></body></html>"
    mock_response.headers = {'Server': 'VulnerableServer/1.0', 'Content-Type': 'text/html'}
    
    # Configure session mock to return different things based on URL to simulate finding things
    def date_side_effect(url, **kwargs):
        r = Mock()
        r.status_code = 200
        r.headers = {'Content-Type': 'text/html', 'Server': 'Apache'}
        if 'robots.txt' in url:
            r.status_code = 200
            r.text = "User-agent: *"
        elif 'admin' in url:
             r.status_code = 404 # Let's say admin not found to keep it simple, or found
        else:
             r.text = "<html></html>"
        return r

    scanner.session.get = Mock(side_effect=date_side_effect)
    scanner._validate_target = Mock(return_value=True)
    
    # We need to ensure run_nikto_scan is actually imported and available in the list inside scan()
    # Since scan() imports locally, we can't easily mock the import itself without patching sys.modules
    # But we can check if the finding appears in the output.
    
    # Force Nikto scanner and patch WAF detection to avoid errors
    with patch('attack_modules.nikto_scanner.run_nikto_scan') as mock_nikto, \
         patch('attack_modules.waf_detection.detect_waf') as mock_waf:
        
        mock_waf.return_value = [] # Return empty findings for WAF
        mock_nikto.return_value = [ScanResult(
            vuln_type="Nikto Test",
            severity="CRITICAL",
            title="Nikto Integration Verified",
            description="Nikto was called successfully",
            affected_url="http://test.com",
            metasploit_modules=["auxiliary/test/module"]
        )]
        
        print("Running scanner.scan()...")
        # Run a quick scan (passive to be fast)
        result = scanner.scan("http://test.com", mode='attack', intensity='passive')
        
        # Verify result structure
        if not result['success']:
            print(f"FAILED: Scan return success=False. Error: {result.get('error')}")
            return
            
        findings = result['findings']
        print(f"Total Findings: {len(findings)}")
        
        # Check for Nikto finding
        nikto_found = False
        metasploit_present = False
        
        for f in findings:
            if f['title'] == "Nikto Integration Verified":
                nikto_found = True
                if f['metasploit_modules'] == ["auxiliary/test/module"]:
                    metasploit_present = True
        
        if nikto_found:
            print("SUCCESS: Nikto scanner was called and findings integrated.")
        else:
            print("FAILED: Nikto scanner findings not found in final result.")
            
        if metasploit_present:
            print("SUCCESS: Metasploit modules field is correctly propagated.")
        else:
            print("FAILED: Metasploit modules missing or incorrect.")

if __name__ == "__main__":
    verify_full_integration()
