# Atajos. Todo corre dentro de Docker.
.PHONY: up down logs test openapi lock add

up:       ## Levanta el MID con el simulador de los servicios de los que depende (http://localhost:8100)
	docker compose --profile simulado up -d --build

down:     ## Detiene todo
	docker compose --profile simulado down

logs:
	docker compose logs -f mid

test:     ## Pruebas (sin red: los servicios externos se simulan)
	docker compose --profile test run --rm --build test

openapi:  ## Regenera docs/openapi.json y su versión 3.0.3 (la que importa el API Management)
	docker compose run --rm --no-deps -T mid python -c "import json; from app.main import app; print(json.dumps(app.openapi(), ensure_ascii=False, indent=2))" > docs/openapi.json
	docker run --rm --user $(shell id -u):$(shell id -g) -v $(CURDIR):/w -w /w python:3.12-slim python -I scripts/openapi_30.py docs/openapi.json docs/openapi-3.0.3.json

UV = docker run --rm --user $(shell id -u):$(shell id -g) -e HOME=/tmp -e UV_CACHE_DIR=/tmp/uv-cache \
     -v $(CURDIR):/work -w /work ghcr.io/astral-sh/uv:python3.12-bookworm-slim uv

lock:     ## Re-resuelve y actualiza uv.lock
	$(UV) lock

add:      ## Agrega una dependencia: make add pkg=httpx  (dev: make add pkg="--dev pytest-cov")
	$(UV) add $(pkg)
