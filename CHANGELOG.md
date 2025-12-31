# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- GitHub templates for issues and pull requests
- SECURITY.md with responsible disclosure policy
- CONTRIBUTING.md with contribution guidelines
- MIT License with educational use disclaimer

### Changed
- README.md rewritten with professional structure for academic evaluation
- All API keys and credentials replaced with placeholders

### Security
- Sanitized all secrets from config-secrets.yaml
- Updated .gitignore to exclude sensitive files
- Created .env.example templates
- Removed hardcoded credentials from documentation

---

## [1.0.0] - 2024-12-31

### Added
- Initial release of AI Cloud Security Sandbox
- 20+ security scanner modules (SQLi, XSS, CSRF, SSRF, etc.)
- Attack and Defense modes
- AI-powered vulnerability explanations (Groq/Gemini integration)
- AWS EKS deployment with CloudFormation templates
- Docker and Kubernetes support
- Real-time scan progress tracking
- Security posture scoring
- False positive detection
- Scan result caching
- Comprehensive documentation

### Security
- Input sanitization for AI prompts
- Credential redaction in logs
- Rate limiting on API endpoints
- Kubernetes RBAC policies
- Network isolation in containers

### Infrastructure
- AWS EKS cluster configuration
- RDS PostgreSQL database
- S3 artifact storage
- ECR container registry
- Application Load Balancer
- CloudFormation deployment automation

### Documentation
- Complete deployment guide
- Security architecture documentation
- Attack scenarios guide
- Shutdown procedures
- ECR deployment guide

---

## Version History

### Future Planned Features
- GraphQL security scanner
- WebSocket vulnerability testing
- SAML/OAuth testing modules
- Enhanced false positive detection
- PDF/HTML report generation
- Multi-region deployment
- Prometheus/Grafana monitoring

---

## Notes

- **[1.0.0]**: Initial academic project release
- All versions maintain educational purpose focus
- Security vulnerabilities in scanner modules are intentional

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for details on our development process.

## Security

See [SECURITY.md](SECURITY.md) for security policy and responsible disclosure.
