import requests
import json
import time

URL = "http://dev-ai-sandbox-alb-1256568441.ap-southeast-1.elb.amazonaws.com/api/v1/scanner/scan"
TARGET = "https://patient-records-alb-898550561.ap-south-1.elb.amazonaws.com/"

payload = {
    "url": TARGET,
    "mode": "attack",
    "intensity": "active",
    "confirmed": True
}

print(f"Testing Scan Endpoint: {URL}")
print(f"Target: {TARGET}")

try:
    response = requests.post(URL, json=payload, headers={"Content-Type": "application/json"})
    print(f"Status Code: {response.status_code}")
    print(f"Headers: {response.headers}")
    print(f"Response: {response.text}")
    
    if response.status_code == 202:
        scan_id = response.json().get("scan_id")
        print(f"Scan started with ID: {scan_id}")
        
        # Poll for status
        status_url = f"http://dev-ai-sandbox-alb-1256568441.ap-southeast-1.elb.amazonaws.com/api/v1/scanner/status/{scan_id}"
        for i in range(10):
            print(f"Checking status {i+1}...")
            time.sleep(2)
            try:
                status_res = requests.get(status_url)
                print(f"Status response: {status_res.json()}")
                if status_res.json().get("status") in ["completed", "failed"]:
                    break
            except Exception as e:
                print(f"Error checking status: {e}")

except Exception as e:
    print(f"Request failed: {e}")
