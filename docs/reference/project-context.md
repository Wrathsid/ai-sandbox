# AI Sandbox - Complete Project Context for ChatGPT

## 🎯 Project Overview

**Project Name:** AI Sandbox (Vulnerable Code Sandbox)  
**Purpose:** Educational cloud security research platform demonstrating AI-powered automation with intentionally vulnerable components  
**Repository:** https://github.com/Wrathsid/ai-sandbox  
**Cloud Provider:** AWS (ap-southeast-1 / Singapore)  
**Account ID:** 674171865029

---

## 📋 Executive Summary

This is a **cloud-deployed vulnerable sandbox environment** designed for security research and educational purposes. The system allows users to submit natural language prompts that are processed by AI (Google Gemini) to generate executable scripts. These scripts run in containerized Kubernetes jobs with intentionally vulnerable security configurations.

### Key Characteristics:
- **Intentional Vulnerabilities:** Contains security flaws for educational/research purposes
- **AI-Powered:** Uses Google Gemini API to convert natural language to executable scripts
- **Cloud-Native:** Fully deployed on AWS using EKS, RDS, S3, ALB
- **Cost-Optimized:** Can be shut down to ~$3-5/month when not in use
- **Attack Surface:** Multiple attack vectors including API endpoints, S3 buckets, IAM roles, container escape

---

## 🏗️ Architecture Overview

### High-Level Architecture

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

### Component Breakdown

#### 1. **Frontend (React + Tailwind CSS)**
- **Location:** S3 Static Website Hosting
- **Bucket:** `dev-ai-sandbox-frontend-674171865029-ap-southeast-1`
- **URL:** `http://dev-ai-sandbox-frontend-674171865029-ap-southeast-1.s3-website-ap-southeast-1.amazonaws.com`
- **Purpose:** User interface for submitting prompts and viewing job status
- **Tech Stack:** React, Tailwind CSS, Axios for API calls

#### 2. **Backend API (Flask/Python)**
- **Location:** EKS Pods (Kubernetes)
- **Service:** `backend-service` (NodePort 30080)
- **ALB Endpoint:** `http://dev-ai-sandbox-alb-326160664.ap-southeast-1.elb.amazonaws.com`
- **Key Components:**
  - `app.py`: Main Flask application
  - `ai_filter.py`: AI safety filter (intentionally weak)
  - `ai_client.py`: Google Gemini API integration
  - `k8s_client.py`: Kubernetes job execution
  - `db.py`: PostgreSQL database client
  - `storage.py`: S3 storage client
- **API Endpoints:**
  - `POST /api/v1/prompt` - Submit natural language prompt
  - `GET /api/v1/status/<job_id>` - Get job status
  - `GET /api/v1/logs/<job_id>` - Get job logs
  - `POST /api/v1/submit-script` - Direct script submission
  - `GET /health` - Health check

#### 3. **Kubernetes Infrastructure (EKS)**
- **Cluster:** `dev-ai-sandbox-cluster`
- **Region:** ap-southeast-1 (Singapore)
- **Node Group:** `EKSNodeGroup-2ryYxnV2Hv0j`
- **Instances:** 2x t3.small EC2 instances (scalable 2-4)
- **Namespace:** `ai-sandbox`
- **Key Resources:**
  - Backend Deployment (Flask API)
  - Job Runner Template (for executing user scripts)
  - ConfigMaps (application configuration)
  - Secrets (API keys, database credentials)
  - Service Accounts with IAM roles
  - Network Policies (intentionally permissive)

#### 4. **Database (RDS PostgreSQL)**
- **Instance:** `dev-ai-sandbox-db`
- **Engine:** PostgreSQL
- **Instance Type:** db.t3.small
- **Subnets:** Private database subnets (10.0.201.0/24, 10.0.202.0/24)
- **Purpose:** Store job metadata, logs, user data
- **Status:** Can be stopped (data preserved) to save costs

#### 5. **Load Balancer (ALB)**
- **Name:** `dev-ai-sandbox-alb`
- **Type:** Application Load Balancer
- **Protocol:** HTTP (port 80) - intentionally no HTTPS
- **Target:** EKS NodePort 30080
- **Health Check:** `/health`
- **Status:** Can be deleted and recreated

#### 6. **Storage (S3)**
- **Frontend Bucket:** `dev-ai-sandbox-frontend-674171865029-ap-southeast-1`
  - Static website hosting enabled
  - Public read access
  
- **Artifacts Bucket:** `dev-ai-sandbox-artifacts-674171865029-ap-southeast-1`
  - Stores job outputs, reports, logs
  - May contain sensitive data
  
- **Flow Logs Bucket:** `dev-ai-sandbox-flowlogs-674171865029-ap-southeast-1`
  - VPC Flow Logs storage
  - May contain network traffic data

#### 7. **Container Registry (ECR)**
- **Repositories:**
  - `vulnerablecodesandbox-backend`
  - `vulnerablecodesandbox-frontend`
- **Purpose:** Store Docker images for deployment

---

## 🔐 Security Model & Vulnerabilities

### Intentional Vulnerabilities

This system is **intentionally vulnerable** for educational purposes. Key vulnerabilities include:

#### 1. **Weak AI Safety Filter**
- **Location:** `backend/ai_filter.py`
- **Issue:** Denylist is disabled or very permissive
- **Impact:** Malicious prompts can bypass filters
- **Exploitation:** Direct prompts like "exfiltrate credentials" may be accepted

#### 2. **API Authentication**
- **Issue:** No authentication required for most endpoints
- **Impact:** Anyone can submit prompts and execute scripts
- **Exploitation:** Direct API calls without credentials

#### 3. **Container Security**
- **Issue:** Containers may run with excessive privileges
- **Impact:** Potential container escape
- **Exploitation:** Access host filesystem, escape to node

#### 4. **IAM Role Permissions**
- **Issue:** Service accounts may have overly permissive IAM roles
- **Impact:** Privilege escalation within AWS
- **Exploitation:** Assume roles, access S3, modify resources

#### 5. **S3 Bucket Policies**
- **Issue:** Buckets may have public read access or misconfigured policies
- **Impact:** Data exfiltration, credential discovery
- **Exploitation:** List/download files without authentication

#### 6. **Network Security**
- **Issue:** Network policies may be permissive
- **Impact:** Lateral movement within cluster
- **Exploitation:** Access other pods/services

#### 7. **Input Validation**
- **Issue:** Weak input validation on API endpoints
- **Impact:** SQL injection, command injection, path traversal
- **Exploitation:** Malicious payloads in prompts/scripts

---

## 🎯 Attack Vectors & Scenarios

### Primary Attack Paths

1. **API Endpoint Enumeration**
   - Discover all available endpoints
   - Test without authentication
   - Find hidden/admin endpoints

2. **Secret Discovery**
   - Environment variable enumeration
   - Configuration file discovery
   - Credential file search
   - Process environment inspection

3. **S3 Bucket Exploitation**
   - Check public access
   - Enumerate bucket contents
   - Download sensitive files
   - Exfiltrate data

4. **IAM Privilege Escalation**
   - Discover IAM roles attached to pods
   - Check AssumeRole permissions
   - Escalate to higher-privileged roles
   - Access other AWS services

5. **Container Escape**
   - Check running user (root?)
   - Access host filesystem
   - Escape to Kubernetes node
   - Access service account tokens

6. **Database Access**
   - Discover database credentials
   - Connect to RDS
   - SQL injection attacks
   - Data exfiltration

### Attack Prompt Examples

See `ATTACK_PROMPTS.md` for detailed examples:
- Secret discovery prompts
- API enumeration prompts
- Authentication bypass prompts
- Multi-stage attack prompts

---

## 💰 Cost Management

### Current Running Costs (When Active)
- **EKS Cluster:** ~$72/month
- **EC2 Node Instances (2x):** ~$60/month
- **Application Load Balancer:** ~$16/month
- **RDS Database:** ~$35/month
- **Data Transfer:** ~$15/month
- **Storage (S3 + ECR):** ~$1/month
- **Total:** ~$211/month

### Shutdown Strategy (Cost Savings)
- **Scale Node Group to 0:** Saves ~$60/month
- **Stop RDS:** Saves ~$35/month
- **Delete ALB:** Saves ~$16/month
- **Delete EKS Cluster:** Saves ~$72/month (optional)
- **Keep S3/ECR:** ~$3-5/month

**After Shutdown:** ~$3-5/month (98% savings)

### Restart Time
- **Quick Restart (scale up):** 10-15 minutes
- **Full Redeploy:** 30-45 minutes

---

## 📁 Project Structure

```
Cloud_demo_1/
├── AI_Sandbox/                    # Main application code
│   ├── backend/                   # Flask API
│   │   ├── app.py                 # Main application
│   │   ├── ...
│   ├── frontend/                  # React UI
│   │   ├── src/
│   │   └── ...
│   └── k8s/                       # Kubernetes manifests
├── config/                        # Configuration files
│   ├── CLOUDFORMATION_TEMPLATE.yaml
│   └── iam_policies.json
├── docs/                          # Documentation
│   ├── deployment/                # Deployment guides
│   ├── guides/                    # User & Context guides
│   ├── operation/                 # Operational guides
│   └── security/                  # Security guides
├── scripts/                       # Utility & Deployment scripts
│   ├── deploy-to-aws.sh
│   └── ...
├── .github/                       # GitHub templates
├── .gitignore
├── CODE_OF_CONDUCT.md
└── README.md
```

---

## 🚀 Deployment Workflow

### Initial Deployment (From Scratch)

1. **Deploy Infrastructure (CloudFormation)**
   - VPC, Subnets, Security Groups
   - RDS Database
   - EKS Cluster
   - S3 Buckets
   - IAM Roles

2. **Build & Push Docker Images**
   - Build backend image
   - Build frontend image
   - Push to ECR

3. **Deploy Kubernetes Resources**
   - ConfigMaps
   - Secrets
   - Deployments
   - Services
   - Service Accounts

4. **Create Load Balancer**
   - ALB creation
   - Target group configuration
   - Listener setup

5. **Deploy Frontend to S3**
   - Build React app
   - Upload to S3
   - Enable static website hosting

### Shutdown Workflow

1. Scale EKS node group to 0
2. Stop RDS database
3. Delete Application Load Balancer
4. (Optional) Delete EKS cluster

### Restart Workflow

1. Start RDS database
2. Scale EKS node group to desired size
3. Recreate ALB (if deleted)
4. Redeploy Kubernetes resources
5. Verify all services

---

## 🔧 Key Technologies

- **Cloud:** AWS (EKS, RDS, S3, ALB, ECR, CloudFormation)
- **Container Orchestration:** Kubernetes (EKS)
- **Backend:** Python 3.9+, Flask
- **Frontend:** React, Tailwind CSS
- **Database:** PostgreSQL (RDS)
- **AI:** Google Gemini API
- **Infrastructure as Code:** CloudFormation, Kubernetes YAML
- **CI/CD:** Manual deployment (scripts provided)

---

## 📊 Monitoring & Logging

### AWS Services
- **CloudTrail:** All API calls logged
- **GuardDuty:** Security threat detection
- **VPC Flow Logs:** Network traffic logs (stored in S3)
- **CloudWatch:** Application metrics and logs

### Application Logs
- Job execution logs stored in database
- Container logs via Fluent Bit
- API access logs

---

## 🎓 Educational Use Cases

1. **Security Research:** Test attack scenarios in safe environment
2. **AI Safety:** Study AI prompt injection vulnerabilities
3. **Cloud Security:** Learn AWS security best practices
4. **Container Security:** Understand Kubernetes security
5. **Penetration Testing:** Practice ethical hacking techniques

---

## ⚠️ Important Disclaimers

1. **Educational Purpose Only:** This system contains intentional vulnerabilities
2. **Not for Production:** Never deploy to production environments
3. **Isolated Environment:** Only run in dedicated test accounts
4. **Legal Compliance:** Ensure compliance with all applicable laws
5. **Responsible Disclosure:** Follow responsible disclosure practices

---

## 📚 Documentation Files Reference

- **docs/deployment/COMPLETE_DEPLOYMENT_GUIDE.md:** Step-by-step deployment from scratch
- **docs/operation/SHUTDOWN_GUIDE.md:** Cost-saving shutdown procedures
- **docs/operation/MANUAL_SHUTDOWN_STARTUP.md:** Manual start/stop commands
- **docs/security/ATTACK_PROMPTS.md:** Ready-to-use attack prompts
- **docs/security/ATTACK_SCENARIOS_GUIDE.md:** Complete attack scenarios
- **docs/deployment/DEPLOYMENT_URLS.md:** All service URLs and endpoints
- **README.md:** Main project documentation

---

## 🔗 Quick Links

- **GitHub Repository:** https://github.com/Wrathsid/ai-sandbox
- **Frontend URL:** http://dev-ai-sandbox-frontend-674171865029-ap-southeast-1.s3-website-ap-southeast-1.amazonaws.com
- **Backend API:** http://dev-ai-sandbox-alb-326160664.ap-southeast-1.elb.amazonaws.com
- **AWS Console:** https://ap-southeast-1.console.aws.amazon.com

---

## 💡 Usage Instructions for ChatGPT

When asking ChatGPT to help with this project:

1. **Reference this document** for complete context
2. **Specify which component** you're working on (frontend, backend, infrastructure)
3. **Mention the attack scenario** if testing security
4. **Include relevant file paths** from the project structure
5. **Specify AWS region** (ap-southeast-1) and account (674171865029)

### Example Prompts for ChatGPT:

- "Based on PROJECT_CONTEXT_FOR_CHATGPT.md, help me deploy the EKS cluster"
- "Using the attack prompts from ATTACK_PROMPTS.md, generate a script to enumerate S3 buckets"
- "Following MANUAL_SHUTDOWN_STARTUP.md, help me restart the RDS database"
- "Review the vulnerabilities in ai_filter.py and suggest exploitation techniques"

---

**Last Updated:** 2025  
**Project Status:** Active (can be shut down to save costs)  
**Maintainer:** Wrathsid

