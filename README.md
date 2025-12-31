# AI Cloud Security Sandbox

> **Educational cybersecurity platform for exploring cloud vulnerabilities in a controlled AWS environment with AI-powered security analysis**

[![AWS](https://img.shields.io/badge/AWS-EKS%20%7C%20RDS%20%7C%20S3-orange)](https://aws.amazon.com)
[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://www.python.org)
[![React](https://img.shields.io/badge/React-18-61DAFB)](https://reactjs.org)
[![License](https://img.shields.io/badge/License-Educational-green)](LICENSE)

---

## 📖 Project Overview

The **AI Cloud Security Sandbox** is a comprehensive cybersecurity learning platform that combines real-world vulnerability testing with AI-powered insights. This project demonstrates the deployment of a containerized security scanner on AWS infrastructure while maintaining educational safety controls.

### Problem Statement

Security professionals need hands-on experience with:
- Real vulnerability detection and exploitation techniques
- Cloud infrastructure security assessment
- Penetration testing methodologies
- Security tool integration and automation

### Solution

A full-stack application providing:
- **Attack Mode**: Active security scanning (SQL injection, XSS, CSRF, SSRF, etc.)
- **Defense Mode**: Passive security posture assessment
- **AI Integration**: Natural language explanations of vulnerabilities
- **Cloud-Native**: Fully containerized AWS deployment with Kubernetes orchestration

---

## ✨ Key Features

### Security Scanner
- **20+ Attack Modules**: SQLi, XSS, CSRF, SSRF, JWT analysis, CORS testing, and more
- **Dual Modes**: Attack (active exploitation) and Defense (passive analysis)
- **Intensity Levels**: Passive, Active, Aggressive scanning profiles
- **Real-Time Results**: Live vulnerability findings with proof-of-concept data

### AI-Powered Analysis
- **Natural Language Queries**: Ask questions about security findings
- **Infrastructure Awareness**: Context-aware responses using architecture documentation
- **Vulnerability Explanations**: AI-generated remediation guidance

### Cloud Infrastructure
- **AWS EKS**: Kubernetes cluster for container orchestration
- **RDS PostgreSQL**: Managed database for persistent storage
- **S3 Storage**: Artifact and log storage
- **ECR**: Private Docker registry
- **Application Load Balancer**: External traffic management
- **CloudTrail**: Comprehensive API audit logging
- **GuardDuty**: AI-powered threat detection and security monitoring

### Developer Features
- **CI/CD Pipeline**: GitHub Actions for automated deployment
- **Docker Multi-Stage Builds**: Optimized container images
- **Health Monitoring**: Kubernetes health checks and readiness probes
- **Logging**: Centralized logging with FluentBit

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     AWS Cloud (EKS Cluster)                  │
│                                                              │
│  ┌──────────────┐         ┌──────────────┐                 │
│  │   Frontend   │         │   Backend    │                 │
│  │   (React)    │◄────────┤   (Flask)    │                 │
│  │   NGINX      │         │   Gunicorn   │                 │
│  └──────┬───────┘         └──────┬───────┘                 │
│         │                         │                          │
│         │   API Calls             │ SQL Queries             │
│         ▼                         ▼                          │
│  ┌──────────────────────────────────────┐                  │
│  │    Application Load Balancer         │                  │
│  └──────────────────────────────────────┘                  │
│                                                              │
└──────────────────┬───────────────────────┬──────────────────┘
                   │                        │
         ┌─────────▼────────┐    ┌─────────▼────────┐
         │  RDS PostgreSQL  │    │    S3 Bucket     │
         │  (Database)      │    │  (Artifacts)     │
         └──────────────────┘    └──────────────────┘
```

### Components

**Frontend Tier:**
- React 18 with Tailwind CSS
- NGINX web server (Alpine Linux)
- Multi-stage Docker build for optimized size

**Backend Tier:**
- Flask REST API with Gunicorn WSGI server
- Security scanner engine with 20+ modules
- AI client integration (Groq/Gemini)
- Python 3.11 on Debian Slim

**Data Tier:**
- PostgreSQL database (AWS RDS)
- S3 bucket for log storage and artifacts
- Kubernetes ConfigMaps and Secrets

**Orchestration:**
- Kubernetes deployments and services
- Health checks and liveness probes
- Network policies and RBAC

---

## 🛠️ Technology Stack

### Backend
- **Language**: Python 3.11
- **Framework**: Flask 3.0
- **WSGI Server**: Gunicorn
- **Database ORM**: SQLAlchemy
- **HTTP Client**: Requests, urllib3
- **AWS SDK**: Boto3
- **AI APIs**: Groq (LLaMA 3.3), Google Gemini

### Frontend
- **Framework**: React 18
- **Styling**: Tailwind CSS 3
- **Build Tool**: Create React App + Webpack
- **HTTP Client**: Axios
- **Web Server**: NGINX (Alpine)

### Infrastructure
- **Cloud Provider**: AWS
- **Container Orchestration**: Kubernetes (EKS)
- **Database**: PostgreSQL 14 (RDS)
- **Storage**: S3
- **Container Registry**: ECR
- **Load Balancing**: Application Load Balancer
- **IaC**: CloudFormation

### DevOps
- **CI/CD**: GitHub Actions
- **Containerization**: Docker (multi-stage builds)
- **Deployment**: kubectl, AWS CLI
- **Monitoring**: CloudWatch, FluentBit

---

## 🚀 Setup & Deployment

### Prerequisites

- **AWS Account** with appropriate permissions (EKS, RDS, S3, ECR)
- **Docker Desktop** (for local builds)
- **AWS CLI** v2 configured with credentials
- **kubectl** configured for EKS cluster
- **Node.js** 18+ (for frontend development)
- **Python** 3.11+ (for backend development)

### Local Development Setup

1. **Clone the Repository**
   ```bash
   git clone https://github.com/<YOUR_USERNAME>/ai-sandbox.git
   cd ai-sandbox/AI_Sandbox
   ```

2. **Configure Environment Variables**
   ```bash
   # Backend
   cd backend
   cp .env.example .env
   # Edit .env with your API keys and database credentials
   
   # Frontend  
   cd ../frontend
   cp .env.example .env
   # Edit .env with your backend API URL
   ```

3. **Install Dependencies**
   ```bash
   # Backend
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   
   # Frontend
   cd ../frontend
   npm install
   ```

4. **Run Locally**
   ```bash
   # Backend (Terminal 1)
   cd backend
   python app.py
   
   # Frontend (Terminal 2)
   cd frontend
   npm start
   ```

### AWS Deployment

> **Note**: Full deployment instructions are in [`COMPLETE_DEPLOYMENT_GUIDE.md`](COMPLETE_DEPLOYMENT_GUIDE.md)

**Quick Deploy via CloudShell:**

1. Upload code to AWS CloudShell
2. Set environment variables:
   ```bash
   export AWS_REGION=<YOUR_REGION>
   export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
   ```

3. Build and push Docker images:
   ```bash
   # Login to ECR
   aws ecr get-login-password --region $AWS_REGION | \
     docker login --username AWS --password-stdin \
     $ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com
   
   # Build & push (see COMPLETE_DEPLOYMENT_GUIDE.md for full script)
   ```

4. Deploy to EKS:
   ```bash
   kubectl apply -f k8s/
   ```

### Configuration Files

**Important**: Never commit files with real credentials!

- `k8s/config-secrets.yaml` - Template with placeholders for secrets
- `backend/.env.example` - Example environment variables
- See `.gitignore` for excluded sensitive files

---

## ⚠️ Security & Safety Notes

### **CRITICAL: Educational Use Only**

This application **intentionally contains security vulnerabilities** for educational purposes:

- **DO NOT** deploy to production environments
- **DO NOT** use with real user data
- **DO NOT** expose to untrusted networks
- **DO NOT** deploy without proper AWS account isolation

### Recommended Safe Usage

✅ **Isolated AWS accounts** (separate from production)
✅ **Local development environments** with Docker
✅ **Controlled lab environments** with network segmentation
✅ **Authorized penetration testing** only

### Security Features

- AI safety filters for prompt injection detection
- Input sanitization to prevent credential leakage in logs
- Kubernetes NetworkPolicies for pod isolation
- RBAC controls for service account permissions

### Responsible Disclosure

This project is designed for:
- Cybersecurity education and training
- Authorized security research
- Penetration testing skill development

Always obtain proper authorization before testing against any system.

---

## 🐛 Known Limitations

### Current Limitations

1. **False Positives**: Some scanners may report findings that require manual verification
2. **Container Environment**: Port scanning disabled due to container network limitations
3. **Performance**: Aggressive scans may trigger rate limiting on target services
4. **Browser Compatibility**: Best viewed in modern Chrome/Firefox
5. **AWS Costs**: Running infrastructure incurs AWS charges (see cost optimization guide)

### Disabled Features

- **Deep Packet Inspection**: Produces subjective findings
- **API Fuzzing** (default off): High false positive rate
- **Subdomain Enumeration**: Flags all discovered subdomains as issues
- **Nikto/Nmap**: Removed due to simulated results in containerized environment

---

## 🔮 Future Improvements

### Planned Enhancements

- [ ] Support for SAML/OAuth vulnerability testing
- [ ] GraphQL security scanner module
- [ ] Container escape detection
- [ ] Kubernetes security posture assessment
- [ ] WebSocket security testing
- [ ] Report export (PDF/HTML)
- [ ] Scan scheduling and automation
- [ ] Multi-target scan comparison
- [ ] Integration with OWASP ZAP/Burp Suite
- [ ] Custom payload library management

### Infrastructure Improvements

- [ ] Terraform/CDK migration from CloudFormation
- [ ] Multi-region deployment support
- [ ] Cost optimization with Fargate Spot
- [ ] Enhanced monitoring with Prometheus/Grafana
- [ ] Automated backup and disaster recovery

---

## 📚 Documentation

### Project Documentation

- **[Complete Deployment Guide](COMPLETE_DEPLOYMENT_GUIDE.md)** - Step-by-step AWS deployment
- **[Security Architecture](AI_Sandbox/backend/SECURITY_ARCHITECTURE.md)** - Detailed architecture documentation
- **[Attack Scenarios Guide](ATTACK_SCENARIOS_GUIDE.md)** - Security testing scenarios
- **[Shutdown Guide](SHUTDOWN_GUIDE.md)** - Infrastructure shutdown procedures

### Additional Resources

- **API Documentation**: See `backend/README.md`
- **Frontend Guide**: See `frontend/README.md`
- **Kubernetes Manifests**: See `k8s/` directory

---

## 🤝 Contributing

This is an educational project. Contributions are welcome for:
- Bug fixes and improvements
- New security scanner modules
- Documentation enhancements
- Test coverage improvements

Please ensure all contributions:
- Do not include real credentials or secrets
- Follow Python PEP 8 and JavaScript ES6 standards
- Include appropriate tests
- Update documentation as needed

---

## 📄 License

This project is for **educational purposes only**. See individual files for specific license information.

### Disclaimer

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND. The authors and contributors are not responsible for any misuse of this software. Users are solely responsible for ensuring they have proper authorization before conducting any security testing.

---

## 🙏 Acknowledgments

- OWASP for security testing methodologies
- AWS for cloud infrastructure platform
- Groq for AI API access
- Security research community for vulnerability research

---

## 📧 Contact

For questions about this educational project, please create an issue in the repository.

**Please follow responsible disclosure practices.**
