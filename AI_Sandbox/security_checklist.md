# Part 4: Security Checklist

| ID | Category | Check Item | Status | Notes |
|----|----------|------------|--------|-------|
| 1 | Input Validation | Are malicious prompts (SSRF, Injection) blocked? | [!] | Vulnerable to SSRF (PoC confirmed). |
| 2 | Input Validation | Does the API handle malformed JSON gracefully? | [x] | Returns 400 Bad Request. |
| 3 | Authentication | Are sensitive endpoints protected? | [!] | `/api/v1/prompt` is public. No Auth required. |
| 4 | CORS | Is CORS configured to allow only specific origins? | [!] | `Access-Control-Allow-Origin: *` (Wildcard). |
| 5 | Error Handling | Do error messages leak stack traces or internal paths? | [!] | Missing Content-Type triggers 500 Server Error. |
| 6 | HTTP Hardening | Are unused HTTP methods (PUT, DELETE) disabled? | [x] | Returns 405 Method Not Allowed. |
| 7 | Rate Limiting | Is there rate limiting to prevent flooding? | [x] | Configured in app (20/min). |
| 8 | Infrastructure | Are unnecessary ports closed on the ALB? | [x] | Only Port 80 is open. |
| 9 | Infrastructure | Are internal services (metadata) accessible? | [x] | Nmap found no direct exposure. |
| 10 | Headers | Are security headers (HSTS, X-Frame-Options) present? | [!] | Missing HSTS, CSP, X-Frame-Options. |
| 11 | Encryption | Is traffic encrypted? | [!] | Port 443 (HTTPS) is CLOSED. Traffic is cleartext. |
