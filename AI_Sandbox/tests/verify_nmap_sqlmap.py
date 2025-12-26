import sys
import os
import io
from unittest.mock import MagicMock, Mock, patch

# Add backend to path
sys.path.append(os.path.abspath('backend'))

from attack_modules.nmap_scanner import run_nmap_scan
from attack_modules.sql_injection import test_sql_injection

def verify_nmap_and_sqlmap():
    print("Starting Nmap & SQLMap Verification...")
    
    # 1. Verify Nmap Simulation
    print("\n--- Verifying Nmap Scanner ---")
    mock_session = MagicMock()
    # Test localhost simulation
    results_local = run_nmap_scan("http://localhost:5000", mock_session)
    if results_local and "Open Ports Detected" in results_local[0].title:
        print("SUCCESS: Nmap detected open ports on localhost.")
        print(f"Details: {results_local[0].description}")
    else:
        print("FAILED: Nmap failed to detect ports on localhost.")

    # 2. Verify SQLMap Command Generation
    print("\n--- Verifying SQLMap Command Generation ---")
    
    # Mock inputs for test_sql_injection
    mock_session.get.return_value.text = "sql syntax error" # Simulate vuln
    mock_session.get.return_value.status_code = 200
    
    crawled_urls = ["http://test.com/page?id=1"]
    
    # Run test
    sql_findings = test_sql_injection("http://test.com", mock_session, [], crawled_urls, 'active')
    
    if sql_findings:
        finding = sql_findings[0]
        if "SQLMap Command" in finding.proof_of_concept:
            print("SUCCESS: SQLMap command generated.")
            print(f"PoC Preview:\n{finding.proof_of_concept}")
        else:
             print("FAILED: SQLMap command missing from PoC.")
    else:
        print("FAILED: No SQL injection findings generated to test.")

if __name__ == "__main__":
    verify_nmap_and_sqlmap()
