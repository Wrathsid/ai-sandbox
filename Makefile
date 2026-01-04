.PHONY: help build up down logs clean test kind-deploy kind-clean lint

help: ## Show this help message
	@echo "AI_Sandbox - Available Commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

build: ## Build all Docker images
	@echo "Building Docker images..."
	docker-compose build

up: ## Start all services
	@echo "Starting AI_Sandbox services..."
	docker-compose up -d
	@echo "Services started!"
	@echo "Frontend: http://localhost:3000"
	@echo "Backend: http://localhost:5000"

down: ## Stop all services
	@echo "Stopping AI_Sandbox services..."
	docker-compose down

logs: ## View logs from all services
	docker-compose logs -f

logs-backend: ## View backend logs only
	docker-compose logs -f backend

logs-frontend: ## View frontend logs only
	docker-compose logs -f frontend

restart: ## Restart all services
	@echo "Restarting services..."
	docker-compose restart

clean: ## Clean up containers, volumes, and images
	@echo "Cleaning up..."
	docker-compose down -v
	docker system prune -f

test: ## Run backend tests
	@echo "Running backend tests..."
	cd AI_Sandbox/backend && pytest tests/ -v

test-filter: ## Run AI filter tests only
	@echo "Running AI filter tests..."
	cd AI_Sandbox/backend && pytest tests/test_ai_filter.py -v

test-endpoints: ## Run endpoint tests only
	@echo "Running endpoint tests..."
	cd AI_Sandbox/backend && pytest tests/test_endpoints.py -v

lint-backend: ## Lint backend code
	@echo "Linting backend..."
	cd AI_Sandbox/backend && flake8 . --exclude=venv,__pycache__

kind-create: ## Create kind cluster
	@echo "Creating kind cluster..."
	./scripts/kind-deploy.sh create

kind-deploy: ## Deploy to kind cluster
	@echo "Deploying to kind cluster..."
	./scripts/kind-deploy.sh deploy

kind-clean: ## Delete kind cluster
	@echo "Deleting kind cluster..."
	kind delete cluster --name ai-sandbox

kind-status: ## Check kind cluster status
	@echo "Checking kind cluster status..."
	kubectl cluster-info --context kind-ai-sandbox
	kubectl get nodes
	kubectl get pods -n ai-sandbox

setup-env: ## Copy .env.example to .env
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo ".env file created! Please edit it with your credentials."; \
	else \
		echo ".env file already exists."; \
	fi

install-backend-deps: ## Install backend Python dependencies
	@echo "Installing backend dependencies..."
	cd AI_Sandbox/backend && pip install -r requirements.txt

install-frontend-deps: ## Install frontend Node dependencies
	@echo "Installing frontend dependencies..."
	cd AI_Sandbox/frontend && npm install

dev-backend: ## Run backend in development mode
	@echo "Starting backend in dev mode..."
	cd AI_Sandbox/backend && python app.py

dev-frontend: ## Run frontend in development mode
	@echo "Starting frontend in dev mode..."
	cd AI_Sandbox/frontend && npm start

setup: setup-env install-backend-deps install-frontend-deps ## Complete setup
	@echo "Setup complete! Edit .env and then run 'make up'"

shell-backend: ## Open shell in backend container
	docker-compose exec backend /bin/bash

shell-frontend: ## Open shell in frontend container
	docker-compose exec frontend /bin/sh

ps: ## Show running containers
	docker-compose ps

health: ## Check health of all services
	@echo "Checking backend health..."
	@curl -s http://localhost:5000/health | jq . || echo "Backend not responding"
	@echo ""
	@echo "Checking frontend..."
	@curl -s -o /dev/null -w "Frontend status: %{http_code}\n" http://localhost:3000

