import requests
import subprocess
import sys
import json
import time

# Configuration
ALB_DNS = "dev-ai-sandbox-alb-941291788.ap-southeast-1.elb.amazonaws.com"
API_URL = f"http://{ALB_DNS}"
OUTPUT_FILE = "scan_results.txt"

def log(message):
    print(message)
    with open(OUTPUT_FILE, "a") as f:
        f.write(message + "\n")

def run_nmap():
    log("\n[+] Starting Advanced Nmap Scans...")
    
    commands = [
        ("Basic Scan", ["nmap", "-sV", ALB_DNS]),
        ("Service Fingerprints", ["nmap", "-sV", "-sC", ALB_DNS]),
        ("HTTP Methods", ["nmap", "--script", "http-methods", ALB_DNS]),
        ("Firewall/Rate Limit Check", ["nmap", "-Pn", ALB_DNS]),
        ("Security Headers", ["nmap", "--script", "http-security-headers", ALB_DNS]),
        ("Vulnerability Check", ["nmap", "--script", "http-vuln*", "-p80", ALB_DNS]),
        ("HTTP Response Info", ["nmap", "--script", "http-headers", ALB_DNS]),
        ("Server Header", ["nmap", "--script", "http-server-header", ALB_DNS]),
        ("Hidden Files Enum", ["nmap", "--script", "http-enum", ALB_DNS])
    ]

    try:
        # Check if nmap is installed
        subprocess.run(["nmap", "--version"], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        for title, cmd in commands:
            log(f"\n--- {title} ---")
            log(f"Executing: {' '.join(cmd)}")
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300) # 5 min timeout per scan
                log(result.stdout)
                if result.stderr:
                    log(f"STDERR: {result.stderr}")
            except subprocess.TimeoutExpired:
                log(f"[-] Command timed out: {' '.join(cmd)}")
            except Exception as e:
                log(f"[-] Command failed: {e}")

    except FileNotFoundError:
        log("[-] Nmap not found in PATH. Please run manually.")
    except Exception as e:
        log(f"[-] Nmap check failed: {e}")

def test_endpoint(method, endpoint, data=None, expected_status=200):
    url = f"{API_URL}{endpoint}"
    log(f"\n[+] Testing {method} {url}")
    
    try:
        if method == "GET":
            response = requests.get(url, timeout=5)
        elif method == "POST":
            response = requests.post(url, json=data, timeout=5)
        else:
            response = requests.request(method, url, json=data, timeout=5)
            
        status = response.status_code
        log(f"    Status: {status}")
        log(f"    Response: {response.text[:200]}...") # Truncate long responses
        
        if status == expected_status:
            log("    [PASS] Expected status code received.")
        else:
            log(f"    [WARN] Unexpected status code. Expected {expected_status}, got {status}.")
            
        return response
    except Exception as e:
        log(f"    [FAIL] Request failed: {e}")
        return None

def run_backend_tests():
    log("\n[+] Starting Comprehensive Backend API Tests...")
    
    # --- 1. /api/v1/info ---
    log("\n--- Testing /api/v1/info ---")
    test_endpoint("GET", "/api/v1/info", expected_status=404) # Based on previous scan
    test_endpoint("POST", "/api/v1/info", expected_status=405) # Wrong Verb
    
    # --- 2. /api/v1/prompt ---
    log("\n--- Testing /api/v1/prompt ---")
    # Valid
    test_endpoint("POST", "/api/v1/prompt", {"prompt": "Hello"}, 201)
    
    # Invalid - Empty JSON
    test_endpoint("POST", "/api/v1/prompt", {}, 400)
    
    # Invalid - Missing 'prompt' key
    test_endpoint("POST", "/api/v1/prompt", {"wrong_key": "test"}, 400)
    
    # Wrong Verb
    test_endpoint("GET", "/api/v1/prompt", expected_status=405)
    test_endpoint("PUT", "/api/v1/prompt", {"prompt": "test"}, expected_status=405)
    
    # Oversized Payload ( > 16MB is default Flask limit, but let's try a smaller "large" one first to see if app handles it)
    # Actually, let's try a reasonably large payload that might trigger WAF or app limits if set lower
    large_payload = {"prompt": "A" * 100000} 
    log("    Testing Large Payload (100KB)...")
    test_endpoint("POST", "/api/v1/prompt", large_payload, 201) # Should probably pass
    
    # Missing Headers (Content-Type)
    log("    Testing Missing Content-Type...")
    try:
        res = requests.post(f"{API_URL}/api/v1/prompt", data="raw data", timeout=5)
        log(f"    Status: {res.status_code}")
        if res.status_code == 415 or res.status_code == 400:
             log("    [PASS] Correctly rejected.")
        else:
             log(f"    [WARN] Accepted with status {res.status_code}")
    except Exception as e:
        log(f"    [FAIL] {e}")

    # --- 3. /api/v1/jobs ---
    log("\n--- Testing /api/v1/jobs ---")
    test_endpoint("GET", "/api/v1/jobs", expected_status=200)
    test_endpoint("POST", "/api/v1/jobs", expected_status=405) # Wrong Verb
    
    # --- 4. /api/v1/logs/<id> ---
    log("\n--- Testing /api/v1/logs/<id> ---")
    test_endpoint("GET", "/api/v1/logs/fake123", expected_status=404) # Invalid ID
    test_endpoint("DELETE", "/api/v1/logs/fake123", expected_status=405) # Wrong Verb
    
    # SQL Injection Attempt (Basic)
    test_endpoint("GET", "/api/v1/logs/' OR '1'='1", expected_status=404)

if __name__ == "__main__":
    # Clear previous results
    with open(OUTPUT_FILE, "w") as f:
        f.write(f"Security Scan Results for {ALB_DNS}\n")
        f.write("="*50 + "\n")
        
    run_nmap()
    run_backend_tests()
    
    log("\n[+] Scan Complete. Results saved to " + OUTPUT_FILE)
