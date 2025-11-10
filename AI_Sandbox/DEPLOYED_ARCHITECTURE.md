# AI Sandbox - Deployed Network Architecture

## 🌐 Current Infrastructure (as deployed)

```
┌─────────────────────────────────────────────────────────────────┐
│                        INTERNET / USERS                          │
└─────────────────────────────────────────────────────────────────┘
                                 ↓
┌─────────────────────────────────────────────────────────────────┐
│                    S3 FRONTEND LAYER                             │
│                                                                 │
│  Bucket: dev-ai-sandbox-frontend-674171865029-ap-southeast-1   │
│  • Static Website Hosting: ENABLED                               │
│  • Endpoint: .s3-website-ap-southeast-1.amazonaws.com           │
│  • Protocol: HTTP only (NO HTTPS)                                 │
│  • Public Read Access: Yes                                       │
└─────────────────────────────────────────────────────────────────┘
                                 ↓ (API calls)
┌─────────────────────────────────────────────────────────────────┐
│                  APPLICATION LOAD BALANCER                       │
│                                                                 │
│  Name: dev-ai-sandbox-alb-326160664                              │
│  • Listener: Port 80 (HTTP)                                      │
│  • Health Check: /health                                         │
│  • Target Group: ai-sandbox-targets                              │
│  • Routes to: EKS NodePort 30080                                 │
└─────────────────────────────────────────────────────────────────┘
                                 ↓
┌─────────────────────────────────────────────────────────────────┐
│                        VPC NETWORK                                │
│              vpc-031e8e0d424265908 / 172.31.0.0/16              │
│                    Region: ap-southeast-1                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌────────────────── PUBLIC SUBNETS ────────────────────┐     │
│  │   Subnet 1a: 10.0.1.0/24    Subnet 1b: 10.0.2.0/24  │     │
│  │                                                       │     │
│  │   Contains: ALB (Load Balancer)                     │     │
│  │                                                       │     │
│  └──────────────────────────────────────────────────────┘     │
│                                 ↓                                │
│  ┌────────────────── PRIVATE SUBNETS ───────────────────┐     │
│  │  Subnet 101: 10.0.101.0/24  Subnet 102: 10.0.102.0/24│     │
│  │                                                      │     │
│  │  ┌──────────────────────────────────────────────┐    │     │
│  │  │       EKS CLUSTER                            |    │     │
│  │  │       dev-ai-sandbox-cluster                 │    │     │
│  │  │                                              │    │     │
│  │  │  ┌─────────────────────────────────────┐     │    │     │
│  │  │  │  NODE GROUP (2-4 instances)         │     │    │     │
│  │  │  │                                     │     │    │     │
│  │  │  │  ┌──────────┐    ┌──────────┐       │     │    │     │
│  │  │  │  │backend-  │    │backend-  │       │     │    │     │
│  │  │  │  │pod-1     │    │pod-2     │       │     │    │     │
│  │  │  │  │:5000     │    │:5000     │             │    │     │
│  │  │  │  └──────────┘    └──────────┘             │    │     │
│  │  │  │                                     │     │    │     │
│  │  │  │  ConfigMap: Backend Config         │     │     │     │
│  │  │  │  Secrets: API Keys, DB Creds       │     │     │     │
│  │  │  │  IAM Role: ai-sandbox-task-role     │     │    │     │
│  │  │  └─────────────────────────────────────┘     │    │     │
│  │  └──────────────────────────────────────────────┘    │     │
│  └──────────────────────────────────────────────────────┘     │
│                                 ↓                                │
│  ┌────────────────── DATABASE SUBNETS ──────────────────┐     │
│  │  Subnet 201: 10.0.201.0/24  Subnet 202: 10.0.202.0/24│     │
│  │                                                       │     │
│  │  ┌──────────────────────────────────────────────┐   │     │
│  │  │  R  DS DATABASE                                │   │     │
│  │  │  dev-ai-sandbox-db                           │   │     │
│  │  │  • Engine: PostgreSQL                        │   │     │
│  │  │  • Port: 5432                                │   │     │
│  │  │  • Instance: db.t3.micro                     │   │     │
│  │  │  • Multi-AZ: Primary + Standby              │   │     │
│  │  │  • Backups: 7 days automated                 │   │     │
│  │  └──────────────────────────────────────────────┘   │     │
│  └──────────────────────────────────────────────────────┘     │
│                                                                 │
│  Internet Gateway (IGW)                                        │
│  NAT Gateway (optional)                                        │
└─────────────────────────────────────────────────────────────────┘
                                 ↓
┌─────────────────────────────────────────────────────────────────┐
│                       STORAGE LAYER                              │
│                                                                 │
│  ┌──────────────────────────────────────────────┐              │
│  │  S3: dev-ai-sandbox-artifacts-...           │              │
│  │  Purpose: Store job outputs, reports        │              │
│  └──────────────────────────────────────────────┘              │
│  ┌──────────────────────────────────────────────┐              │
│  │  S3: dev-ai-sandbox-flowlogs-...             │              │
│  │  Purpose: VPC Flow Logs stdorage             │              │
│  └──────────────────────────────────────────────┘              │
│  ┌──────────────────────────────────────────────┐              │
│  │  ECR: ai-sandbox-backend                      │              │
│  │  Purpose: Docker container images            │              │
│  └──────────────────────────────────────────────┘              │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                   SECURITY & MONITORING                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐           │
│  │ GuardDuty   │  │ CloudWatch  │  │ IAM Roles    │           │
│  │ ENABLED     │  │ Dashboard   │  │ • Cluster    │           │
│  │ Detector:   │  │ • 3 widgets │  │ • Node      │           │
│  │ dccd086...  │  │ • Metrics   │  │ • Task ⚠️   │           │
│  └─────────────┘  └─────────────┘  └─────────────┘           │
│                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐           │
│  │ VPC Flow   │  │ CloudWatch   │  │ Security    │           │
│  │ Logs       │  │ Alarms       │  │ Groups      │           │
│  │ fl-06d1... │  │ • 5xx alert  │  │ • ALB SG    │           │
│  │ → S3       │  │ • RDS alert  │  │ • Node SG   │           │
│  └─────────────┘  └─────────────┘  └─────────────┘           │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Internal Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                      EXTERNAL INGRESS                            │
│                    0.0.0.0/0 (Public)                           │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                    APPLICATION LOAD BALANCER                     │
│                     SSL/TLS Termination                         │
│                    ai-sandbox-targets                           │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                  VPC: vpc-031e8e0d424265908                     │
│                       172.31.0.0/16                             │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              INTERNAL INGRESS                           │  │
│  │           Private IP Range 10.x.x.x                     │  │
│  │                                                          │  │
│  │  ┌──────────────────────────────────────────────────┐  │  │
│  │  │          VPC ENDPOINT (SGW-INGRESS)             │  │  │
│  │  │         Gateway Interface                       │  │  │
│  │  └──────────────────────────────────────────────────┘  │  │
│  │                        ↓                                │  │
│  │  ┌──────────────────────────────────────────────────┐│  │
│  │  │              EKS CLUSTER                            ││  │
│  │  │        dev-ai-sandbox-cluster                      ││  │
│  │  │                                                      ││  │
│  │  │  ┌────────────────────────────────────────────┐   ││  │
│  │  │  │         K8S BACKEND DEPLOYMENT             │   ││  │
│  │  │  │         Replicas: 2                        │   ││  │
│  │  │  │         Port: 5000                          │   ││  │
│  │  │  │                                              │   ││  │
│  │  │  │  IP: 192.168.1.1  IP: 192.168.1.2        │   ││  │
│  │  │  │  ┌────────┐      ┌────────┐              │   ││  │
│  │  │  │  │  Pod 1 │      │  Pod 2 │              │   ││  │
│  │  │  │  └────────┘      └────────┘              │   ││  │
│  │  │  │                                              │   ││  │
│  │  │  │  ┌──────────────────────────────────────┐ │   ││  │
│  │  │  │  │      WORKER PODS - Services          │ │   ││  │
│  │  │  │  │                                      │ │   ││  │
│  │  │  │  │  ┌──────────────┐ ┌──────────────┐ │ │   ││  │
│  │  │  │  │  │Machine       │ │ Prompt       │ │ │   ││  │
│  │  │  │  │  │Unlearn       │ │ Processor    │ │ │   ││  │
│  │  │  │  │  └──────────────┘ └──────────────┘ │ │   ││  │
│  │  │  │  │                                      │ │   ││  │
│  │  │  │  │  ┌──────────────┐ ┌──────────────┐ │ │   ││  │
│  │  │  │  │  │Feedback     │ │ Model        │ │ │   ││  │
│  │  │  │  │  │Mechanism    │ │ Optimizer    │ │ │   ││  │
│  │  │  │  │  └──────────────┘ └──────────────┘ │ │   ││  │
│  │  │  │  │                                      │ │   ││  │
│  │  │  │  │  ┌──────────────┐ ┌──────────────┐ │ │   ││  │
│  │  │  │  │  │Spark         │ │ Data         │ │ │   ││  │
│  │  │  │  │  │Workloads     │ │ Analytics    │ │ │   ││  │
│  │  │  │  │  └──────────────┘ └──────────────┘ │ │   ││  │
│  │  │  │  │                                      │ │   ││  │
│  │  │  │  │  ┌────────────────────────────────┐ │ │   ││  │
│  │  │  │  │  │    MODEL MANAGEMENT           │ │ │   ││  │
│  │  │  │  │  │                                │ │ │   ││  │
│  │  │  │  │  │  Model  Model  Model  Model  │ │ │   ││  │
│  │  │  │  │  │  Matcher Selector Loader  Verifier│ │   ││  │
│  │  │  │  │  └────────────────────────────────┘ │ │   ││  │
│  │  │  │  │                                      │ │   ││  │
│  │  │  │  │  ┌────────────────────────────────┐ │ │   ││  │
│  │  │  │  │  │    JOB ORCHESTRATION          │ │ │   ││  │
│  │  │  │  │  │                                │ │ │   ││  │
│  │  │  │  │  │  Job Indexer                   │ │ │   ││  │
│  │  │  │  │  │  Job Dispatcher                │ │ │   ││  │
│  │  │  │  │  │  Model Sparser                 │ │ │   ││  │
│  │  │  │  │  └────────────────────────────────┘ │ │   ││  │
│  │  │  │  └──────────────────────────────────────┘ │   ││  │
│  │  │  │                                              │   ││  │
│  │  │  │  ┌────────────────────────────────────────┐ │   ││  │
│  │  │  │  │  EKS NODES                           │ │   ││  │
│  │  │  │  │  Labels: scheduler, retry-queue,      │ │   ││  │
│  │  │  │  │         workflow                      │ │   ││  │
│  │  │  │  └────────────────────────────────────────┘ │   ││  │
│  │  │  └──────────────────────────────────────────────┘   ││  │
│  │  └──────────────────────────────────────────────────────┘ │
│  │                            ↓                              │
│  └───────────────────────────────────────────────────────────┘
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                      RDS INSTANCE                                │
│                  dev-ai-sandbox-db                             │
│                     IP: 192.168.1.20                            │
│              Engine: PostgreSQL                                 │
│              Port: 5432                                         │
│              Multi-AZ Deployment                                │
└─────────────────────────────────────────────────────────────────┘
```

**Component Details:**
- **2 Backend Pod Replicas** (192.168.1.1, 192.168.1.2)
- **Worker Services**: Machine Unlearn, Prompt Processor, Feedback, Model Optimizer
- **Analytics**: Spark Workloads, Data Analytics
- **Model Management**: Model Matcher, Selector, Loader, Verifier
- **Job Orchestration**: Job Indexer, Dispatcher, Model Sparser
- **Node Labels**: scheduler, retry-queue, workflow

---

## 📊 Data Flow (HTTP)

### **Request Flow:**
```
User Browser
  ↓ (HTTP)
S3 Frontend (index.html)
  ↓ (fetch API)
ALB (Port 80)
  ↓ (NodePort 30080)
EKS Node Group
  ↓ (Internal routing)
Backend Pod (Port 5000)
  ↓ (SQL queries)
RDS (Port 5432)
  ↓ (Store results)
S3 Artifacts Bucket
  ↓ (Return response)
Backend Pod
  ↓
ALB
  ↓
User Browser
```

### **Monitoring Flow:**
```
All Resources
  ↓ (logs & metrics)
CloudWatch Dashboard
  ↓ (analyze)
GuardDuty (threat detection)
  ↓ (network traffic)
VPC Flow Logs
  ↓ (store)
S3 Flow Logs Bucket
```

---

## 🔗 Ports & Protocols

| Component | Port | Protocol | Purpose |
|-----------|------|----------|---------|
| S3 Frontend | 80 | HTTP | Static website |
| ALB | 80 | HTTP | Load balancing |
| ALB → EKS | 30080 | HTTP | NodePort service |
| EKS Pod | 5000 | HTTP | Flask backend |
| RDS | 5432 | PostgreSQL | Database |

---

## ⚠️ Security Configuration

### **Security Groups:**
- **ALB SG**: Allows 0.0.0.0/0 on ports 80/443 (public access)
- **Node SG**: Allows 30080 from ALB SG only
- **RDS SG**: Allows 5432 from Node SG only
- **Pod SG**: Allows 5000 internally

### **IAM Roles:**
- **EKS Cluster Role**: Manages cluster resources
- **Node Role**: Allows nodes to join cluster
- **Task Role** ⚠️ : Overprivileged (can access EC2, S3, IAM, STS)

### **Monitoring:**
- **GuardDuty**: ENABLED (threat detection)
- **VPC Flow Logs**: ENABLED (all traffic to S3)
- **CloudWatch**: Dashboard + 2 alarms active
- **CloudTrail**: AWS API logging (default)

---

## 🎯 Key Points

✅ **Deployed**:
- S3 Static Website (HTTP)
- ALB (HTTP port 80)
- EKS Cluster with 2 pods
- RDS PostgreSQL (Multi-AZ)
- 3x S3 buckets (frontend, artifacts, logs)
- GuardDuty + CloudWatch monitoring

❌ **NOT Deployed**:
- CloudFront CDN
- ACM Certificate
- HTTPS (port 443)
- NAT Gateway (optional)
- WAF

---

## 📝 Diagram Checklist

When drawing in draw.io, ensure you show:

- [ ] Internet users at top
- [ ] S3 Frontend bucket
- [ ] ALB with port 80 label
- [ ] VPC container (large box)
- [ ] 3 subnet tiers (public, private, database)
- [ ] EKS cluster with pods
- [ ] RDS database
- [ ] 3 S3 buckets (right side)
- [ ] Security panel (left side)
- [ ] Flow arrows between components
- [ ] NO localhost components
- [ ] NO CDN or HTTPS labels

---

**Region**: ap-southeast-1  
**Account**: 674171865029  
**Status**: Production-ready with monitoring enabled ✅

