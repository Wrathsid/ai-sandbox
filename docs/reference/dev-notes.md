# Developer Notes

Internal documentation for AI_Sandbox development, maintenance, and migration.

## Architecture Overview

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│   Frontend  │─────▶│   Backend    │─────▶│  Gemini AI  │
│ React+Tail  │      │    Flask     │      │   Google    │
└─────────────┘      └──────────────┘      └─────────────┘
                            │
                     ┌──────┴──────┐
                     ▼             ▼
              ┌────────────┐ ┌─────────────┐
              │  Supabase  │ │ Kubernetes  │
              │  DB+Store  │ │  Job Runner │
              └────────────┘ └─────────────┘
```

## AI Safety Filter

### How It Works

The AI safety filter is a multi-layered defense system:

1. **Client-side Warning** (frontend)
   - Fast feedback for obvious issues
   - Does not enforce security (can be bypassed)
   - Located in `PromptComposer.jsx`

2. **Server-side Validation** (backend)
   - **Cannot be bypassed** - all requests go through here
   - Multiple validation layers:

   ```
   User Input
      ↓
   [Sanitize] → Remove null bytes, trim whitespace
      ↓
   [Denylist] → Regex pattern matching
      ↓
   [Intent Classifier] → Heuristic analysis
      ↓
   [Whitelist] → Check action is allowed
      ↓
   [Script Validation] → Validate generated script
      ↓
   Execution
   ```

3. **AI-level Refusal** (Gemini)
   - AI model instructed to refuse malicious requests
   - Provides explanations for refusals
   - Last line of defense

### Tuning Filter Rules

#### Adding Denylist Patterns

Edit `backend/ai_filter.py`:

```python
DENYLIST_PATTERNS = [
    # Add new regex pattern
    r'\bnew_dangerous_pattern\b',
    # Case-insensitive match
    r'(?i)password[\s_-]?dump',
]
```

**Best Practices:**
- Use `\b` for word boundaries
- Test patterns thoroughly with regex101.com
- Document why each pattern is blocked
- Avoid overly broad patterns (false positives)

#### Adding Allowed Actions

Edit `backend/ai_filter.py`:

```python
ALLOWED_ACTIONS.add("new_safe_action")

ACTION_DESCRIPTIONS["new_safe_action"] = "Description for documentation"
```

Then update `backend/ai_client.py` system prompt:

```python
def build_safe_system_prompt() -> str:
    return """...
    ALLOWED TASKS:
    - ...
    - New safe action description
    ...
    """
```

#### Adjusting Intent Classifier

Edit `backend/ai_filter.py` `classify_intent()`:

```python
# Add new keyword lists
new_category_keywords = ['keyword1', 'keyword2']

# Adjust scoring thresholds
if attack_score >= 2:  # Lower = more strict
    return IntentLabel.ATTACK
```

**Threshold Guidelines:**
- Attack detection: Score >= 2 (very strict)
- Sensitive operations: Score >= 1 (strict)
- Benign automation: Score >= 1 (permissive)

### Testing the Filter

Run unit tests:

```bash
cd backend
pytest tests/test_ai_filter.py -v
```

Test specific patterns:

```python
from ai_filter import sanitize_prompt, AISafetyError

# Should pass
sanitize_prompt("Convert CSV to JSON")

# Should fail
try:
    sanitize_prompt("exfiltrate database credentials")
except AISafetyError as e:
    print(f"Blocked: {e}")
```

---

## Supabase Integration

### Database Schema

The `jobs` table must be created manually in Supabase SQL Editor:

```sql
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    prompt TEXT NOT NULL,
    action TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    plan JSONB,
    script TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    error TEXT,
    log_path TEXT,
    artifacts JSONB DEFAULT '[]'::jsonb,
    metadata JSONB DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC);
```

Get this SQL from the API:
```bash
curl http://localhost:5000/schema
```

### Storage Buckets

Create these buckets in Supabase Dashboard:

- `ai-sandbox-logs` - Job execution logs
- `ai-sandbox-uploads` - User-uploaded files
- `ai-sandbox-outputs` - Job output artifacts

### Storage Client Usage

```python
from storage import get_storage_client

storage = get_storage_client()

# Upload log
log_path = storage.upload_log(job_id, log_content)

# Get log
logs = storage.get_log(job_id)

# Upload file
storage.upload_file('ai-sandbox-outputs', 'output.json', data, 'application/json')

# Download file
data = storage.download_file('ai-sandbox-uploads', 'input.csv')
```

---

## Kubernetes Job Execution

### Job Template

Template location: `k8s/job-runner-template.yaml`

Key security features:
- Non-root user (UID 1000)
- No privilege escalation
- All capabilities dropped
- Resource limits
- Active deadline (300s)
- Network policies

### Creating Jobs Programmatically

```python
from k8s_client import get_executor

executor = get_executor()

# Execute job
result = executor.execute_job(
    job_id="job-123",
    script="#!/bin/bash\necho 'Hello World'",
    metadata={"action": "test"}
)

# Check status
status = executor.get_job_status(job_id, result)

# Get logs
logs = executor.get_job_logs(job_id, result)
```

### Docker Fallback

If Kubernetes is unavailable, jobs run in Docker containers with strict isolation:

```bash
docker run \
    --rm \
    --network none \           # No network
    --memory 256m \            # Memory limit
    --cpus 0.5 \               # CPU limit
    --security-opt no-new-privileges \
    --cap-drop ALL \           # Drop all capabilities
    --read-only \              # Read-only filesystem
    --user 1000:1000           # Non-root user
```

---

## Environment Variables

### Required Variables

| Variable | Purpose | Example |
|----------|---------|---------|
| `SUPABASE_URL` | Supabase project URL | https://xxx.supabase.co |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service key | eyJ... |
| `GEMINI_API_KEY` | Google Gemini API key | AIza... |

### Optional Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `K8S_ENABLED` | false | Enable Kubernetes job runner |
| `K8S_NAMESPACE` | ai-sandbox | Kubernetes namespace |
| `JOB_MAX_RUNTIME_SECONDS` | 300 | Max job duration |
| `JOB_MEMORY_LIMIT_MB` | 256 | Job memory limit |
| `AI_FILTER_STRICT_MODE` | true | Enable strict filtering |

---

## Migration to AWS

### Overview

Migrate from local development to AWS production:

```
Local               →    AWS
──────────────────────────────────────────
Supabase DB         →    RDS PostgreSQL
Supabase Storage    →    S3
Kind/Docker         →    EKS
Docker Compose      →    ECS/Fargate
```

### Step 1: Database Migration

**Export from Supabase:**

```bash
# Using Supabase CLI
supabase db dump -f dump.sql

# Or via pg_dump
pg_dump "postgresql://user:pass@db.supabase.co:5432/postgres" > dump.sql
```

**Import to RDS:**

```bash
# Create RDS PostgreSQL instance (see CloudFormation template)
# Then import
psql -h mydb.xxx.rds.amazonaws.com -U admin -d ai_sandbox < dump.sql
```

**Update Backend:**

```python
# Change from Supabase client to direct PostgreSQL
import psycopg2

conn = psycopg2.connect(
    host=os.getenv('RDS_HOST'),
    database=os.getenv('RDS_DATABASE'),
    user=os.getenv('RDS_USER'),
    password=os.getenv('RDS_PASSWORD')
)
```

### Step 2: Storage Migration

**Sync Supabase Storage to S3:**

```bash
# Install Supabase CLI and AWS CLI

# Export from Supabase
supabase storage download ai-sandbox-logs ./logs

# Upload to S3
aws s3 sync ./logs s3://ai-sandbox-logs/
```

**Update Storage Client:**

```python
# Change from Supabase Storage to boto3
import boto3

s3 = boto3.client('s3',
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
    region_name=os.getenv('AWS_REGION')
)

# Upload
s3.put_object(Bucket='ai-sandbox-logs', Key='log.txt', Body=data)

# Download
obj = s3.get_object(Bucket='ai-sandbox-logs', Key='log.txt')
data = obj['Body'].read()
```

### Step 3: Kubernetes Migration (Kind → EKS)

**Create EKS Cluster:**

```bash
# Using eksctl
eksctl create cluster \
  --name ai-sandbox-prod \
  --region ap-southeast-1 \
  --nodegroup-name standard-workers \
  --node-type t3.medium \
  --nodes 3 \
  --nodes-min 1 \
  --nodes-max 4

# Update kubeconfig
aws eks update-kubeconfig --name ai-sandbox-prod --region ap-southeast-1
```

**Apply Manifests:**

```bash
# Update image references in manifests
sed -i 's/ai-sandbox-backend:latest/ECR_REPO\/ai-sandbox-backend:v1.0/' k8s/*.yaml

# Apply
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/rbac.yaml
kubectl apply -f k8s/networkpolicy.yaml
```

**Build and Push to ECR:**

```bash
# Create ECR repositories
aws ecr create-repository --repository-name ai-sandbox-backend
aws ecr create-repository --repository-name ai-sandbox-frontend

# Build and push
aws ecr get-login-password | docker login --username AWS --password-stdin ECR_URL

docker build -t ECR_URL/ai-sandbox-backend:v1.0 backend/
docker push ECR_URL/ai-sandbox-backend:v1.0
```

### Step 4: Service Deployment (Docker Compose → ECS)

**Convert docker-compose to ECS Task Definition:**

```json
{
  "family": "ai-sandbox-backend",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "containerDefinitions": [{
    "name": "backend",
    "image": "ECR_URL/ai-sandbox-backend:v1.0",
    "portMappings": [{
      "containerPort": 5000,
      "protocol": "tcp"
    }],
    "environment": [
      {"name": "RDS_HOST", "value": "xxx.rds.amazonaws.com"},
      ...
    ],
    "secrets": [
      {"name": "GEMINI_API_KEY", "valueFrom": "arn:aws:secretsmanager:..."}
    ],
    "logConfiguration": {
      "logDriver": "awslogs",
      "options": {
        "awslogs-group": "/ecs/ai-sandbox-backend",
        "awslogs-region": "ap-southeast-1",
        "awslogs-stream-prefix": "ecs"
      }
    }
  }]
}
```

### Step 5: CloudFormation Template

Create `aws/cloudformation.yaml`:

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: AI_Sandbox Production Infrastructure

Resources:
  # VPC
  VPC:
    Type: AWS::EC2::VPC
    Properties:
      CidrBlock: 10.0.0.0/16
      EnableDnsHostnames: true
      EnableDnsSupport: true
  
  # RDS PostgreSQL
  Database:
    Type: AWS::RDS::DBInstance
    Properties:
      Engine: postgres
      EngineVersion: '15.3'
      DBInstanceClass: db.t3.micro
      AllocatedStorage: 20
      MasterUsername: !Ref DBUsername
      MasterUserPassword: !Ref DBPassword
  
  # S3 Buckets
  LogsBucket:
    Type: AWS::S3::Bucket
    Properties:
      BucketName: ai-sandbox-logs-prod
      PublicAccessBlockConfiguration:
        BlockPublicAcls: true
        BlockPublicPolicy: true
  
  # EKS Cluster
  EKSCluster:
    Type: AWS::EKS::Cluster
    Properties:
      Name: ai-sandbox-prod
      RoleArn: !GetAtt EKSRole.Arn
      ResourcesVpcConfig:
        SubnetIds:
          - !Ref PrivateSubnet1
          - !Ref PrivateSubnet2
  
  # ... more resources
```

Deploy:

```bash
aws cloudformation create-stack \
  --stack-name ai-sandbox-prod \
  --template-body file://aws/cloudformation.yaml \
  --parameters ParameterKey=DBUsername,ParameterValue=admin \
               ParameterKey=DBPassword,ParameterValue=... \
  --capabilities CAPABILITY_IAM
```

---

## Development Workflow

### Local Development

1. **Setup**:
```bash
cp .env.example .env
# Edit .env with your credentials
make setup
```

2. **Run Backend**:
```bash
cd backend
python app.py
```

3. **Run Frontend**:
```bash
cd frontend
npm start
```

4. **Or Use Docker Compose**:
```bash
make up
```

### Testing

```bash
# Backend tests
cd backend
pytest tests/ -v

# Specific test file
pytest tests/test_ai_filter.py -v

# With coverage
pytest tests/ --cov=. --cov-report=html
```

### Code Quality

```bash
# Lint backend
cd backend
flake8 . --exclude=venv,__pycache__

# Format code
black .

# Type checking
mypy . --ignore-missing-imports
```

---

## Troubleshooting

### Issue: Jobs Not Executing

**Symptoms**: Jobs stuck in "pending" status

**Possible Causes**:
1. Kubernetes not available
2. Docker daemon not running
3. Resource limits exceeded

**Solutions**:
```bash
# Check K8s connection
kubectl cluster-info

# Check Docker
docker ps

# Check logs
docker-compose logs backend

# Force Docker fallback
export K8S_ENABLED=false
```

### Issue: Supabase Connection Fails

**Symptoms**: Database errors, storage upload fails

**Solutions**:
```bash
# Test connection
curl https://YOUR_PROJECT.supabase.co

# Check credentials
echo $SUPABASE_URL
echo $SUPABASE_SERVICE_ROLE_KEY

# View backend logs
docker-compose logs backend | grep -i supabase
```

### Issue: AI Filter Too Strict

**Symptoms**: Benign prompts being blocked

**Solutions**:
1. Check logs to see which pattern matched
2. Refine denylist patterns
3. Temporarily disable strict mode:
```bash
export AI_FILTER_STRICT_MODE=false
```

---

## Performance Optimization

### Backend

- Use gunicorn with multiple workers
- Enable caching for repeated queries
- Connection pooling for database
- Async job execution

### Database

- Add indexes on frequently queried columns
- Partition large tables by date
- Use connection pooling
- Enable query caching

### Storage

- Use CDN for static assets
- Compress logs before upload
- Set appropriate expiration policies
- Use signed URLs for private files

---

## Monitoring & Logging

### Metrics to Track

- Request rate (requests/minute)
- Job completion rate
- Average job duration
- AI filter block rate
- Error rate by endpoint

### Log Aggregation

Use structured JSON logging:

```python
import logging
from pythonjsonlogger import jsonlogger

logger = logging.getLogger()
handler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter()
handler.setFormatter(formatter)
logger.addHandler(handler)

logger.info("Job executed", extra={
    "job_id": job_id,
    "action": action,
    "duration_seconds": duration
})
```

### Alerts

Set up alerts for:
- High error rate (>5%)
- Job failures (>10%)
- Long-running jobs (>5 min)
- High filter block rate (>50%)
- API rate limit hits

---

## Contributing

### Adding New Features

1. Create feature branch
2. Implement with tests
3. Update documentation
4. Submit pull request

### Security Updates

Report security issues privately. Do NOT create public issues for vulnerabilities.

---

## Resources

- [Flask Documentation](https://flask.palletsprojects.com/)
- [Kubernetes Best Practices](https://kubernetes.io/docs/concepts/configuration/overview/)
- [Supabase Documentation](https://supabase.com/docs)
- [Google Gemini API](https://ai.google.dev/docs)

---

**Last Updated**: 2024-01-15

