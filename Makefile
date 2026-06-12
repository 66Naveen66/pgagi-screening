# RAG Interview Platform — common dev tasks.  Usage: `make <target>`
PY := backend/.venv/bin/python
PDF ?= /Users/naveenadharsh/PGAGI/2019BurkovTheHundred-pageMachineLearning.pdf

.PHONY: backend frontend test ingest up down

backend:        ## Run the FastAPI backend (reload)
	PYTHONPATH=backend backend/.venv/bin/uvicorn app.main:app --reload --port 8000

frontend:       ## Run the Next.js dev server
	npm run dev --prefix frontend

test:           ## Run the backend test suite
	PYTHONPATH=backend $(PY) -m pytest backend/tests -q

ingest:         ## Ingest ALL role corpora from backend/data/corpus/
	PYTHONPATH=backend $(PY) scripts/ingest_all.py

up:             ## Build + run the full Docker stack
	docker compose up --build

down:           ## Stop the Docker stack
	docker compose down
