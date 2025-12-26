"""
Security Scanner Script
Scans a target URL for vulnerabilities using the security_scanner module
"""

import sys
import json
import logging
from security_scanner import SecurityScanner

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    target_url = "https://patient-records-alb-898550561.ap-south-1.elb.amazonaws.com/"
    
    logger.info("="*80)
    logger.info("[*] SECURITY SCAN INITIATED")
    logger.info("="*80)
    logger.info(f"Target: {target_url}")
    logger.info("Mode: Attack Mode (Active Scanning)")
    logger.info("Intensity: Active")
    logger.info("="*80)
    
    # Initialize scanner
    scanner = SecurityScanner()
    
    # Run comprehensive scan
    try:
        results = scanner.scan(
            target_url=target_url,
            mode='attack',
            intensity='active'
        )
        
        # Display results
        logger.info("="*80)
        logger.info("[+] SCAN RESULTS")
        logger.info("="*80)
        logger.info(f"Status: {results.get('status', 'unknown')}")
        logger.info(f"Target: {results.get('target', 'N/A')}")
        logger.info(f"Scan ID: {results.get('scan_id', 'N/A')}")
        logger.info(f"Total Findings: {results.get('total_findings', 0)}")
        logger.info("="*80)
        
        # Display findings by severity
        findings = results.get('findings', [])
        
        # Group by severity
        critical = [f for f in findings if f.get('severity') == 'Critical']
        high = [f for f in findings if f.get('severity') == 'High']
        medium = [f for f in findings if f.get('severity') == 'Medium']
        low = [f for f in findings if f.get('severity') == 'Low']
        info = [f for f in findings if f.get('severity') == 'Info']
        
        if critical:
            print(f"[!] CRITICAL VULNERABILITIES ({len(critical)}):")
            print("─" * 80)
            for idx, finding in enumerate(critical, 1):
                print(f"\n{idx}. {finding.get('title', 'Unknown')}")
                print(f"   Type: {finding.get('vuln_type', 'N/A')}")
                print(f"   URL: {finding.get('affected_url', 'N/A')}")
                print(f"   Description: {finding.get('description', 'N/A')}")
                if finding.get('proof_of_concept'):
                    print(f"   PoC: {finding.get('proof_of_concept')}")
                if finding.get('cvss_score'):
                    print(f"   CVSS: {finding.get('cvss_score')}")
                if finding.get('cwe_id'):
                    print(f"   CWE: {finding.get('cwe_id')}")
                if finding.get('metasploit_modules'):
                    print(f"   Metasploit: {', '.join(finding.get('metasploit_modules'))}")
        
        if high:
            print(f"\n[!] HIGH SEVERITY VULNERABILITIES ({len(high)}):")
            print("─" * 80)
            for idx, finding in enumerate(high, 1):
                print(f"\n{idx}. {finding.get('title', 'Unknown')}")
                print(f"   Type: {finding.get('vuln_type', 'N/A')}")
                print(f"   URL: {finding.get('affected_url', 'N/A')}")
                print(f"   Description: {finding.get('description', 'N/A')}")
                if finding.get('proof_of_concept'):
                    print(f"   PoC: {finding.get('proof_of_concept')}")
        
        if medium:
            print(f"\n[*] MEDIUM SEVERITY VULNERABILITIES ({len(medium)}):")
            print("─" * 80)
            for idx, finding in enumerate(medium, 1):
                print(f"\n{idx}. {finding.get('title', 'Unknown')}")
                print(f"   Type: {finding.get('vuln_type', 'N/A')}")
                print(f"   Description: {finding.get('description', 'N/A')}")
        
        if low:
            print(f"\n[*] LOW SEVERITY VULNERABILITIES ({len(low)}):")
            print("─" * 80)
            for idx, finding in enumerate(low, 1):
                print(f"\n{idx}. {finding.get('title', 'Unknown')}")
                print(f"   Type: {finding.get('vuln_type', 'N/A')}")
        
        if info:
            print(f"\n[i] INFORMATIONAL FINDINGS ({len(info)}):")
            print("─" * 80)
            for idx, finding in enumerate(info, 1):
                print(f"\n{idx}. {finding.get('title', 'Unknown')}")
                print(f"   Type: {finding.get('vuln_type', 'N/A')}")
        
        # Save detailed results to JSON
        output_file = "scan_results.json"
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n{'='*80}")
        print(f"[+] Full results saved to: {output_file}")
        print(f"{'='*80}\n")
        
    except Exception as e:
        print(f"\n[X] ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
