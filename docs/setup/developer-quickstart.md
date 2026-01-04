# Developer Quickstart

Get the AI Sandbox running locally in under 10 minutes.

---

## Prerequisites

- Python 3.11+
- Node.js 18+
- Docker Desktop (optional, for local K8s)
- Git

---

## 🚀 Quick Setup (Local Development)

### 1. Clone the Repository
```bash
git clone https://github.com/Wrathsid/ai-sandbox.git
cd ai-sandbox
```

### 2. Backend Setup (5 minutes)

```bash
# Navigate to backend
cd AI_Sandbox/backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Edit .env and add your API keys:
# GROQ_API_KEY=your_groq_api_key_here
# FLASK_SECRET_KEY=your_random_secret_key_here

# Run database migrations (if needed)
python db.py  # Creates tables

# Start the backend
python app.py
```

Backend will start on `http://localhost:5000`

### 3. Frontend Setup (3 minutes)

```bash
# Open new terminal
cd AI_Sandbox/frontend

# Install dependencies
npm install

# Start development server
npm start
```

Frontend will open at `http://localhost:3000`

---

## 🐳 Docker Compose (Alternative)

For a containerized setup:

```bash
# From project root
docker-compose up

# Backend: http://localhost:5000
# Frontend: http://localhost:3000
```

Stop with `Ctrl+C` or `docker-compose down`

---

## ✅ Verify Setup

### Test Backend
```bash
curl http://localhost:5000/health
# Should return: {"status": "healthy"}
```

### Test Frontend
Open `http://localhost:3000` in your browser.

---

## 🧪 Run Tests

### Backend Tests
```bash
cd AI_Sandbox/backend
pytest tests/ -v
```

### Frontend Tests (if available)
```bash
cd AI_Sandbox/frontend
npm test
```

---

## 🔧 Common Tasks

### Add a New Attack Module
```bash
cd AI_Sandbox/backend/attack_modules

# Create new_module.py
cp sql_injection.py my_new_module.py

# Edit my_new_module.py with your logic

# Register in security_scanner.py:
# from attack_modules.my_new_module import my_scan_function
```

### Update Dependencies
```bash
# Backend
cd AI_Sandbox/backend
pip install --upgrade package_name
pip freeze > requirements.txt

# Frontend
cd AI_Sandbox/frontend
npm update package_name
```

### Run Linting
```bash
# Python
cd AI_Sandbox/backend
flake8 .
black --check .

# JavaScript
cd AI_Sandbox/frontend
npm run lint
```

---

## 🐛 Troubleshooting

### Backend won't start
```bash
# Check Python version
python --version  # Should be 3.11+

# Verify .env file exists
cat AI_Sandbox/backend/.env

# Check logs
python app.py  # Look for error messages
```

### Frontend errors
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install

# Check Node version
node --version  # Should be 18+
```

### Database errors
```bash
# Reset database (development only)
cd AI_Sandbox/backend
rm -f *.db  # Remove SQLite databases
python db.py  # Recreate tables
```

---

## 📚 Next Steps

1. **Read the Docs**: [Project Context](../reference/project-context.md)
2. **Try Attack Labs**: [Attack Scenarios](../labs/attack-scenarios.md)
3. **Review API**: [API Reference](../reference/API.md)
4. **Deploy to AWS**: [Deployment Guide](deployment-guide.md)

---

## 🤝 Contributing

Before submitting PRs:

1. Run tests: `pytest` and `npm test`
2. Run linting: `flake8 .` and `npm run lint`
3. Update docs if adding features
4. Follow [Contributing Guidelines](../../CONTRIBUTING.md)

---

## 💡 Pro Tips

- Use `docker-compose` for isolated development
- Enable debug mode: `FLASK_DEBUG=1` in `.env`
- Use `pytest --cov` for test coverage
- Check [Troubleshooting Guide](../reference/TROUBLESHOOTING.md) for common issues

---

## 🆘 Need Help?

- 📖 [Full Documentation](../README.md)
- 🐛 [Report Issues](https://github.com/Wrathsid/ai-sandbox/issues)
- 💬 [Discussions](https://github.com/Wrathsid/ai-sandbox/discussions)
