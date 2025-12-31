# Pull Request

## 📋 Description

Briefly describe what this PR does and why.

Fixes #(issue number)

## 🎯 Type of Change

- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update
- [ ] Code refactoring
- [ ] Security fix
- [ ] Performance improvement

## 🧪 Testing

Describe the tests you ran to verify your changes:

- [ ] Tested locally with Docker Compose
- [ ] Tested in Kubernetes environment
- [ ] Ran unit tests (`pytest`)
- [ ] Manually tested in browser
- [ ] Tested AWS deployment
- [ ] Other: ___________

## ✅ Checklist

**Code Quality:**
- [ ] My code follows the project's style guidelines
- [ ] I have performed a self-review of my code
- [ ] I have commented my code, particularly in hard-to-understand areas
- [ ] My changes generate no new warnings or errors

**Security:**
- [ ] No real credentials, API keys, or secrets are committed
- [ ] Sensitive values use placeholders (e.g., `<YOUR_API_KEY>`)
- [ ] `.env.example` updated if new environment variables added
- [ ] No AWS account IDs or ARNs hardcoded

**Documentation:**
- [ ] I have updated the documentation accordingly
- [ ] I have updated README.md if needed
- [ ] Code comments are clear and helpful

**Testing:**
- [ ] I have added tests that prove my fix/feature works
- [ ] New and existing tests pass locally
- [ ] I have tested in both Attack and Defense modes (if applicable)

**Git:**
- [ ] My commit messages are clear and descriptive
- [ ] This PR focuses on a single feature/fix (not multiple unrelated changes)
- [ ] I have rebased/merged from main to resolve conflicts

## 📸 Screenshots (if applicable)

Add screenshots to show UI changes or new features.

## 🔗 Related Issues

Link any related issues or PRs:
- Closes #___
- Related to #___
- Depends on #___

## 📝 Additional Notes

Any additional information reviewers should know:
- Breaking changes and migration steps
- Performance implications
- Security considerations
- Future improvements

## 🎓 Educational Value (for new modules)

If adding a new security scanner module, describe:
- What vulnerability it demonstrates
- What learners will understand from it
- Example attack scenarios it covers
