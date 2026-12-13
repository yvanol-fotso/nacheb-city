ENVFILES = --env-file backend/.env $(if $(wildcard frontend/.env),--env-file frontend/.env)
DEV = docker compose -f infrastructure/docker/docker-compose.dev.yml $(ENVFILES)
PROD = docker compose -f infrastructure/docker/docker-compose.prod.yml $(ENVFILES)

dev:
	$(DEV) up --build
dev-down:
	$(DEV) down
prod:
	$(PROD) up -d --build
prod-with-db:
	$(PROD) --profile local-db up -d --build
backup:
	./infrastructure/scripts/backup.sh
test:
	cd backend && pip install -q -r requirements-dev.txt && pytest -q
seed:
	$(DEV) exec backend python -m app.cli seed
seed-reset:
	$(DEV) exec backend python -m app.cli seed --reset
clear-data:
	$(DEV) exec backend python -m app.cli clear
