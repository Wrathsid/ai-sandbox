# AWS Security Sandbox - Infrastructure Architecture

## Overview

This is an **educational cloud security laboratory** running on AWS, designed to safely execute user-submitted automation scripts and simulate attack scenarios in isolated environments. The sandbox enables hands-on learning of cloud security concepts, attack techniques, and defensive strategies without risk to production systems.

**Purpose**: Provide a controlled environment where users can:

- Execute Python/Bash automation scripts against AWS infrastructure
- Simulate real-world security attacks (SSRF, privilege escalation, data exfiltration)
- Practice blue team defensive responses
- Understand AWS security primitives through experimentation

**Region**: ap-southeast-1 (Singapore)  
**Infrastructure**: Kubernetes (EKS) with containerized execution

---

## High-Level Architecture Flow

```
User Request Flow:
──────────────────────────────────────────────────────────────────
1. User submits script/command via React frontend
2. Frontend sends HTTP POST to Flask API backend (via ALB)
3. Backend validates request and classifies intent (automation vs attack simulation)
4. AI assistant generates execution plan with security constraints
5. Backend spawns ephemeral Docker container in isolated namespace
6. Container executes user code with:
   - Resource limits (256MB RAM, 0.5 CPU, 300s timeout)
   - Network policies (restricted egress)
   - IAM role with scoped permissions
7. Execution output captured and stored in S3
8. Job metadata persisted to PostgreSQL (RDS)
9. Results returned to user via API
10. Container destroyed on completion (or timeout)
```

**Key Principle**: Every execution is **ephemeral, isolated, and time-bounded**.

---

## Control Plane Components

The control plane orchestrates job lifecycle, validates requests, and manages state. It does **not** execute user code.

### Frontend (React SPA)

- **Hosting**: S3 + CloudFront (static assets)
- **Delivery**: Application Load Balancer (ALB) in EKS cluster
- **Purpose**: User interface for script submission, job tracking, attack scenario selection
- **Security**: CSP headers, CORS validation, no sensitive data in browser

### API Gateway (Flask Backend)

- **Deployment**: EKS pod running Gunicorn with 1 worker
- **Image**: ECR `vulnerablecodesandbox-backend:v14`
- **Endpoints**:
  - `POST /api/v1/prompt` - Submit automation script or natural language query
  - `GET /api/v1/jobs` - List execution history
  - `GET /api/v1/status/{job_id}` - Poll job completion status
  - `POST /api/v1/scanner/scan` - Initiate security scan
- **Authentication**: API keys (in production mode)
- **Rate Limiting**: Flask-Limiter (100 requests/minute per IP)

### Job Orchestrator

- **Function**: Translates user requests into Kubernetes Job manifests
- **Execution Path**:
  1. Parse user input (script, language, parameters)
  2. Apply safety filters (deny dangerous syscalls, network restrictions)
  3. Generate Kubernetes Job YAML with:
     - `ai-sandbox` namespace
     - Service account binding (`ai-sandbox-sa`)
     - Pod security policies
  4. Submit to Kubernetes API
  5. Monitor job state via Kubernetes watch API

### State & Persistence

- **PostgreSQL (RDS)**:
  - Endpoint: `dev-ai-sandbox-db.c50cqo6iy30v.ap-southeast-1.rds.amazonaws.com`
  - Schema: `jobs` table (id, status, script, output, created_at, completed_at)
  - Purpose: Audit trail, job history, retry logic
- **S3 Bucket** (`dev-ai-sandbox-artifacts-{account}-ap-southeast-1`):
  - Execution logs
  - Attack simulation results
  - Security scan reports
  - Versioning enabled, lifecycle policies for cost control

---

## Execution Plane Components

The execution plane is where **untrusted user code runs**. It is isolated from the control plane.

### Kubernetes Job Pods (Ephemeral Executors)

- **Runtime**: Docker-in-Docker containers (Python 3.11-slim base image)
- **Lifecycle**: Created on-demand → Execute script → Stream logs → Terminate
- **Resource Limits**:
  - Memory: 256MB (hard limit, OOMKill on exceed)
  - CPU: 0.5 cores (throttled)
  - Runtime: 300 seconds (SIGTERM then SIGKILL)
- **Namespace**: `ai-sandbox` (isolated from `kube-system`, `default`)

### IAM Execution Role (`dev-ai-sandbox-pod-role`)

**Key configuration**: Pods assume this role via IRSA (IAM Roles for Service Accounts)

**Allowed Actions** (scoped permissions):

- `s3:PutObject`, `s3:GetObject` on sandbox bucket only
- `rds-db:connect` to specific RDS instance
- `logs:PutLogEvents` to CloudWatch
- `ec2:DescribeInstances` (read-only, for attack simulations)

**Denied Actions** (explicit blocks):

- EC2 instance termination (`ec2:TerminateInstances`)
- IAM role modification (`iam:*`)
- S3 bucket deletion (`s3:DeleteBucket`)
- Cross-account assume role

### Network Isolation

- **Subnet**: Private subnets only (no direct internet access)
- **Egress**: NAT Gateway for outbound (AWS API calls, public repositories)
- **Ingress**: ALB only (port 5000 backend, port 80/443 frontend)
- **Kubernetes NetworkPolicies**:

  ```yaml
  - Deny all inter-pod communication by default
  - Allow api-sandbox-backend → RDS on port 5432
  - Allow pods → Internet via NAT (for pip/docker pulls)
  - Deny pods → EKS control plane
  ```

---

## Security & Isolation Model

### Multi-Layer Isolation

**1. Kubernetes Namespace Isolation**

- Each job runs in `ai-sandbox` namespace (separate from cluster infrastructure)
- Resource quotas prevent DoS (max 10 concurrent jobs)

**2. Docker Container Isolation**

- User code runs in unprivileged containers (no `CAP_SYS_ADMIN`, `CAP_NET_RAW`)
- Read-only root filesystem (`readOnlyRootFilesystem: true`)
- Seccomp profile blocks dangerous syscalls (mount, reboot, kernel modules)

**3. IAM Role Scoping (Least Privilege)**

- Execution role cannot modify infrastructure
- S3 access limited to single sandbox bucket with prefix enforcement
- No cross-account or cross-region permissions

**4. Timeout Enforcement**
Maximum execution time = 300 seconds. Two-stage kill:

- 280s: Send SIGTERM (graceful shutdown)
- 300s: Send SIGKILL (force termination)

**5. Resource Throttling**

- Memory: OOMKill prevents memory exhaustion attacks
- CPU: cgroups limit prevents CPU monopolization
- Disk I/O: Read-only filesystem except `/tmp` (ephemeral)

### Attack Containment Guarantees

| Attack Vector | Mitigation |
|--------------|------------|
| Fork bomb / process explosion | Kubernetes PID limit (100 processes/pod) |
| Network scanning other pods | NetworkPolicy egress rules block private IPs |
| Privilege escalation | Non-root user (`appuser` UID 1000), no sudo |
| Container escape | Seccomp, AppArmor, read-only root FS |
| Data exfiltration | S3 bucket policy restricts PutObject to sandbox prefix |
| API quota exhaustion | Flask rate limiter + AWS Service Quotas |

---

## Intentional Vulnerabilities (Lab Mode)

This sandbox **deliberately includes** security weaknesses for educational purposes. These are designed to be discovered and exploited in a safe environment.

### Simulated Attack Surfaces

**1. SSRF (Server-Side Request Forgery)**

- Backend allows HTTP requests to arbitrary URLs
- **Purpose**: Teach metadata service exploitation (`http://169.254.169.254/latest/meta-data/`)
- **Containment**: Blocked by real AWS IMDSv2 (token requirement)

**2. Command Injection**

- Certain endpoints accept unsanitized user input in shell commands
- **Purpose**: Demonstrate OS command injection risks
- **Containment**: Execution occurs in isolated container with limited permissions

**3. Insecure Deserialization**

- Attack modules accept serialized Python objects (pickle)
- **Purpose**: Teach PyYAML/pickle deserialization exploits
- **Containment**: Deserialization occurs in ephemeral pod (no persistent state)

**4. Credential Exposure**

- Secrets intentionally leaked in logs during attack scenarios
- **Purpose**: Demonstrate log scraping and secret detection
- **Containment**: Credentials are fake/rotated, limited to sandbox scope

**5. IAM Privilege Escalation Paths**

- Over-permissive policies in simulated environments
- **Purpose**: Practice exploiting `iam:PassRole`, `sts:AssumeRole` chains
- **Containment**: Simulated in backend code, not real IAM policies

### Defense Mechanisms (Blue Team Console)

Users can practice defensive responses:

- Enable GuardDuty alerts (simulated detections)
- Rotate compromised credentials
- Implement least-privilege IAM policies
- Configure VPC Flow Logs and CloudWatch alarms

---

## Logging, Monitoring & Artifacts

### Execution Logging

- **Stdout/Stderr**: Captured in real-time, streamed to CloudWatch Logs
- **Job Metadata**: Stored in RDS (`jobs` table with timestamps, status, error codes)
- **Security Events**: Attack simulation results logged to S3 with structured JSON format

### Observability Stack

- **CloudWatch Logs**: All pod logs routed via FluentBit DaemonSet
- **CloudWatch Metrics**: CPU, memory, network I/O per pod
- **VPC Flow Logs**: Network traffic analysis (source/dest IP, ports, protocol)
- **GuardDuty**: Threat detection (enabled in lab mode, simulated alerts)

### Artifact Storage

- **Location**: S3 bucket `dev-ai-sandbox-artifacts-{account}-ap-southeast-1`
- **Structure**:

  ```
  /logs/{job_id}.txt           - Execution output
  /scans/{job_id}/results.json - Security scan findings
  /attacks/{scenario_id}.json  - Attack simulation details
  ```

- **Retention**: 30 days (lifecycle policy auto-deletes)
- **Access**: Pre-signed URLs for download (15-minute expiry)

---

## Cleanup, Cost Control & Safety Guarantees

### Automatic Cleanup

**1. Pod Termination**

- Completed jobs: Pod deleted 60 seconds after completion
- Failed jobs: Pod retained for 300 seconds (debugging), then deleted
- Timeout jobs: Immediate SIGKILL + deletion

**2. Resource Garbage Collection**

- Kubernetes CronJob runs every 6 hours:
  - Delete completed Job objects (status = `Succeeded` or `Failed`)
  - Remove orphaned PersistentVolumeClaims
  - Prune unused Docker images from nodes

**3. S3 Lifecycle Policies**

- Logs > 30 days: Transition to S3 Glacier
- Logs > 90 days: Permanent deletion
- Failed uploads: Abort incomplete multipart uploads after 7 days

### Cost Controls

**Infrastructure Costs** (estimated monthly):

- EKS cluster: $73 (control plane)
- EC2 worker nodes: $50 (2x t3.medium spot instances)
- RDS PostgreSQL: $20 (db.t4g.micro)
- ALB: $18 (Application Load Balancer)
- S3 + CloudWatch: $10 (log storage, metrics)
- **Total**: ~$170/month

**Cost Optimization**:

- Spot instances for worker nodes (60% cost reduction)
- Auto-scaling based on pending job count (scale to zero when idle)
- S3 Intelligent-Tiering for infrequent artifacts

### Safety Guarantees

✅ **No Persistent Malicious Code**: All user code runs in ephemeral containers  
✅ **No Cross-Tenant Data Leaks**: Each job isolated by Kubernetes namespace + network policies  
✅ **No Infrastructure Modification**: IAM deny policies prevent destructive actions  
✅ **No Runaway Costs**: Resource quotas + timeouts prevent infinite loops  
✅ **No External Service Abuse**: Rate limiting + egress firewall rules  
✅ **No Credential Theft**: Real secrets stored in Kubernetes Secrets, never exposed to user code  

**Recovery**: In worst-case scenario (complete compromise), destroy and recreate EKS cluster from CloudFormation template (15-minute recovery time).

---

**Architecture Last Updated**: 2025-12-25  
**Version**: v14 (Groq AI integration, natural language responses)
