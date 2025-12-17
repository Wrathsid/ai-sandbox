# AI Sandbox

A comprehensive cloud deployment project for an AI-powered vulnerable code sandbox environment.

## Overview

This repository contains a complete cloud deployment setup for an AI Sandbox application, including:

- **Backend**: Flask API with AI safety filters
- **Frontend**: React + Tailwind UI
- **Infrastructure**: AWS EKS, RDS, S3, ECR, CloudFormation
- **Kubernetes**: Complete K8s manifests for deployment
- **Documentation**: Comprehensive deployment and shutdown guides

## Repository Structure

```
.
├── AI_Sandbox/          # Main application code
│   ├── backend/         # Flask backend API
│   ├── frontend/        # React frontend
│   ├── k8s/             # Kubernetes manifests
│   ├── scripts/         # Deployment scripts
│   └── docs/            # Project documentation
├── COMPLETE_DEPLOYMENT_GUIDE.md  # Full deployment instructions
├── SHUTDOWN_GUIDE.md             # Infrastructure shutdown guide
└── DEPLOYMENT_URLS.md            # Deployment URLs reference
```

## Quick Start

### 🔐 Security Setup (IMPORTANT - Do This First!)

**Before running this application, you must configure environment variables:**

1. **Create `.env` file**:
   ```powershell
   cd AI_Sandbox/backend
   Copy-Item .env.example .env
   notepad .env  # Add your actual credentials
   ```

2. **Get AWS credentials**: See [SECURITY_SETUP.md](SECURITY_SETUP.md) for instructions on:
   - Creating a new IAM user with proper permissions
   - Rotating compromised credentials
   - Setting up environment variables securely

3. **Never commit credentials**: The `.env` file is gitignored. Never commit actual credentials to version control.

For complete setup instructions, see:
- [**SECURITY_SETUP.md**](SECURITY_SETUP.md) - **READ THIS FIRST!**
- [AI_Sandbox README](AI_Sandbox/README.md) - Application setup
- [COMPLETE_DEPLOYMENT_GUIDE.md](COMPLETE_DEPLOYMENT_GUIDE.md) - Full deployment

## Documentation

- [Complete Deployment Guide](COMPLETE_DEPLOYMENT_GUIDE.md) - Step-by-step deployment instructions
- [Shutdown Guide](SHUTDOWN_GUIDE.md) - How to shut down infrastructure
- [Deployment URLs](DEPLOYMENT_URLS.md) - Reference for deployed service URLs
- [Attack Scenarios Guide](ATTACK_SCENARIOS_GUIDE.md) - Security testing scenarios

## Security Warning

⚠️ **This project intentionally contains vulnerabilities for educational purposes.**
**ONLY run in isolated local development environments or dedicated test cloud accounts. NEVER deploy to production.**

## License

See individual files for license information.

