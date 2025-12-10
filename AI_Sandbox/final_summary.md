# Part 5: Security Analysis Summary

## 1. What is Pen Testing?
Penetration Testing (Pen Testing) is a simulated cyberattack against your computer system to check for exploitable vulnerabilities. In this project, we performed a "Black Box" test where we had no prior knowledge of the internal code (initially) and tested the system from the outside.

## 2. Why Burp Suite?
Burp Suite is a proxy tool that sits between the user's browser and the web server. It allows us to:
-   **Intercept** traffic to see exactly what data is being sent.
-   **Modify** requests on-the-fly to test for security flaws (like changing a user ID or injecting malicious code).
-   **Repeat** requests to test different payloads quickly.

## 3. Nmap Findings
We used Nmap to scan the Application Load Balancer (ALB).
-   **Open Ports**: [List Ports, e.g., 80 (HTTP)]
-   **Services**: [List Services]
-   **Exposure**: The ALB exposes only the necessary web ports, minimizing the attack surface.

## 4. Burp Suite Analysis
We captured traffic between the frontend (S3 website) and the backend (ALB).
-   **Key Endpoints Identified**: `/api/v1/prompt`, `/api/v1/jobs`.
-   **Data Flow**: JSON payloads are sent via POST requests.

## 5. Vulnerabilities & Misconfigurations
-   **SSRF (Server-Side Request Forgery)**: [Discuss if the SSRF PoC worked or was blocked].
-   **Input Validation**: [Discuss how the system handled malformed JSON or XSS payloads].
-   **Error Messages**: [Did the system leak stack traces?].

## 6. Attack Attempts
-   **XSS**: Attempted `<script>alert(1)</script>`. Result: [Blocked/Reflected].
-   **Malformed JSON**: Sent invalid JSON. Result: [400 Bad Request].
-   **Invalid IDs**: Requested `/api/v1/logs/fake`. Result: [404 Not Found].

## 7. Recommendations
1.  **Implement stricter input validation** to catch malicious prompts earlier.
2.  **Restrict CORS** to only allow the specific S3 bucket origin.
3.  **Ensure WAF (Web Application Firewall)** is enabled on the ALB to block common attacks.
4.  **Disable unused HTTP methods** (PUT, DELETE) if not needed.
