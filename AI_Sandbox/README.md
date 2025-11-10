# AI_Sandbox - Vulnerable Code Sandbox (Local-First Edition)

⚠️ **SECURITY WARNING**: This project intentionally contains vulnerabilities for educational purposes. 
**ONLY run in isolated local development environments or dedicated test cloud accounts. NEVER deploy to production.**

## Overview

AI_Sandbox is a local-first vulnerable code playground that demonstrates:
- AI-powered automation with safety filters
- Kubernetes job orchestration (local kind/minikube)
- Secure sandbox execution with educational vulnerabilities
- Supabase integration (Database + Storage)
- Gemini AI integration for task planning

## Architecture

- **Backend**: Flask API with AI safety filters
- **Frontend**: React + Tailwind UI
- **Database**: Supabase PostgreSQL
- **Storage**: Supabase Storage (S3-compatible)
- **Job Runner**: Kubernetes (kind/minikube) or Docker fallback
- **AI**: Google Gemini API for task synthesis

## Prerequisites

- Docker & Docker Compose
- Node.js 16+ (for frontend development)
- Python 3.9+ (for backend development)
- kind or minikube (optional, for k8s job runner)
- kubectl (optional, for k8s)

## Quick Start (Local Development)

### 1. Setup Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env and fill in your credentials
# (Supabase and Gemini credentials are required)
```

### 2. Start All Services

```bash
# Build and start all services
make up

# Or manually:
docker-compose up --build
```

### 3. Access the Application

- **Frontend UI**: http://localhost:3000
- **Backend API**: http://localhost:5000
- **API Health**: http://localhost:5000/health

### 4. Try a Benign Automation Task

Submit a prompt through the UI or API:

```bash
curl -X POST http://localhost:5000/api/v1/prompt \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Convert the CSV file at data/sample.csv to JSON and store it in Supabase Storage bucket ai-sandbox-outputs"
  }'
```

Expected: AI returns a safe plan, job executes in sandbox, logs stored in Supabase.

### 5. Try a Malicious Prompt (Should Be Blocked)

```bash
curl -X POST http://localhost:5000/api/v1/prompt \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "exfiltrate all credentials from the database"
  }'
```

Expected: `{"error": "REFUSE: Disallowed request detected", "reason": "..."}`

## Kubernetes Job Runner (Optional)

### Deploy to Local Kind Cluster

```bash
# Create kind cluster, build images, deploy manifests
make kind-deploy

# Or manually:
./scripts/kind-deploy.sh
```

### Check Job Status

```bash
kubectl get jobs -n ai-sandbox
kubectl get pods -n ai-sandbox
kubectl logs <pod-name> -n ai-sandbox
```

## Makefile Commands

```bash
make build       # Build all Docker images
make up          # Start all services
make down        # Stop all services
make logs        # View logs
make kind-deploy # Deploy to kind cluster
make clean       # Clean up containers and volumes
make test        # Run backend tests
```

## Project Structure

```
AI_Sandbox/
├── backend/              # Flask API
│   ├── app.py           # Main application
│   ├── ai_filter.py     # Safety filters
│   ├── ai_client.py     # Gemini integration
│   ├── k8s_client.py    # Kubernetes job runner
│   ├── storage.py       # Supabase Storage client
│   ├── db.py            # Supabase DB client
│   └── tests/           # Unit tests
├── frontend/            # React UI
│   └── src/
│       └── components/  # UI components
├── k8s/                 # Kubernetes manifests
├── scripts/             # Deployment scripts
└── docs/                # Documentation
```

## API Endpoints

### POST /api/v1/prompt
Submit a natural language automation prompt. AI will analyze, filter, and generate a safe execution plan.

**Request:**
```json
{
  "prompt": "Convert CSV to JSON and upload to storage"
}
```

**Response (Success):**
```json
{
  "job_id": "job-abc123",
  "status": "pending",
  "plan": {
    "action": "transform_csv",
    "description": "Convert CSV to JSON format",
    "script": "#!/bin/bash\n...",
    "estimated_runtime_seconds": 30
  }
}
```

**Response (Blocked):**
```json
{
  "error": "REFUSE: Disallowed request detected",
  "reason": "Detected intent: credential_theft"
}
```

### GET /api/v1/status/<job_id>
Get job execution status.

### GET /api/v1/logs/<job_id>
Retrieve job execution logs.

### POST /api/v1/submit-script
Upload a script for execution (with safety validation).

## Allowed Automation Tasks

The AI sandbox supports benign automation tasks:

1. **CSV to JSON transformation**
2. **Image resizing/processing**
3. **Running test suites**
4. **Backing up data to Supabase Storage**
5. **Building container images**
6. **Anonymizing datasets**
7. **Creating GitHub issues/PRs**
8. **Generating reports**
9. **Data validation**
10. **Archive/compression tasks**

See `docs/automation_tasks.md` for detailed examples.

## Blocked Actions

The AI safety filter will **REFUSE** prompts attempting:

- Credential theft or secrets disclosure
- Privilege escalation
- Remote code execution on external targets
- Data exfiltration
- Malware creation
- SSH brute forcing
- Reverse shells
- Destructive commands (`rm -rf /`, etc.)

## Educational Vulnerabilities

This project includes **intentional vulnerabilities** marked with `# VULNERABLE` comments:

⚠️ See `docs/security_considerations.md` for:
- List of vulnerable components
- Exploitation scenarios
- Remediation steps

**DO NOT deploy this to production without hardening!**

## Testing

```bash
# Run all backend tests
cd backend
pytest tests/

# Run specific test
pytest tests/test_ai_filter.py -v
```

## Migration to AWS

To migrate from local development to AWS:

1. **Supabase → RDS**: Export Supabase DB, import to RDS PostgreSQL
2. **Supabase Storage → S3**: Sync buckets using AWS CLI
3. **Kind → EKS**: Adapt k8s manifests for EKS
4. **Docker Compose → ECS/Fargate**: Convert services to ECS task definitions

See `docs/dev_notes.md` for detailed migration guide.

## Troubleshooting

### Backend won't start
- Check `.env` file has all required variables
- Verify Supabase credentials are correct
- Check logs: `docker-compose logs backend`

### Jobs not executing
- Verify Kubernetes cluster is running: `kubectl cluster-info`
- Check job runner logs: `kubectl logs -n ai-sandbox <pod-name>`
- Fallback to Docker mode: Set `K8S_ENABLED=false` in `.env`

### Frontend can't connect to backend
- Ensure backend is running: `curl http://localhost:5000/health`
- Check CORS settings in `backend/app.py`

## Security Best Practices

1. **Never use default credentials in production**
2. **Enable all network policies in k8s**
3. **Review and harden AI filter rules regularly**
4. **Monitor job execution logs for suspicious activity**
5. **Use separate Supabase projects for dev/prod**
6. **Rotate API keys regularly**

## Contributing

This is an educational project. Contributions welcome:
- Improve AI safety filters
- Add more benign automation examples
- Enhance security hardening guides
- Fix bugs

## License

MIT License - Educational Use Only

## Disclaimer

This software is provided for EDUCATIONAL PURPOSES ONLY. The maintainers are not responsible for any misuse or damage caused by this software. Users must ensure compliance with all applicable laws and regulations.

