# Criminal Network Analysis System - Makefile
# Run 'make help' to see all available commands

.PHONY: help up down ps logs health pipeline infra restart clean build api frontend

# Default target
help:
	@echo "Criminal Network Analysis System - Available Commands:"
	@echo ""
	@echo "  make up          - Build if needed and start the 3-container stack"
	@echo "  make down        - Stop all containers (data persists)"
	@echo "  make ps          - Show container status"
	@echo "  make logs        - Tail logs from every container"
	@echo "  make health      - Check API (:8000) and Frontend (:5173)"
	@echo "  make pipeline    - Load sample scenario end-to-end"
	@echo "  make infra       - Start only Neo4j"
	@echo "  make restart     - Rebuild and restart everything"
	@echo "  make clean       - Stop and DELETE all data volumes (full reset)"
	@echo "  make build       - Build API and Frontend images"
	@echo ""
	@echo "Individual service commands:"
	@echo "  make api         - Rebuild and restart unified API only"
	@echo "  make frontend    - Rebuild and restart frontend only"

build:
	docker compose build

up:
	docker compose up --build -d
	@echo ""
	@echo "Waiting for services to be ready..."
	@sleep 10
	@make health

down:
	docker compose down

ps:
	docker compose ps

logs:
	docker compose logs -f

logs-service:
	docker compose logs -f $(SERVICE)

health:
	@python integration/health_check.py || true

pipeline:
	python integration/data_pipeline.py

infra:
	docker compose up -d neo4j
	@echo "Waiting for Neo4j..."
	@sleep 15
	@docker compose ps

restart:
	docker compose down
	docker compose up --build -d
	@sleep 10
	@make health

clean:
	@echo "WARNING: This will delete ALL data including Neo4j and SQLite volumes!"
	@read -p "Are you sure? (y/N) " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker compose down -v; \
		docker volume prune -f; \
		echo "Clean complete."; \
	else \
		echo "Cancelled."; \
	fi

api:
	docker compose up -d --build api

frontend:
	docker compose up -d --build frontend

shell-api:
	docker compose exec api bash

shell-frontend:
	docker compose exec frontend sh

neo4j-shell:
	docker compose exec neo4j cypher-shell -u neo4j -p cnas_password
