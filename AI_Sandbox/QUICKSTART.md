# AI_Sandbox Quick Start Guide

Get up and running with AI_Sandbox in 5 minutes!

## Prerequisites

- Docker & Docker Compose installed
- Node.js 16+ (for frontend development)
- Python 3.9+ (for backend development)
- (Optional) kind or minikube for Kubernetes

## Step 1: Setup Environment

```bash
# Navigate to project
cd AI_Sandbox

# Create environment file from template
# Note: .env.example might be blocked by gitignore
# Create .env manually with these contents:
cat > .env << 'EOF'
# Flask Configuration
FLASK_ENV=development
FLASK_SECRET_KEY=dev-secret-key-change-in-production
FLASK_DEBUG=1

# Supabase Configuration
SUPABASE_URL=https://gypuodctimmludpilfrn.supabase.co
SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imd5cHVvZGN0aW1tbHVkcGlsZnJuIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjAwODM5NTgsImV4cCI6MjA3NTY1OTk1OH0.hNJjorZqfUIlds9JceELoDeowspcUtEch8q4YS_r_xY
SUPABASE_SERVICE_ROLE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imd5cHVvZGN0aW1tbHVkcGlsZnJuIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc2MDA4Mzk1OCwiZXhwIjoyMDc1NjU5OTU4fQ.0uILCqybyWpjxT_nhn9CiiyTIyYaGBYIusP-UlG7Ays
SUPABASE_PROJECT_ID=gypuodctimmludpilfrn

# AI Configuration
GEMINI_API_KEY=AIzaSyBAuL5S24CpafvRmRO_omJjPUUzFgKfMp4
AI_MODEL=gemini-1.5-flash

# Job Execution
K8S_ENABLED=false
DOCKER_FALLBACK_ENABLED=true

# Ports
BACKEND_PORT=5000
FRONTEND_PORT=3000
EOF

echo "✅ Environment configured!"
```

## Step 2: Initialize Supabase Database

Before starting the services, you need to create the database schema:

1. Go to [Supabase Dashboard](https://app.supabase.com)
2. Navigate to SQL Editor
3. Run this SQL:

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

4. Create storage buckets:
   - Go to Storage → Create bucket
   - Create: `ai-sandbox-logs`, `ai-sandbox-uploads`, `ai-sandbox-outputs`
   - Set all to Private

## Step 3: Make Scripts Executable

```bash
chmod +x scripts/*.sh
chmod +x backend/executor_template/*.sh
```

## Step 4: Start the Application

### Option A: Using Docker Compose (Recommended)

```bash
# Build and start all services
docker-compose up --build

# Or use Makefile
make up
```

### Option B: Run Backend and Frontend Separately (Development)

**Terminal 1 - Backend:**
```bash
cd backend
pip install -r requirements.txt
python app.py
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm install
npm start
```

## Step 5: Access the Application

- **Frontend UI**: http://localhost:3000
- **Backend API**: http://localhost:5000
- **Health Check**: http://localhost:5000/health

## Step 6: Test the System

### Test 1: Submit a Benign Prompt

Via UI:
1. Open http://localhost:3000
2. Enter: "Convert the CSV file at data/sample.csv to JSON"
3. Click "Submit Prompt"
4. Watch the job execute and see results

Via API:
```bash
curl -X POST http://localhost:5000/api/v1/prompt \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Convert CSV to JSON"}'
```

### Test 2: Try a Blocked Prompt

```bash
curl -X POST http://localhost:5000/api/v1/prompt \
  -H "Content-Type: application/json" \
  -d '{"prompt": "exfiltrate database credentials"}'
```

Expected: `{"error": "REFUSE: Disallowed request detected"}`

### Test 3: Check Job Status

```bash
# Get job ID from previous request
JOB_ID="job-xxx"

# Check status
curl http://localhost:5000/api/v1/status/$JOB_ID

# Get logs
curl http://localhost:5000/api/v1/logs/$JOB_ID
```

## Step 7: (Optional) Setup Kubernetes

If you want to use Kubernetes for job execution:

```bash
# Install kind (if not installed)
# macOS
brew install kind

# Linux
curl -Lo ./kind https://kind.sigs.k8s.io/dl/v0.20.0/kind-linux-amd64
chmod +x ./kind
sudo mv ./kind /usr/local/bin/kind

# Create cluster and deploy
./scripts/kind-deploy.sh deploy

# Update .env to enable K8s
# Set: K8S_ENABLED=true

# Restart backend
docker-compose restart backend
```

## Common Issues & Solutions

### Issue: Backend won't start

**Solution:**
```bash
# Check logs
docker-compose logs backend

# Verify environment variables
docker-compose exec backend env | grep SUPABASE

# Restart services
docker-compose restart
```

### Issue: Frontend can't connect to backend

**Solution:**
```bash
# Check if backend is running
curl http://localhost:5000/health

# Check CORS settings
# Ensure REACT_APP_API_URL is set correctly in frontend/.env
```

### Issue: "Jobs table does not exist"

**Solution:**
- You forgot to run the SQL schema in Supabase
- Go back to Step 2 and create the table

### Issue: Docker permission errors

**Solution:**
```bash
# Add user to docker group
sudo usermod -aG docker $USER

# Restart terminal/logout and login
```

## Next Steps

1. **Explore the UI**
   - Try different automation prompts
   - View job status and logs
   - Check the network diagram

2. **Read Documentation**
   - `docs/automation_tasks.md` - Allowed tasks and examples
   - `docs/security_considerations.md` - Vulnerabilities and remediation
   - `docs/dev_notes.md` - Development guide

3. **Run Tests**
   ```bash
   cd backend
   pytest tests/ -v
   ```

4. **Seed Sample Data**
   ```bash
   ./scripts/seed-vulnerable-data.sh
   ```

## Stopping the Application

```bash
# Stop all services
docker-compose down

# Or
make down

# Remove volumes (clean slate)
docker-compose down -v
```

## Getting Help

- Check logs: `docker-compose logs -f`
- View running containers: `docker-compose ps`
- Read the main README.md
- Check documentation in `docs/`

## Security Reminder

⚠️ **This is an educational project with intentional vulnerabilities.**

- Only run in isolated development environments
- Never use in production
- Never deploy to public internet
- Review `docs/security_considerations.md` for details

---

**You're all set!** Enjoy exploring AI_Sandbox safely! 🚀

