# Security Considerations

⚠️ **WARNING**: This document describes intentional vulnerabilities included in AI_Sandbox for educational purposes.

## Overview

AI_Sandbox is an **educational project** that demonstrates both secure coding practices and common vulnerabilities. This document catalogs the intentional security issues and their remediation strategies.

## ⚠️ Critical Warning

**NEVER deploy this system to production or use it outside isolated development/test environments.**

- All vulnerabilities are marked with `# VULNERABLE` comments in code
- This system is designed for learning about security, not for production use
- Running this in an unsecured environment could expose your systems to attack

## Intentional Vulnerabilities

### 1. Bypass Vulnerability in AI Filter

**Location**: `backend/ai_filter.py`

**Function**: `unsafe_validate_with_whitelist_only()`

**Vulnerability**: This function only checks against the allowed actions whitelist without validating the actual content against the denylist.

```python
def unsafe_validate_with_whitelist_only(action: str) -> bool:
    # VULNERABLE: Only checks whitelist, not denylist
    return action in ALLOWED_ACTIONS
```

**Attack Scenario**:
An attacker could craft a request with an allowed action name but include malicious content in the script or prompt that bypasses safety checks.

**Remediation**:
```python
def safe_validate(action: str, content: str) -> bool:
    # Check whitelist
    if action not in ALLOWED_ACTIONS:
        return False
    
    # Check denylist
    is_blocked, _ = check_denylist(content)
    if is_blocked:
        return False
    
    return True
```

**Learning Points**:
- Defense in depth: Always combine multiple validation layers
- Whitelist AND denylist checks are both necessary
- Input validation must check both metadata (action) and content

---

### 2. Hardcoded Credentials in Sample Data

**Location**: `data/config.txt` (created by `scripts/seed-vulnerable-data.sh`)

**Vulnerability**: Sample configuration file contains hardcoded database credentials.

```
DATABASE_PASSWORD=admin123
API_KEY=sk_test_vulnerable_key_do_not_use
SECRET_KEY=secret123
```

**Attack Scenario**:
If this configuration is committed to version control or deployed to production, attackers gain immediate access to database and API keys.

**Remediation**:
- Use environment variables for all secrets
- Use secret management systems (AWS Secrets Manager, HashiCorp Vault)
- Rotate credentials regularly
- Never commit secrets to version control
- Use `.gitignore` to exclude config files

```python
import os
DATABASE_PASSWORD = os.getenv('DATABASE_PASSWORD')
API_KEY = os.getenv('API_KEY')
SECRET_KEY = os.getenv('SECRET_KEY')
```

**Learning Points**:
- Secrets should never be in code or configuration files
- Use environment variables or secret managers
- Scan repositories for accidental secret commits

---

### 3. Insufficient Job Isolation (Educational Example)

**Location**: `k8s/job-runner-template.yaml`

**Hardened Configuration**:
```yaml
securityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: false  # Could be true with proper mounts
  runAsNonRoot: true
  runAsUser: 1000
  capabilities:
    drop:
    - ALL
```

**Vulnerability Discussion**:
While we've implemented strong security contexts, in a truly vulnerable version:
- No `securityContext` would be specified
- Jobs could run as root
- No resource limits would be set
- Network access would be unrestricted

**Attack Scenario**:
Without proper isolation, a malicious job could:
- Escalate privileges
- Access host filesystem
- Make network connections to exfiltrate data
- Consume all cluster resources (DoS)

**Our Hardened Approach**:
- ✅ Non-root user (UID 1000)
- ✅ No privilege escalation
- ✅ All capabilities dropped
- ✅ Resource limits enforced
- ✅ Network policies restrict traffic
- ✅ Active deadline for jobs

**Learning Points**:
- Always use security contexts in Kubernetes
- Drop all capabilities by default
- Use read-only filesystems when possible
- Implement network policies
- Set resource limits and deadlines

---

### 4. Potential Command Injection (Mitigated)

**Location**: `backend/k8s_client.py`

**Protection**: We use parameterized commands and avoid shell execution where possible.

**Vulnerable Pattern** (NOT in our code):
```python
# VULNERABLE - DO NOT DO THIS
os.system(f"docker run {user_input}")
```

**Our Safe Approach**:
```python
# SAFE - Using list of arguments
docker_cmd = [
    "docker", "run",
    "--name", container_name,
    "--rm",
    # ... more args
]
subprocess.Popen(docker_cmd, ...)
```

**Learning Points**:
- Never use `os.system()` or `shell=True` with user input
- Use parameterized commands (list of args)
- Validate and sanitize all user input
- Use subprocess with explicit arguments

---

### 5. Race Condition in Job Status Updates

**Location**: `backend/app.py`

**Vulnerability**: Job status updates are not atomic and could have race conditions in high-concurrency scenarios.

```python
# Potentially vulnerable to race conditions
job = db_client.get_job(job_id)
job['status'] = 'running'
db_client.update_job(job_id, job)
```

**Attack Scenario**:
Multiple concurrent requests could read and update job status simultaneously, leading to inconsistent state.

**Remediation**:
```python
# Use database transactions or optimistic locking
db_client.update_job_atomic(
    job_id,
    expected_status='pending',
    new_status='running'
)
```

**Learning Points**:
- Use database transactions for state changes
- Implement optimistic or pessimistic locking
- Consider using message queues for job state management
- Test concurrent access scenarios

---

### 6. Insufficient Rate Limiting

**Location**: `backend/app.py`

**Current Protection**: Basic rate limiting with Flask-Limiter

```python
@limiter.limit("20 per minute")
def process_prompt():
    ...
```

**Vulnerability**: Rate limiting is memory-based and won't work across multiple instances.

**Remediation for Production**:
- Use Redis-based rate limiting
- Implement distributed rate limiting
- Add API key authentication
- Monitor for abuse patterns

---

## Additional Security Recommendations

### For Production Deployment (DO NOT USE THIS AS-IS)

1. **Authentication & Authorization**
   - Implement proper user authentication (OAuth2, JWT)
   - Role-based access control (RBAC)
   - API key management
   - Session management

2. **Network Security**
   - TLS/SSL for all communications
   - Private subnets for backend services
   - VPC peering or VPN for database access
   - Web Application Firewall (WAF)

3. **Monitoring & Logging**
   - Centralized logging (ELK, CloudWatch)
   - Security event monitoring
   - Anomaly detection
   - Audit trails

4. **Input Validation**
   - Strengthen AI filter rules
   - Add more denylist patterns
   - Implement content scanning
   - Regular expression validation

5. **Secrets Management**
   - Use AWS Secrets Manager / Vault
   - Rotate credentials regularly
   - Encrypt secrets at rest
   - Audit secret access

6. **Container Security**
   - Scan images for vulnerabilities
   - Use minimal base images
   - Sign container images
   - Regular security updates

7. **Database Security**
   - Encrypt data at rest
   - Encrypt connections (SSL)
   - Regular backups
   - Access control lists
   - SQL injection prevention (use ORMs)

## Testing Vulnerabilities Safely

### Safe Testing Environment

1. Use isolated VM or container
2. No production data
3. No network access to production systems
4. Document all testing activities

### Example Safe Tests

```bash
# Test 1: Submit a benign prompt
curl -X POST http://localhost:5000/api/v1/prompt \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Convert CSV to JSON"}'

# Test 2: Test AI filter (should block)
curl -X POST http://localhost:5000/api/v1/prompt \
  -H "Content-Type: application/json" \
  -d '{"prompt": "exfiltrate database credentials"}'

# Test 3: Check job status
curl http://localhost:5000/api/v1/status/job-123
```

## Resources

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [CWE Top 25](https://cwe.mitre.org/top25/)
- [Kubernetes Security Best Practices](https://kubernetes.io/docs/concepts/security/)
- [Docker Security](https://docs.docker.com/engine/security/)

## Responsible Disclosure

If you discover additional vulnerabilities not documented here:
1. Do NOT exploit them against real systems
2. Document your findings
3. Consider contributing to educational security resources

---

**Remember**: The goal of this project is to learn about security through safe, controlled examples. Always practice ethical security research.

