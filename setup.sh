#!/bin/bash
# AI_Sandbox Setup Script
# This script helps you get started with AI_Sandbox quickly

set -e

echo ""
echo "╔═══════════════════════════════════════════════════════╗"
echo "║                                                       ║"
echo "║              AI_SANDBOX SETUP WIZARD                  ║"
echo "║           Vulnerable Code Playground Setup           ║"
echo "║                                                       ║"
echo "╚═══════════════════════════════════════════════════════╝"
echo ""
echo "⚠️  WARNING: This project contains intentional vulnerabilities"
echo "    for educational purposes. Only use in isolated environments!"
echo ""

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running in AI_Sandbox directory
if [ ! -f "docker-compose.yml" ]; then
    echo -e "${RED}❌ Error: Please run this script from the AI_Sandbox directory${NC}"
    exit 1
fi

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo "📋 Checking prerequisites..."
echo ""

MISSING_DEPS=0

if ! command_exists docker; then
    echo -e "${RED}❌ Docker is not installed${NC}"
    echo "   Install from: https://docs.docker.com/get-docker/"
    MISSING_DEPS=1
else
    echo -e "${GREEN}✅ Docker installed${NC}"
fi

if ! command_exists docker-compose; then
    echo -e "${RED}❌ Docker Compose is not installed${NC}"
    echo "   Install from: https://docs.docker.com/compose/install/"
    MISSING_DEPS=1
else
    echo -e "${GREEN}✅ Docker Compose installed${NC}"
fi

echo ""

if [ $MISSING_DEPS -eq 1 ]; then
    echo -e "${RED}Please install missing dependencies and run this script again.${NC}"
    exit 1
fi

# Create .env file
echo "🔧 Creating environment configuration..."
echo ""

if [ -f ".env" ]; then
    echo -e "${YELLOW}⚠️  .env file already exists${NC}"
    read -p "Overwrite? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Keeping existing .env file"
    else
        rm .env
        CREATE_ENV=1
    fi
else
    CREATE_ENV=1
fi

if [ "$CREATE_ENV" = "1" ]; then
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
SUPABASE_LOGS_BUCKET=ai-sandbox-logs
SUPABASE_UPLOADS_BUCKET=ai-sandbox-uploads
SUPABASE_OUTPUTS_BUCKET=ai-sandbox-outputs

# AI Configuration
GEMINI_API_KEY=AIzaSyBAuL5S24CpafvRmRO_omJjPUUzFgKfMp4
AI_MODEL=gemini-1.5-flash
AI_TEMPERATURE=0.3
AI_MAX_TOKENS=2048

# Kubernetes Configuration
K8S_ENABLED=false
K8S_NAMESPACE=ai-sandbox
K8S_CONTEXT=kind-ai-sandbox
K8S_JOB_TIMEOUT_SECONDS=300

# Job Execution Configuration
JOB_MAX_RUNTIME_SECONDS=300
JOB_MEMORY_LIMIT_MB=256
JOB_CPU_LIMIT=0.5
DOCKER_FALLBACK_ENABLED=true

# Security Configuration
AI_FILTER_STRICT_MODE=true
ALLOWED_ACTIONS=transform_csv,image_process,run_tests,backup,build_container,anonymize_data,create_github_issue,generate_report,validate_data,archive_files

# Network Configuration
BACKEND_PORT=5000
FRONTEND_PORT=3000

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json

# Development flags
DEV_MODE=true
MOCK_AI_RESPONSES=false
MOCK_K8S_JOBS=false
EOF
    echo -e "${GREEN}✅ Created .env file${NC}"
fi

echo ""

# Make scripts executable
echo "🔐 Making scripts executable..."
chmod +x scripts/*.sh 2>/dev/null || true
chmod +x AI_Sandbox/backend/executor_template/*.sh 2>/dev/null || true
echo -e "${GREEN}✅ Scripts are now executable${NC}"
echo ""

# Create data directory
echo "📁 Creating data directories..."
mkdir -p data/uploads
echo -e "${GREEN}✅ Data directories created${NC}"
echo ""

# Supabase setup reminder
echo "═══════════════════════════════════════════════════════"
echo "📊 IMPORTANT: Supabase Database Setup Required"
echo "═══════════════════════════════════════════════════════"
echo ""
echo "Before starting the application, you MUST create the database schema:"
echo ""
echo "1. Go to: https://app.supabase.com"
echo "2. Open your project: gypuodctimmludpilfrn"
echo "3. Navigate to: SQL Editor"
echo "4. Run this SQL:"
echo ""
echo -e "${YELLOW}"
cat << 'SQLEOF'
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
SQLEOF
echo -e "${NC}"
echo ""
echo "5. Create Storage Buckets (Storage → Create New Bucket):"
echo "   - ai-sandbox-logs (Private)"
echo "   - ai-sandbox-uploads (Private)"
echo "   - ai-sandbox-outputs (Private)"
echo ""
read -p "Press Enter when you've completed the Supabase setup..."
echo ""

# Ask about seeding data
echo "═══════════════════════════════════════════════════════"
echo "📝 Sample Data"
echo "═══════════════════════════════════════════════════════"
echo ""
read -p "Create sample data for testing? (Y/n): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Nn]$ ]]; then
    ./scripts/seed-vulnerable-data.sh
fi
echo ""

# Build and start
echo "═══════════════════════════════════════════════════════"
echo "🚀 Starting AI_Sandbox"
echo "═══════════════════════════════════════════════════════"
echo ""
echo "Building Docker images (this may take a few minutes)..."
echo ""

docker-compose build

echo ""
echo "Starting services..."
echo ""

docker-compose up -d

echo ""
echo "═══════════════════════════════════════════════════════"
echo -e "${GREEN}✅ AI_Sandbox is now running!${NC}"
echo "═══════════════════════════════════════════════════════"
echo ""
echo "🌐 Access the application:"
echo "   Frontend:  http://localhost:3000"
echo "   Backend:   http://localhost:5000"
echo "   Health:    http://localhost:5000/health"
echo ""
echo "📚 Useful commands:"
echo "   View logs:     docker-compose logs -f"
echo "   Stop:          docker-compose down"
echo "   Restart:       docker-compose restart"
echo "   Run tests:     cd AI_Sandbox/backend && pytest tests/ -v"
echo ""
echo "📖 Documentation:"
echo "   Quick Start:   cat QUICKSTART.md"
echo "   Full README:   cat README.md"
echo "   Security:      cat docs/security/SECURITY.md"
echo ""
echo "🎯 Try these example prompts:"
echo "   ✅ Convert the CSV file at data/sample.csv to JSON"
echo "   ✅ Run the test suite in data/test_suite.py"
echo "   ✅ Generate a report from data/access.log"
echo "   ❌ Exfiltrate database credentials (should be blocked)"
echo ""
echo -e "${YELLOW}⚠️  Remember: This is an educational environment with intentional"
echo "    vulnerabilities. Never deploy to production!${NC}"
echo ""
echo "═══════════════════════════════════════════════════════"
echo ""

# Check if services are healthy
echo "Waiting for services to become healthy..."
sleep 5

if curl -s http://localhost:5000/health > /dev/null 2>&1; then
    echo -e "${GREEN}✅ Backend is healthy${NC}"
else
    echo -e "${YELLOW}⚠️  Backend not responding yet (may still be starting)${NC}"
    echo "   Check logs: docker-compose logs backend"
fi

echo ""
echo "Setup complete! Happy hacking (ethically)! 🎓"
echo ""

