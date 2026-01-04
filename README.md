# AI Sandbox – Vulnerable Code Execution Lab (AWS)

🟢 **Project Status: Documentation & Infrastructure Complete (Maintenance Mode)**

![AWS](https://img.shields.io/badge/AWS-EKS-orange)
![Docker](https://img.shields.io/badge/Docker-Containers-blue)
![Security](https://img.shields.io/badge/Purpose-Educational%20Security-red)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![GitHub stars](https://img.shields.io/github/stars/Wrathsid/ai-sandbox?style=social)
![GitHub forks](https://img.shields.io/github/forks/Wrathsid/ai-sandbox?style=social)
![GitHub issues](https://img.shields.io/github/issues/Wrathsid/ai-sandbox)
![GitHub last commit](https://img.shields.io/github/last-commit/Wrathsid/ai-sandbox)
![Code size](https://img.shields.io/github/languages/code-size/Wrathsid/ai-sandbox)
![Tests](https://github.com/Wrathsid/ai-sandbox/workflows/Run%20Tests/badge.svg)
![Lint](https://github.com/Wrathsid/ai-sandbox/workflows/Lint%20Code/badge.svg)
![Security](https://github.com/Wrathsid/ai-sandbox/workflows/Security%20Scanning/badge.svg)

**The AI Cloud Security Sandbox is a hands-on cybersecurity lab that simulates real-world cloud security failures inside a controlled AWS environment. It enables learners to safely explore offensive and defensive security techniques, infrastructure misconfigurations, and vulnerability analysis using containerized workloads and AI-assisted explanations.**

---

## 📑 Table of Contents

- [Start Here (Recommended Reading Order)](#-start-here-recommended-reading-order)
- [Intended Audience](#-intended-audience)
- [Why This Exists](#-why-this-exists)
- [Safety & Ethical Notice](#%EF%B8%8F-safety--ethical-notice)
- [Key Features](#-key-features)
- [Documentation Hub](#-documentation-hub)
- [Architecture Overview](#-architecture-overview)
- [Repository Structure](#-repository-structure)
- [Future Roadmap](#-future-roadmap)
- [License & Governance](#%EF%B8%8F-license--governance)

---

## 🚀 Start Here (Recommended Reading Order)

If this is your first time here, follow this order to build your lab:

1. **Quick Setup** → [`docs/setup/quick-install.md`](docs/setup/quick-install.md)
2. **Full AWS Deployment** → [`docs/setup/deployment-guide.md`](docs/setup/deployment-guide.md)
3. **Architecture & Security Design** → [`docs/setup/security-setup.md`](docs/setup/security-setup.md)
4. **Hands-on Labs** → [`docs/labs/attack-scenarios.md`](docs/labs/attack-scenarios.md)
5. **Shutdown & Cost Safety** → [`docs/ops/shutdown-guide.md`](docs/ops/shutdown-guide.md)

> ⚠️ **Always read [Security & Safety Notes](docs/reference/security-considerations.md) before deploying.**

---

## 🎯 Intended Audience

*   **Cybersecurity Students** exploring cloud environments.
*   **Cloud & DevSecOps Engineers** learning infrastructure defense.
*   **Security Researchers** testing containment strategies.
*   **Academic Learners** demonstrating practical skills (GATE/University).

---

## 🧐 Why This Exists

Running untrusted code is inherently dangerous. **AI Sandbox** provides a deliberately misconfigured, isolated execution environment to help you understand:

*   **Cloud Security Failures**: How misconfigurations lead to compromise.
*   **Container Escapes**: Techniques used to break out of Docker/K8s environments.
*   **IAM Risks**: The dangers of over-privileged roles in AWS.
*   **Infrastructure Misconfigurations**: Network exposure and metadata service abuse.

> ⚖️ **Design Decision Note**
> Some tools (e.g., Nmap, Nikto, DPI) are intentionally disabled or restricted to avoid misleading results in containerized environments and to prioritize educational signal over noise.

---

## ⚠️ Safety & Ethical Notice

**This project is designed strictly for:**
*   Educational purposes
*   Security research
*   Isolated lab environments

🚫 **DO NOT** deploy in production accounts with real user data.
🚫 **DO NOT** execute real malware without strict isolation precautions.
🚫 **USE ONLY** disposable or sandbox AWS accounts.

_The authors are not responsible for misuse or damage caused by this software._
📌 **Detailed security policies, disclosure process, and credential handling are documented in [`SECURITY.md`](SECURITY.md).**

---

## ✨ Key Features

*   **Isolated Execution Engine**: Run untrusted scripts safely using ephemeral Docker containers managed by AWS EKS.
*   **Real-World Cloud Architecture**: Built on AWS with EKS, VPCs, and API Gateway – not just a local simulation.
*   **Intentional Vulnerabilities**:
    *   **Cloud Misconfigurations**: Over-permissive IAM roles, open Security Groups.
    *   **Application flaws**: SQLi, XSS, SSRF implementation for Red Team practice.
*   **Blue Team Defense Mode**: Real-time vulnerability assessment and posture scoring (Simulated Defense).
*   **Gamified Labs**: Toggle-based vulnerability levels (Low, Medium, High) to practice different attack vectors.
*   **AI-Powered Analysis**: Integrated Groq LLM to analyze security findings and suggest remediation.
*   **Comprehensive Dashboard**: React-based UI for visualizing attack paths, viewing logs, and managing scans.

---

## 📚 Documentation Hub

Everything you need to build, break, and fix.

| Section | Description | Key Links |
| :--- | :--- | :--- |
| **🚀 Setup & Deploy** | Installation, AWS config, and teardown. | [Quick Install](docs/setup/quick-install.md)<br>[Full Deployment Guide](docs/setup/deployment-guide.md)<br>[Credential Removal](docs/setup/credential-removal.md) |
| **🧪 Attack Labs** | Scenarios, prompts, and attacker tools. | [Lab Playbook](docs/labs/playbook.md)<br>[Attack Scenarios](docs/labs/attack-scenarios.md)<br>[Attack Prompts](docs/labs/attack-prompts.md) |
| **🛠️ Operations** | Maintenance, shutdown, and troubleshooting. | [Manual Shutdown](docs/ops/manual-shutdown.md)<br>[Shutdown Verification](docs/ops/shutdown-verification.md) |
| **📖 Reference** | Deep dives and developer context. | [Project Context](docs/reference/project-context.md)<br>[ChatGPT Guide](docs/reference/chatgpt-usage.md) |
| **💼 Career** | Credits and portfolio materials. | [Project Description](docs/career/project-description.md) |

---

## 🏗 Architecture Overview

The system allows users to submit scripts which are executed in isolated, monitored environments.

```mermaid
flowchart TD
    %% Define classes for styling
    classDef aws fill:#FF9900,stroke:#232F3E,color:white,font-weight:bold
    classDef sub fill:#f2f2f2,stroke:#8c8c8c,stroke-dasharray: 5 5
    classDef vpc fill:#E6F2F8,stroke:#232F3E,stroke-width:2px
    classDef db fill:#3F51B5,stroke:#333,color:white
    classDef s3 fill:#2E7D32,stroke:#333,color:white
    classDef user fill:#607D8B,stroke:#333,color:white
    classDef ext fill:#9E9E9E,stroke:#333,color:black

    User[User]:::user

    subgraph AWS_Cloud ["☁️ AWS Cloud - Region ap-southeast-1"]
        direction TB
        
        subgraph VPC ["🔒 VPC - 172.31.0.0/16"]
            
            subgraph Public_Subnet ["Public Subnet"]
                IGW["Internet Gateway"]:::aws
                NAT["NAT Gateway"]:::aws
                WAF["AWS WAF"]:::aws
                ALB["Application Load Balancer"]:::aws
            end
            
            subgraph Private_Subnet ["Private Subnet - EKS & Apps"]
                subgraph EKS_Cluster ["📦 EKS Cluster"]
                    Frontend["Frontend React+NGINX"]:::aws
                    Backend["Backend Flask+Gunicorn:5000"]:::aws
                    Workers["Attack Engine Workers"]:::aws
                    TargetApp["Target Web App"]:::aws
                end
            end

            subgraph Data_Subnet ["Database Subnet"]
                RDS[("RDS PostgreSQL:5432")]:::db
            end
        end

        CloudFront["CloudFront CDN"]:::aws
        S3_Artifacts["S3 Artifacts / Logs"]:::s3
        GuardDuty["GuardDuty / Monitoring"]:::aws
    end

    Ext_AI["External AI API - Groq LLM"]:::ext

    %% Traffic Flow Logic
    User --> CloudFront
    CloudFront --> WAF
    WAF --> ALB
    
    %% Color-coded Flows
    ALB -- "Green: Frontend Assets" --> Frontend
    ALB -- "Blue: API Traffic" --> Backend
    
    Frontend -.-> Backend
    
    Backend -- "Red: Attack Traffic" --> TargetApp
    Workers -- "Red: Scan Traffic" --> TargetApp
    
    %% Persistence
    Backend == "Black: Data Persistence" ==> RDS
    
    %% External Calls
    Backend -.-> Ext_AI
    Private_Subnet -.-> NAT
    NAT -.-> IGW
    
    %% Monitoring & Logs
    EKS_Cluster -. "Gray: Logs" .-> S3_Artifacts
    VPC -. "Gray: Audit" .-> GuardDuty

    %% Apply Link Styling (Index-based)
    %% 0: User->CF, 1: CF->WAF, 2: WAF->ALB
    %% 3: ALB->Frontend (Green), 4: ALB->Backend (Blue)
    %% 5: Frontend->Backend
    %% 6: Backend->TargetApp (Red), 7: Workers->TargetApp (Red)
    %% 8: Backend->RDS (Black)
    %% 9: Backend->ExtAI, 10: Private->NAT, 11: NAT->IGW
    %% 12: EKS->S3 (Gray), 13: VPC->GuardDuty (Gray)

    linkStyle 3 stroke:green,stroke-width:2px,color:green;
    linkStyle 4 stroke:blue,stroke-width:2px,color:blue;
    linkStyle 6 stroke:red,stroke-width:2px,color:red;
    linkStyle 7 stroke:red,stroke-width:2px,color:red;
    linkStyle 8 stroke:black,stroke-width:2px,color:black;
    linkStyle 12 stroke:gray,stroke-width:2px,color:gray;
    linkStyle 13 stroke:gray,stroke-width:2px,color:gray;
```

**Flow:**
1.  **Submission**: User submits a script via the Web UI or API.
2.  **Orchestration**: The backend schedules a Kubernetes Job for the script.
3.  **Execution**: The script runs in a confined (but intentionally semi-porous) Docker container.
4.  **Analysis**: Logs and network traffic are captured.
5.  **Reporting**: Results are verified against expected vulnerabilities (Attack Mode) or defended against (Defense Mode).

---

## 📁 Repository Structure

```
Cloud_demo_1/
├── AI_Sandbox/          # Application Code (Frontend, Backend, K8s)
├── docs/                # Documentation Hub (Setup, Labs, Ops)
├── scripts/             # Utility Scripts
└── deploy.sh            # One-click deployment script
```

---

## 🔮 Future Roadmap

*   **Runtime Policy Enforcement**: Integration with OPA/Kyverno for active defense.
*   **Visual Attack Graphs**: Dynamic visualization of lateral movement paths.
*   **Automated Scoring**: CTF-style scoring system for completed labs.
*   **Falco Integration**: Kernel-level threat detection for container escapes.

---

## ⚖️ License & Governance

*   **License**: This project is licensed for **educational and research use only**. See [LICENSE](LICENSE) for details.
*   **Security Policy**: [SECURITY.md](SECURITY.md) - How to report *real* vulnerabilities.
*   **Contributing**: [CONTRIBUTING.md](CONTRIBUTING.md) - Join the project!

Built with ❤️ for the cybersecurity community.
