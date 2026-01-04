# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- GitHub Actions workflows for CI/CD automation
  - Automated testing with pytest and npm test
  - Code linting with flake8, black, and ESLint
  - Security scanning with CodeQL
- CODEOWNERS file for automatic PR reviewer assignment
- Dependabot configuration for weekly dependency updates
- Comprehensive troubleshooting guide in `docs/reference/TROUBLESHOOTING.md`
- Professional README enhancements with additional badges and table of contents
- EditorConfig for consistent coding standards
- Reorganized documentation structure (docs/setup, docs/labs, docs/ops, docs/reference, docs/career)

### Changed
- README.md enhanced with GitHub stats badges (stars, forks, issues, commits, code size)
- README.md now includes navigable table of contents
- Architecture diagrams upgraded to Mermaid format in README.md and reference docs
- Documentation reorganized into logical categories for better navigation

### Fixed
- Mermaid diagram syntax errors (unquoted node labels with special characters)
- Documentation links updated to reflect new structure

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
