# AI_Sandbox Project Structure

Complete file tree and organization of the AI_Sandbox repository.

```
AI_Sandbox/
│
├── README.md                          # Main documentation
├── QUICKSTART.md                      # Quick start guide
├── PROJECT_STRUCTURE.md              # This file
├── .gitignore                        # Git ignore rules
├── .env.example                      # Environment template (blocked by gitignore)
├── docker-compose.yml                # Docker Compose configuration
├── Makefile                          # Build and deployment commands
│
├── backend/                          # Flask API Backend
│   ├── app.py                        # Main Flask application
│   ├── ai_filter.py                  # AI safety filter module
│   ├── ai_client.py                  # Gemini API client
│   ├── k8s_client.py                 # Kubernetes job executor
│   ├── storage.py                    # Supabase Storage client
│   ├── db.py                         # Supabase Database client
│   ├── requirements.txt              # Python dependencies
│   ├── Dockerfile                    # Backend container image
│   │
│   ├── executor_template/            # Job execution scripts
│   │   └── run_task.sh               # Task wrapper script
│   │
│   └── tests/                        # Backend tests
│       ├── __init__.py
│       ├── pytest.ini                # Pytest configuration
│       ├── test_ai_filter.py         # AI filter unit tests
│       └── test_endpoints.py         # API endpoint tests
│
├── frontend/                         # React Frontend
│   ├── package.json                  # Node dependencies
│   ├── Dockerfile                    # Frontend container image
│   ├── nginx.conf                    # Nginx configuration
│   ├── tailwind.config.js            # Tailwind CSS config
│   ├── postcss.config.js             # PostCSS config
│   │
│   ├── public/                       # Static files
│   │   └── index.html                # HTML template
│   │
│   └── src/                          # React source code
│       ├── index.jsx                 # App entry point
│       ├── index.css                 # Global styles
│       ├── App.jsx                   # Main App component
│       │
│       └── components/               # React components
│           ├── PromptComposer.jsx    # Prompt input form
│           ├── JobStatus.jsx         # Job status viewer
│           └── NetworkDiagram.jsx    # Architecture diagram (SVG)
│
├── k8s/                              # Kubernetes Manifests
│   ├── namespace.yaml                # Namespace and quotas
│   ├── networkpolicy.yaml            # Network policies
│   ├── rbac.yaml                     # RBAC roles and bindings
│   └── job-runner-template.yaml     # Job template with security context
│
├── scripts/                          # Deployment and utility scripts
│   ├── kind-deploy.sh                # Kind cluster deployment
│   ├── run-job-direct.sh             # Docker fallback executor
│   ├── seed-vulnerable-data.sh       # Create sample data
│   └── build-and-load-kind-images.sh # Build and load images to kind
│
└── docs/                             # Documentation
    ├── security_considerations.md    # Security vulnerabilities & fixes
    ├── automation_tasks.md           # Allowed tasks & examples
    └── dev_notes.md                  # Development guide & migration

```

## Directory Descriptions

### `/backend` - Flask API Backend

The backend is a Flask REST API that:
- Accepts natural language prompts
- Filters requests through AI safety checks
- Calls Gemini API to synthesize execution plans
- Executes jobs in Kubernetes or Docker
- Stores metadata in Supabase PostgreSQL
- Uploads logs to Supabase Storage

**Key Files:**
- `app.py` - Main Flask application with all API endpoints
- `ai_filter.py` - Multi-layer safety filter (denylist, whitelist, intent classification)
- `ai_client.py` - Gemini API integration with safe prompting
- `k8s_client.py` - Job execution in Kubernetes or Docker fallback
- `storage.py` - Supabase Storage client wrapper
- `db.py` - Supabase Database client wrapper

### `/frontend` - React UI

Modern React + Tailwind CSS single-page application:
- Beautiful, responsive UI
- Real-time job status updates
- Interactive network diagram
- Client-side prompt warnings
- Job history viewer

**Key Components:**
- `PromptComposer.jsx` - Main prompt input with validation
- `JobStatus.jsx` - Real-time job status and logs
- `NetworkDiagram.jsx` - SVG architecture visualization

### `/k8s` - Kubernetes Manifests

Production-ready Kubernetes configurations with security hardening:
- Namespace isolation with resource quotas
- Network policies restricting traffic
- RBAC with minimal permissions
- Pod security contexts (non-root, no privilege escalation)
- Job templates with security constraints

### `/scripts` - Deployment Scripts

Bash scripts for deployment and development:
- `kind-deploy.sh` - Complete kind cluster setup and deployment
- `run-job-direct.sh` - Execute jobs directly in Docker (fallback)
- `seed-vulnerable-data.sh` - Create sample data for testing
- `build-and-load-kind-images.sh` - Build and load Docker images

### `/docs` - Documentation

Comprehensive documentation:
- `security_considerations.md` - Intentional vulnerabilities and how to fix them
- `automation_tasks.md` - 10 allowed task types with examples
- `dev_notes.md` - Development guide, filter tuning, AWS migration

## Key Technologies

### Backend Stack
- **Flask** - Python web framework
- **Google Gemini** - AI for task synthesis
- **Supabase** - PostgreSQL database + S3-compatible storage
- **Kubernetes** - Job orchestration
- **Docker** - Containerization

### Frontend Stack
- **React** - UI framework
- **Tailwind CSS** - Utility-first styling
- **Axios** - HTTP client
- **SVG** - Network diagram

### Infrastructure
- **Docker Compose** - Local development
- **Kind/Minikube** - Local Kubernetes
- **Nginx** - Frontend web server
- **Gunicorn** - Python WSGI server

## Data Flow

```
User Input (Frontend)
    ↓
[Client-side Warning]
    ↓
POST /api/v1/prompt
    ↓
[Server-side Filter]
    ↓
[Gemini AI Synthesis]
    ↓
[Action Validation]
    ↓
[Job Creation in DB]
    ↓
[Execute in K8s/Docker]
    ↓
[Store Logs in Storage]
    ↓
[Return Status to User]
```

## Configuration Files

- `.env` - Environment variables (created from .env.example)
- `docker-compose.yml` - Service definitions
- `Makefile` - Common commands
- `package.json` - Frontend dependencies
- `requirements.txt` - Backend dependencies
- `tailwind.config.js` - Styling configuration
- `pytest.ini` - Test configuration

## Environment Variables

See `.env.example` or `QUICKSTART.md` for complete list.

**Critical Variables:**
- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` - Database/Storage
- `GEMINI_API_KEY` - AI integration
- `K8S_ENABLED` - Enable Kubernetes job runner
- `AI_FILTER_STRICT_MODE` - Safety filter strictness

## Build Artifacts

Generated during build (not in git):
- `frontend/node_modules/` - Node dependencies
- `frontend/build/` - Production frontend build
- `backend/__pycache__/` - Python bytecode
- `backend/.pytest_cache/` - Test cache
- `.env` - Local environment config

## Testing

```
backend/tests/
├── test_ai_filter.py      # 30+ tests for safety filter
└── test_endpoints.py      # Integration tests for API
```

Run tests:
```bash
cd backend
pytest tests/ -v
```

## Scripts Usage

```bash
# Setup
make setup                    # Install dependencies
./scripts/seed-vulnerable-data.sh  # Create sample data

# Development
make up                       # Start all services
make logs                     # View logs
make test                     # Run tests

# Kubernetes
./scripts/kind-deploy.sh create     # Create cluster
./scripts/kind-deploy.sh deploy     # Deploy to cluster
./scripts/kind-deploy.sh status     # Check status
./scripts/kind-deploy.sh logs <job> # View job logs

# Cleanup
make down                     # Stop services
make clean                    # Remove all containers/volumes
```

## Security Layers

1. **Client-side** (frontend) - Fast feedback, bypassable
2. **Server-side Filter** (backend/ai_filter.py) - Cannot bypass
3. **AI Refusal** (Gemini) - Model-level safety
4. **Action Whitelist** - Only allowed actions
5. **Script Validation** - Code analysis
6. **Execution Isolation** - Sandboxed containers
7. **Network Policies** - Restricted network access
8. **Resource Limits** - CPU/memory/time constraints

## Development Workflow

1. Edit code
2. Run tests: `make test`
3. Check logs: `make logs`
4. Rebuild: `make build && make up`
5. Test endpoints manually
6. Review security implications

## Production Considerations

⚠️ **DO NOT deploy as-is to production!**

Required hardening:
- Add authentication (OAuth2, JWT)
- Enable TLS/SSL
- Use AWS RDS (not Supabase)
- Use AWS S3 (not Supabase Storage)
- Implement proper secrets management
- Add comprehensive monitoring
- Enable security scanning
- Implement rate limiting with Redis
- Review and strengthen AI filter rules

See `docs/dev_notes.md` for AWS migration guide.

## File Sizes (Approximate)

```
Backend Python:   ~15 files, ~3,500 lines
Frontend React:   ~8 files, ~1,500 lines  
Kubernetes:       4 manifests
Scripts:          4 shell scripts
Documentation:    ~150KB of docs
Tests:            ~600 lines of tests
```

## License

MIT License - Educational Use Only

---

For questions, issues, or contributions, see the main README.md.

