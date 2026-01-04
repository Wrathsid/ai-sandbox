import requests
import sys
import json
import time

# Configuration
ALB_DNS = "dev-ai-sandbox-alb-941291788.ap-southeast-1.elb.amazonaws.com"
API_URL = f"http://{ALB_DNS}"
OUTPUT_FILE = "backend_test_results.txt"

def log(message):
    print(message)
    with open(OUTPUT_FILE, "a") as f:
        f.write(message + "\n")

def test_endpoint(method, endpoint, data=None, expected_status=200):
    url = f"{API_URL}{endpoint}"
    log(f"\n[+] Testing {method} {url}")
    
    try:
        if method == "GET":
            response = requests.get(url, timeout=5)
        elif method == "POST":
            response = requests.post(url, json=data, timeout=5)
        elif method == "PUT":
            response = requests.put(url, json=data, timeout=5)
        elif method == "DELETE":
            response = requests.delete(url, timeout=5)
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
        f.write(f"Backend API Test Results for {ALB_DNS}\n")
        f.write("="*50 + "\n")
        
    run_backend_tests()
    log("\n[+] Tests Complete. Results saved to " + OUTPUT_FILE)
