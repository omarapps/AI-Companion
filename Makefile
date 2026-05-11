.PHONY: dev dev-backend dev-frontend build docker-up docker-down lint test clean

dev:
	@echo "Starting both backend and frontend in dev mode..."
	docker compose -f docker-compose.dev.yml up

dev-backend:
	@echo "Starting backend only..."
	cd backend && uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend:
	@echo "Starting frontend only..."
	cd frontend && npm run dev

build:
	@echo "Building Docker images..."
	docker compose build

docker-up:
	docker compose up -d

docker-down:
	docker compose down

lint:
	cd backend && ruff check .
	cd frontend && npx eslint src/

test:
	cd backend && pytest

clean:
	rm -rf data/
	rm -rf frontend/node_modules/
	rm -rf frontend/dist/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
