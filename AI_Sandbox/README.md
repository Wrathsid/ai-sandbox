# 🛡️ AI Security Sandbox - Educational Cybersecurity Platform

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![React](https://img.shields.io/badge/react-18.0+-61DAFB.svg)](https://reactjs.org/)

> ⚠️ **EDUCATIONAL PURPOSE ONLY** - This platform intentionally contains vulnerabilities for learning. **NEVER deploy to production environments.**

## 🎯 Overview

AI Security Sandbox is a comprehensive cybersecurity education platform that combines:

- **🔴 Red Team Tools**: Professional-grade security scanner with 30+ attack modules
- **🔵 Blue Team Defense**: Real-time threat detection and mitigation strategies  
- **🤖 AI-Powered Analysis**: Groq LLM integration for security posture assessment
- **📊 AWS Cloud Integration**: Real-world cloud security scenarios on AWS infrastructure
- **🎓 Hands-On Learning**: Interactive environment for penetration testing education

Perfect for cybersecurity students, educators, and professionals looking to practice offensive and defensive security techniques in a controlled environment.

---

## ✨ Key Features

### 🎯 Security Scanner (Red Team)
Professional penetration testing toolkit with **30+ attack modules**:

#### **OWASP Top 10 Coverage**
- ✅ SQL Injection (Error-based, Boolean-blind, Time-based)
- ✅ Cross-Site Scripting (Reflected, Stored, DOM-based)
- ✅ Broken Access Control
- ✅ Server-Side Request Forgery (SSRF)
- ✅ Security Misconfiguration
- ✅ Insecure Deserialization
- ✅ XML External Entities (XXE)
- ✅ CSRF Protection Testing

#### **Advanced Attack Modules**
- 🔍 **Reconnaissance**: Subdomain enumeration, port scanning, certificate intel
- 🗂️ **Directory Bruteforce**: DirBuster-style discovery (60+ common paths)
- 🔐 **Authentication**: JWT analysis, auth bypass, session hijacking
- ☁️ **AWS-Specific**: IAM privilege escalation, S3 vulnerabilities, metadata SSRF
- 🌐 **Network**: Deep packet inspection (DPI), API fuzzing
- 🛡️ **Security Headers**: Comprehensive header analysis (CSP, HSTS, etc.)
- 🔒 **SSL/TLS**: Certificate validation, protocol weakness detection

#### **Three Scan Intensity Levels**
- **Low (Passive)**: Non-intrusive reconnaissance (~50-150 findings)
- **Medium (Active)**: Moderate testing with common exploits (~150-400 findings)
- **High (Aggressive)**: Comprehensive penetration testing (500+ findings)

### 🔵 Defense Mode (Blue Team)
- Real-time vulnerability assessment
- Security posture scoring  
- Threat intelligence integration
- Defensive recommendations
- Compliance reporting

### 🤖 AI Integration
- Security analysis powered by Groq LLaMA 3
- Automated vulnerability correlation
- Natural language security reports
- Context-aware recommendations

### 📄 Executive Reporting
- **Instant PDF Export**: Generate professional security reports directly in the browser.
- **Client-Side Generation**: Privacy-focused; no sensitive scan data is stored on servers or logged.
- **Detailed Metrics**: Includes severity breakdown, vulnerability descriptions, and remediation status.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    React Frontend                       │
│  (Security Scanner UI + AI Console + Network Diagram)   │
└─────────────────┬───────────────────────────────────────┘
                  │
                  │ HTTPS/WSS
                  │
┌─────────────────▼───────────────────────────────────────┐
│               Flask Backend API                         │
│  ┌──────────────┬─────────────────┬──────────────────┐ │
│  │ Scanner Core │ AI Assistant    │ Attack Modules   │ │
│  │ (Async Jobs) │ (Groq LLM)      │ (30+ Modules)    │ │
│  └──────────────┴─────────────────┴──────────────────┘ │
└──────┬────────────────────┬─────────────────────────┬──┘
       │                    │                         │
       ▼                    ▼                         ▼
┌─────────────┐    ┌──────────────┐        ┌───────────────┐
│  PostgreSQL │    │ Groq API     │        │ Target Sites  │
│  (Scan DB)  │    │ (AI Analysis)│        │ (Your Sites)  │
└─────────────┘    └──────────────┘        └───────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- **Docker & Docker Compose** (recommended)
- **Python 3.9+** (for local development)
- **Node.js 16+** (for frontend development)
- **Groq API Key** - Get free at [console.groq.com](https://console.groq.com)

### 1️⃣ Clone & Setup

```bash
# Clone repository
git clone https://github.com/yourusername/ai-security-sandbox.git
cd ai-security-sandbox/AI_Sandbox

# Copy environment template
cp backend/.env.example backend/.env

# Edit backend/.env and add your Groq API key:
# GROQ_API_KEY=<your-groq-api-key-here>
```

### 2️⃣ Start with Docker (Recommended)

```bash
# Build and start all services
docker-compose up --build

# Frontend: http://localhost:3000
# Backend API: http://localhost:5000
```

### 3️⃣ Or Run Locally

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py

# Frontend (new terminal)
cd frontend
npm install
npm start
```

### 4️⃣ Run Your First Scan

1. Open http://localhost:3000
2. Navigate to **Security Scanner**
3. Enter a target URL (use your own site or test site)
4. Select scan mode: **Attack** or **Defense**
5. Choose intensity: **Low**, **Medium**, or **High**
6. Click **Initialize Scan**
7. View real-time results with detailed findings!

---

## 📚 Usage Examples

### Example 1: Basic Vulnerability Scan

```bash
curl -X POST http://localhost:5000/api/v1/scanner/scan \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://your-test-site.com",
    "mode": "attack",
    "intensity": "active",
    "confirmed": true
  }'
```

### Example 2: AWS Security Assessment

```bash
curl -X POST http://localhost:5000/api/v1/scanner/scan \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://your-app.us-east-1.elb.amazonaws.com",
    "mode": "attack",
    "intensity": "aggressive",
    "deep_packet_inspection": true,
    "api_fuzzing": true,
    "confirmed": true
  }'
```

### Example 3: Defense Mode Audit

```bash
curl -X POST http://localhost:5000/api/v1/scanner/scan \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://your-production-site.com",
    "mode": "defense",
    "confirmed": true
  }'
```

---

## 🔧 Configuration

### Environment Variables

Create `backend/.env` with:

```env
# Required
GROQ_API_KEY=gsk_your_groq_api_key_here

# Optional
DATABASE_URL=postgresql://user:pass@localhost/scanner_db
REDIS_URL=redis://localhost:6379
FLASK_ENV=development
PORT=5000
```

### Scan Intensity Tuning

Modify payload counts in attack modules:
- `backend/attack_modules/sql_injection.py`
- `backend/attack_modules/xss_detector.py`
- `backend/attack_modules/sensitive_files.py`

---

## 🛠️ Attack Modules Reference

### Module Categories

| Category | Modules | Description |
|----------|---------|-------------|
| **Injection** | SQL Injection, XSS, XXE, Template Injection | Test for injection vulnerabilities |
| **Authentication** | Auth Bypass, JWT Analysis, Session Hijacking | Authentication and session security |
| **Access Control** | Broken Access Control, IDOR | Authorization testing |
| **AWS Security** | Credential Exfiltration, IAM Escalation, S3 Scan | Cloud-specific attacks |
| **Network** | Port Scanner, Subdomain Enum, SSL/TLS Analysis | Infrastructure reconnaissance |
| **Misconfiguration** | Security Headers, CORS, Directory Listing | Common misconfigurations |

### Recently Fixed (v1.2.0)

✅ **Scanner Intensity Bug** - Fixed inverted logic where Low scans found MORE vulnerabilities than Medium scans. All modules now properly scale: Low < Medium < High.

Affected modules:
- `sql_injection.py` 
- `xss_detector.py`
- `sensitive_files.py`
- `ssrf_detector.py`
- `directory_bruteforce.py`

See [CHANGELOG.md](CHANGELOG.md) for full details.

---

## 📊 API Reference

### Scanner Endpoints

#### **POST** `/api/v1/scanner/scan`
Start a new security scan.

**Request:**
```json
{
  "url": "https://target.com",
  "mode": "attack",
  "intensity": "active",
  "deep_packet_inspection": false,
  "api_fuzzing": false,
  "confirmed": true
}
```

**Response:**
```json
{
  "scan_id": "scan_abc123",
  "status": "pending",
  "message": "Scan initiated successfully"
}
```

#### **GET** `/api/v1/scanner/status/{scan_id}`
Get scan progress.

#### **GET** `/api/v1/scanner/results/{scan_id}`
Retrieve completed scan results with findings categorized by severity.

---

## 🧪 Testing

```bash
# Run all backend tests
cd backend
pytest tests/ -v

# Test specific module
pytest tests/test_scanner.py::test_sql_injection -v

# Generate coverage report
pytest --cov=. --cov-report=html
```

---

## 📦 Project Structure

```
AI_Sandbox/
├── backend/
│   ├── app.py                     # Flask application
│   ├── security_scanner.py        # Core scanner engine
│   ├── attack_modules/            # 30+ attack modules
│   │   ├── sql_injection.py
│   │   ├── xss_detector.py
│   │   ├── aws_scanner.py
│   │   └── ... (27 more)
│   ├── ai_client.py               # Groq AI integration
│   ├── db.py                      # Database models
│   └── tests/                     # Unit tests
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── SecurityScanner.jsx
│       │   ├── NetworkDiagram.jsx
│       │   └── LiveConsole.jsx
│       └── App.jsx
├── k8s/                           # Kubernetes manifests (AWS EKS)
├── docs/                          # Documentation
└── docker-compose.yml
```

---

## 🔒 Security Considerations

### ⚠️ Intentional Vulnerabilities

This platform contains **educational vulnerabilities** for learning purposes:

1. **No input sanitization** in certain endpoints (for demo)
2. **Weak authentication** mechanisms (educational)
3. **Verbose error messages** exposing internals
4. **Disabled CSRF protection** in some routes

**See [SECURITY.md](docs/SECURITY.md) for:**
- Complete vulnerability list
- Exploitation examples
- Remediation guidelines

### 🛡️ Hardening for Production

**NEVER deploy as-is!** To harden:

1. Enable rate limiting on all endpoints
2. Implement proper authentication (OAuth 2.0, JWT)
3. Sanitize all user inputs
4. Enable CSRF tokens
5. Use environment-based secrets management
6. Enable SSL/TLS with valid certificates
7. Implement Web Application Firewall (WAF)
8. Regular dependency updates: `pip audit`

---

## 🤝 Contributing

We welcome contributions! Areas of focus:

- 🆕 New attack modules (e.g., GraphQL testing, WebSocket attacks)
- 🐛 Bug fixes and performance improvements
- 📚 Documentation enhancements
- 🧪 Additional test coverage
- 🎨 UI/UX improvements

**Contribution Guidelines:**

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make changes and test thoroughly
4. Commit with clear messages: `git commit -m "Add: New XXE attack module"`
5. Push and create a Pull Request

---

## 📖 Learning Resources

### For Students
- [OWASP Testing Guide](https://owasp.org/www-project-web-security-testing-guide/)
- [PortSwigger Web Security Academy](https://portswigger.net/web-security)
- [HackTheBox](https://www.hackthebox.com/)

### For Educators
- [Teaching Guide](docs/TEACHING_GUIDE.md) - Lesson plans and labs
- [Lab Scenarios](docs/LAB_SCENARIOS.md) - Hands-on exercises
- [Assessment Rubrics](docs/ASSESSMENT.md) - Grading guidelines

---

## 🐛 Troubleshooting

### Backend won't start
```bash
# Check logs
docker-compose logs backend

# Verify environment variables
cat backend/.env | grep GROQ_API_KEY
```

### Frontend can't connect
- Verify backend is running: `curl http://localhost:5000/health`
- Check CORS settings in `backend/app.py`
- Clear browser cache and reload

### Scan fails immediately
- Ensure target URL is accessible
- Check firewall rules aren't blocking scanner
- Review logs: `docker-compose logs -f backend`

---

## 📝 Recent Updates

### Version 1.2.0 (Dec 2024)
✅ Fixed scanner intensity bug (Low/Medium/High scaling)  
✅ Enhanced AWS security modules  
✅ Improved error handling and logging  
✅ Updated dependencies (security patches)

### Version 1.1.0 (Nov 2024)
✅ Added Deep Packet Inspection module  
✅ Integrated Groq AI for analysis  
✅ New Defense Mode with posture scoring  
✅ Real-time progress tracking

---

## 📄 License

MIT License - **Educational Use Only**

```
Copyright (c) 2024 AI Security Sandbox Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software for EDUCATIONAL purposes only...
```

See [LICENSE](LICENSE) for full text.

---

## ⚖️ Legal Disclaimer

**READ CAREFULLY BEFORE USE:**

1. This software is for **EDUCATIONAL PURPOSES ONLY**
2. Only scan systems **you own** or have **explicit written permission** to test
3. Unauthorized scanning is **ILLEGAL** and may result in criminal prosecution
4. Users are **solely responsible** for compliance with all applicable laws
5. Maintainers assume **NO LIABILITY** for misuse of this software

**By using this software, you acknowledge and agree to these terms.**

---

## 🙏 Acknowledgments

- [OWASP](https://owasp.org/) - Web security standards and guidelines
- [Groq](https://groq.com/) - High-performance LLM inference
- [PortSwigger](https://portswigger.net/) - Security research and tools
- [HackerOne](https://hackerone.com/) - Bug bounty best practices

---

## 📧 Support

- 📖 **Documentation**: [docs/](docs/)
- 🐛 **Issues**: [GitHub Issues](https://github.com/yourusername/ai-security-sandbox/issues)
- 💬 **Discussions**: [GitHub Discussions](https://github.com/yourusername/ai-security-sandbox/discussions)
- 📧 **Email**: security@yourdomain.com

---

<div align="center">
  
**⭐ Star this repo if you find it useful!**

Built with ❤️ for cybersecurity education

</div>
