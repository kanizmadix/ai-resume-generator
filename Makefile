.PHONY: install dev test lint format docker-build docker-run clean

PYTHON ?= python3
PORT   ?= 8000

install:
	$(PYTHON) -m pip install -r requirements.txt

dev:
	uvicorn main:app --reload --host 0.0.0.0 --port $(PORT)

test:
	pytest tests/ -q

lint:
	ruff check .

format:
	ruff check --fix .
	ruff format .

docker-build:
	docker build -t resume-generator:latest .

docker-run:
	docker run --rm -p $(PORT):8000 --env-file .env resume-generator:latest

clean:
	rm -rf __pycache__ */__pycache__ .pytest_cache .ruff_cache *.egg-info build dist
