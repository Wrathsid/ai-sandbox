import requests
import json


def check_endpoint(base_url, endpoint):
    url = base_url + endpoint
    try:
        r = requests.get(url)
        print(f"GET {endpoint} -> {r.status_code}")
        if r.headers.get("Content-Type", "").startswith("application/json"):
            print(json.dumps(r.json(), indent=2))
        else:
            print(r.text[:200])
    except Exception as e:
        print(f"Error GET {endpoint}: {e}")


def post_prompt(base_url, prompt):
    url = base_url + "/api/v1/prompt"
    try:
        r = requests.post(url, json={"prompt": prompt})
        print(f"POST /api/v1/prompt -> {r.status_code}")
        if r.headers.get("Content-Type", "").startswith("application/json"):
            print(json.dumps(r.json(), indent=2))
        else:
            print(r.text[:200])
    except Exception as e:
        print(f"Error POST /api/v1/prompt: {e}")


if __name__ == "__main__":
    base = "http://127.0.0.1:5000"
    for ep in ["/health", "/info"]:
        check_endpoint(base, ep)
    post_prompt(base, "Explain the overall infrastructure and security architecture")
