# Security Policy

## 🎓 Educational Project Notice

**IMPORTANT**: This project is designed for **educational purposes only** and intentionally contains security vulnerabilities for learning and training.

### ⚠️ Intended Use

This software should ONLY be used for:
- Cybersecurity education and training
- Authorized security research
- Penetration testing with proper authorization
- Controlled laboratory environments

**DO NOT:**
- Deploy to production environments
- Use with real user data
- Expose to untrusted networks
- Use without proper authorization

## 🔒 Security Considerations

### Intentional Vulnerabilities

This project contains intentional security weaknesses including:
- SQL Injection test scenarios
- XSS vulnerability demonstrations
- CSRF testing capabilities
- Exposed credential detection examples
- Weak authentication patterns (for educational purposes)

These are **by design** for educational demonstration and should not be reported as security issues.

## 🐛 Reporting Actual Security Issues

### What to Report

Please report **real** security vulnerabilities in:
- Infrastructure deployment code
- Authentication/authorization in the platform itself
- Unintended credential exposure
- Container escape vulnerabilities
- AWS infrastructure misconfigurations

### What NOT to Report

Please do NOT report:
- Intentional vulnerabilities in attack modules (these are educational)
- Security findings from scanning the vulnerable target code
- Issues that are documented as "known limitations"

## 📧 Responsible Disclosure

If you discover a **real** security vulnerability in our infrastructure or deployment code:

1. **DO NOT** open a public issue
2. **Email** the project maintainer directly (see package.json or GitHub profile)
3. **Provide** detailed steps to reproduce
4. **Allow** reasonable time (90 days) for remediation before public disclosure
5. **Include** your preferred contact method for updates

### Report Template

```
**Vulnerability Type**: [e.g., Authentication Bypass, Code Injection]

**Affected Component**: [e.g., Backend API, Kubernetes Deployment]

**Severity**: [Critical / High / Medium / Low]

**Description**: 
[Clear description of the vulnerability]

**Steps to Reproduce**:
1. [Step 1]
2. [Step 2]
3. [Step 3]

**Impact**:
[What can an attacker do?]

**Suggested Remediation**:
[Optional - your recommendations]

**Proof of Concept**:
[Code, screenshots, or logs]
```

## 🛡️ Security Best Practices

When working with this project:

### For Users

- ✅ **Always** use isolated AWS accounts
- ✅ **Always** run in containerized environments
- ✅ **Never** use real credentials in testing
- ✅ **Never** expose to public internet
- ✅ **Always** review code before deployment

### For Contributors

- ✅ **Never** commit real API keys or secrets
- ✅ **Always** use `.env.example` templates
- ✅ **Always** scan for secrets before committing (`git-secrets`, `trufflehog`)
- ✅ **Always** follow the principle of least privilege
- ✅ **Never** hardcode AWS account IDs or ARNs

## 🔐 Credential Management

### Required Secrets

This project requires:
- **Groq API Key** (for AI features)
- **Gemini API Key** (optional, for AI features)
- **AWS Credentials** (for cloud deployment)
- **Database Passwords** (for RDS)

### Secure Storage

Store these using:
- **Local Development**: `.env` files (gitignored)
- **AWS Deployment**: AWS Secrets Manager or Kubernetes Secrets
- **CI/CD**: GitHub Secrets or encrypted environment variables

### Never Store In

- ❌ Git repository (even in history)
- ❌ Docker images
- ❌ CloudFormation templates
- ❌ Kubernetes ConfigMaps (use Secrets instead)
- ❌ Documentation or README files

## 🔄 Security Updates

We will:
- Address reported infrastructure vulnerabilities within 90 days
- Update dependencies with known CVEs monthly
- Document changes in CHANGELOG.md
- Notify users of critical security updates via GitHub releases

## 📚 Security Resources

### Learn More About Security

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [AWS Security Best Practices](https://aws.amazon.com/security/best-practices/)
- [Kubernetes Security](https://kubernetes.io/docs/concepts/security/)

### Security Tools

- **Secret Scanning**: `git-secrets`, `trufflehog`, `gitleaks`
- **Dependency Scanning**: `npm audit`, `pip-audit`, `Snyk`
- **Container Scanning**: `trivy`, `Clair`, `Anchore`

## ⚖️ Legal Disclaimer

By using this software, you acknowledge:
- This is educational software with intentional vulnerabilities
- You will only use it in authorized, controlled environments
- You are responsible for ensuring compliance with all applicable laws
- Unauthorized access to computer systems is illegal
- The authors are not liable for misuse of this software

---

## 📞 Contact

For security concerns, contact:
- Create a GitHub Discussion (for general questions)
- Email maintainer directly (for sensitive security issues)

**Last Updated**: December 2024
