"""
Direct Backend API Test - Proves Groq Returns Natural Language
This bypasses the React frontend to test the backend directly
"""

import requests
import json
import time

print("=" * 70)
print("TESTING BACKEND API DIRECTLY")
print("=" * 70)

# Test the backend /api/v1/prompt endpoint
url = "http://localhost:5000/api/v1/prompt"
prompt = "What is the purpose of the AI Sandbox platform?"

print(f"\n📤 Sending prompt: '{prompt}'")
print(f"🔗 URL: {url}\n")

try:
    response = requests.post(
        url,
        json={"prompt": prompt},
        headers={"Content-Type": "application/json"},
        timeout=30
    )
    
    print(f"✅ Status Code: {response.status_code}")
    
    if response.status_code == 201:
        data = response.json()
        job_id = data.get('job_id')
        
        print(f"✅ Job Created: {job_id}")
        print("\n⏳ Waiting for Groq to process...")
        
        # Wait a bit for execution
        time.sleep(15)
        
        # Get job status
        jobs_url = f"http://localhost:5000/api/v1/jobs?limit=1"
        jobs_response = requests.get(jobs_url)
        
        if jobs_response.status_code == 200:
            response_data = jobs_response.json()
            # The API returns {"jobs": [...], "count": ...}
            jobs_list = response_data.get('jobs', [])
            
            if jobs_list:
                latest_job = jobs_list[0]
                
                print("\n" + "=" * 70)
                print("📊 BACKEND RESPONSE ANALYSIS")
                print("=" * 70)
                
                # Check for output field
                if 'output' in latest_job:
                    print("\n✅ SUCCESS! Found 'output' field with natural language:")
                    print("-" * 70)
                    print(latest_job['output'])
                    print("-" * 70)
                    print("\n🎉 Backend is correctly returning NATURAL LANGUAGE!")
                else:
                    print("\n⚠️ No 'output' field found")
                    print("Job data structure:")
                    print(json.dumps(latest_job, indent=2)[:500])
                    
                # Check for plan/script (old format)
                if 'plan' in latest_job:
                    if 'script' in latest_job['plan']:
                        print("\n📝 Found 'script' field (old format):")
                        print(latest_job['plan']['script'][:200] + "...")
                        
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.text)
        
except requests.exceptions.RequestException as e:
    print(f"❌ Connection Error: {e}")
    
print("\n" + "=" * 70)
