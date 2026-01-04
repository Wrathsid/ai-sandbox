# AI Sandbox - Deployed Network Architecture

## 🌐 Current Infrastructure (as deployed)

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
