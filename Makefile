.PHONY: install backend-install frontend-install pinecone-install dev backend-dev frontend-dev test lint format typecheck supabase-start supabase-stop supabase-reset pinecone-verify

install: backend-install frontend-install pinecone-install

backend-install:
	cd backend && python -m pip install -e ".[dev]"

frontend-install:
	cd frontend && npm install

pinecone-install:
	cd database-pinecone && python -m pip install -e ".[dev]"

dev:
	docker compose up --build

backend-dev:
	cd backend && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

frontend-dev:
	cd frontend && npm run dev

test:
	cd backend && pytest
	cd database-pinecone && pytest

lint:
	cd backend && ruff check .
	cd database-pinecone && ruff check .
	cd frontend && npm run lint

format:
	cd backend && ruff format .
	cd database-pinecone && ruff format .

typecheck:
	cd backend && mypy .
	cd database-pinecone && mypy .
	cd frontend && npm run typecheck

supabase-start:
	cd database-supabase && supabase start

supabase-stop:
	cd database-supabase && supabase stop

supabase-reset:
	cd database-supabase && supabase db reset

pinecone-verify:
	cd database-pinecone && python -m src.verify_index

