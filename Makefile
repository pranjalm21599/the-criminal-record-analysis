# Criminal Network Analysis System - Makefile
# Run 'make help' to see all available commands

.PHONY: help up down ps logs health pipeline infra restart clean build backend nlp graph analysis ai frontend

# Default target
help:
	@echo "Criminal Network Analysis System - Available Commands:"
	@echo ""
	@echo "  make up          - Build if needed and start everything (detached)"
	@echo "  make down        - Stop all containers (data persists)"
	@echo "  make ps          - Show container status"
	@echo "  make logs        - Tail logs from every service"
	@echo "  make health      - Check all 6 /health endpoints"
	@echo "  make pipeline    - Load sample scenario end-to-end"
	@echo "  make infra       - Start only databases (Neo4j, Postgres, Mongo, Redis)"
	@echo "  make restart     - Rebuild and restart everything"
	@echo "  make clean       - Stop and DELETE all data volumes (full reset)"
	@echo "  make build       - Build all service images"
	@echo ""
	@echo "Individual service commands:"
	@echo "  make backend     - Rebuild and restart backend only"
	@echo "  make nlp         - Rebuild and restart NLP service only"
	@echo "  make graph       - Rebuild and restart graph service only"
	@echo "  make analysis    - Rebuild and restart analysis service only"
	@echo "  make ai          - Rebuild and restart AI service only"
	@echo "  make frontend    - Rebuild and restart frontend only"
	@echo ""
	@echo "Quick reset: make clean && make up && make pipeline"

# Build all services
build:
	docker compose build

# Start everything
up:
	docker compose up --build -d
	@echo ""
	@echo "Waiting for services to be ready..."
	@sleep 10
	@make health

# Stop everything (keep data)
down:
	docker compose down

# Show container status
ps:
	docker compose ps

# Tail all logs
logs:
	docker compose logs -f

# Tail logs for a specific service (usage: make logs-service SERVICE=backend)
logs-service:
	docker compose logs -f $(SERVICE)

# Health check all services
health:
	@python integration/health_check.py || true

# Load sample data pipeline
pipeline:
	python integration/data_pipeline.py

# Start only infrastructure
infra:
	docker compose up -d postgres mongo neo4j redis
	@echo "Waiting for databases..."
	@sleep 15
	@docker compose ps

# Restart everything (rebuild)
restart:
	docker compose down
	docker compose up --build -d
	@sleep 10
	@make health

# Full reset - DELETE ALL DATA
clean:
	@echo "WARNING: This will delete ALL data including databases!"
	@read -p "Are you sure? (y/N) " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker compose down -v; \
		docker volume prune -f; \
		echo "Clean complete."; \
	else \
		echo "Cancelled."; \
	fi

# Individual service rebuilds
backend:
	docker compose up -d --build backend

nlp:
	docker compose up -d --build nlp_service

graph:
	docker compose up -d --build graph_service

analysis:
	docker compose up -d --build analysis_service

ai:
	docker compose up -d --build ai_service

frontend:
	docker compose up -d --build frontend

# Development helpers
shell-backend:
	docker compose exec backend bash

shell-nlp:
	docker compose exec nlp_service bash

shell-graph:
	docker compose exec graph_service bash

shell-analysis:
	docker compose exec analysis_service bash

shell-ai:
	docker compose exec ai_service bash

shell-frontend:
	docker compose exec frontend sh

# Database access
psql:
	docker compose exec postgres psql -U cnas -d cnas

mongo-shell:
	docker compose exec mongo mongosh cnas

neo4j-shell:
	docker compose exec neo4j cypher-shell -u neo4j -p cnas_password

redis-cli:
	docker compose exec redis redis-cli

# Test commands
test-backend:
	docker compose exec backend pytest -v

test-nlp:
	docker compose exec nlp_service pytest -v

test-graph:
	docker compose exec graph_service pytest -v

test-analysis:
	docker compose exec analysis_service pytest -v

test-ai:
	docker compose exec ai_service pytest -v

test-frontend:
	docker compose exec frontend npm test

# Install/update dependencies
deps-backend:
	docker compose exec backend pip install -r requirements.txt

deps-nlp:
	docker compose exec nlp_service pip install -r requirements.txt

deps-graph:
	docker compose exec graph_service pip install -r requirements.txt

deps-analysis:
	docker compose exec analysis_service pip install -r requirements.txt

deps-ai:
	docker compose exec ai_service pip install -r requirements.txt

deps-frontend:
	docker compose exec frontend npm install