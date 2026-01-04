# Contributing to AI Cloud Security Sandbox

Thank you for your interest in contributing to this educational cybersecurity project!

## 🎓 Project Purpose

This is an **educational project** designed to teach cloud security, vulnerability detection, and secure development practices. All contributions should align with this educational mission.

## 🤝 How to Contribute

### Reporting Issues

- Check existing issues first to avoid duplicates
- Provide clear reproduction steps
- Include environment details (OS, Docker version, etc.)
- For security vulnerabilities in the scanner modules, that's intentional! 
- For security vulnerabilities in the infrastructure/deployment, please report responsibly

### Submitting Changes

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/your-feature-name`
3. **Make your changes** following our guidelines below
4. **Test thoroughly** - ensure no regressions
5. **Commit with clear messages**: `git commit -m "Add feature: description"`
6. **Push to your fork**: `git push origin feature/your-feature-name`
7. **Open a Pull Request** with a clear description

## 📋 Contribution Guidelines

### Code Style

**Python (Backend):**
- Follow PEP 8 style guide
- Use type hints where applicable
- Add docstrings for functions and classes
- Maximum line length: 100 characters
- Use meaningful variable names

**JavaScript/React (Frontend):**
- Follow ES6+ standards
- Use functional components with hooks
- Use meaningful component and variable names
- Format with Prettier (if available)

### Security Requirements

**CRITICAL - Never Commit:**
- ❌ API keys or tokens
- ❌ Passwords or credentials
- ❌ AWS account IDs or ARNs
- ❌ Private keys or certificates
- ❌ Database connection strings with real passwords

**Always:**
- ✅ Use placeholders like `<YOUR_API_KEY>`
- ✅ Update `.env.example` if adding new environment variables
- ✅ Add sensitive patterns to `.gitignore`
- ✅ Review diffs before committing

### Testing

- Add tests for new scanner modules
- Ensure existing tests pass: `pytest backend/tests/`
- Test both Attack and Defense modes
- Verify changes work in Docker containers

### Documentation

- Update README.md if adding major features
- Add inline comments for complex logic
- Document new scanner modules in comments
- Update architecture docs if changing infrastructure

## 🔧 Development Setup

1. **Clone your fork**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/ai-sandbox.git
   cd ai-sandbox
   ```

2. **Set up backend**:
   ```bash
   cd AI_Sandbox/backend
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   cp .env.example .env  # Add your API keys
   ```

3. **Set up frontend**:
   ```bash
   cd AI_Sandbox/frontend
   npm install
   ```

4. **Run tests**:
   ```bash
   cd AI_Sandbox/backend
   pytest
   ```

## 🚫 Non-Goals

To maintain the educational value of this project, we generally **do not accept** contributions that:
-   Turn this into a full-featured production security scanner.
-   Add capabilities for real-world exploit automation beyond the sandbox.
-   Attempt to bypass cloud provider safeguards or TOS.

## 🎯 Areas for Contribution

### 🟢 Good First Issues
Look for issues labeled:
-   `good first issue`
-   `documentation`
-   `scanner-module` (adding simple checks)

### High Priority
- New security scanner modules (e.g., GraphQL testing, SAML vulnerabilities)
- Improved false positive detection
- Better AI prompt injection detection
- Enhanced documentation and tutorials

### Medium Priority
- Frontend UI/UX improvements
- Additional test coverage
- Performance optimizations
- Kubernetes security posture checks

### Low Priority
- Code refactoring
- Markdown formatting fixes
- Minor documentation improvements

## 🚫 What We Don't Accept

- Real credentials or secrets (even in test files)
- Malicious code or actual exploits
- Changes that enable real-world attacks
- Production-ready deployment configurations
- Contributions that remove educational safety controls

## 📝 Commit Message Format

Use clear, descriptive commit messages:

```
Add: WebSocket security scanner module
Fix: SQL injection false positive in login forms  
Update: README with GraphQL testing examples
Remove: Deprecated Nikto integration
Refactor: Security scanner module organization
```

## 🔒 Security Disclosure

If you discover a **real security vulnerability** in our infrastructure code (not intentional educational vulnerabilities), please:

1. **DO NOT** open a public issue
2. Email the maintainer privately (see package.json or README)
3. Provide detailed reproduction steps
4. Allow reasonable time for a fix before public disclosure

## ✅ Pull Request Checklist

Before submitting your PR, ensure:

- [ ] Code follows style guidelines
- [ ] No secrets or credentials committed
- [ ] Tests pass locally
- [ ] Documentation updated (if needed)
- [ ] Commit messages are clear
- [ ] PR description explains the change
- [ ] Only one feature/fix per PR (not multiple unrelated changes)

## 🌟 Recognition

Contributors will be recognized in:
- Repository contributors page
- Release notes (for significant contributions)
- Documentation acknowledgments

## 📞 Questions?

- Open a discussion in GitHub Discussions
- Comment on related issues
- Review existing documentation

---

**Thank you for helping make this educational project better!** 🎓

Remember: This project is for **learning**, not for malicious purposes. Always practice responsible disclosure and ethical security research.
