# Common make commands for video-bot project

# Development
run-dev:
	docker compose -f docker-compose.dev.yaml up --build

test:
	pytest tests/ -v --cov=.

lint:
	black --check api/ models/ bot/ web/
	ruff check api/ models/ bot/ web/
	mypy api/ models/ bot/

format:
	black api/ models/ bot/ web/
	ruff check api/ models/ bot/ web/ --fix

# Docker
build:
	docker compose -f docker-compose.dev.yaml build

stop:
	docker compose -f docker-compose.dev.yaml down

logs:
	docker compose -f docker-compose.dev.yaml logs -f

# API Endpoints
health-check:
	curl http://localhost:8001/health

api-docs:
	open http://localhost:8001/docs

# Database
db-migrate:
	alembic upgrade head

db-shell:
	docker compose -f docker-compose.dev.yaml exec db pg_isready && psql -U user -d viewbot

redis-cli:
	docker compose -f docker-compose.dev.yaml exec redis redis-cli

# Clean up
clean:
	find . -type d -name "__pycache__" -exec rm -r {} +
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".pytest_cache" -exec rm -r {} +
	docker compose -f docker-compose.dev.yaml down -v

# Deployment
deploy-local:
	pip install -r requirements.txt
	uvicorn api.app:app --host 0.0.0.0 --port 8000 --reload

docker-build-push:
	docker build -t video-bot-api:${GITHUB_SHA} .
	docker push video-bot-api:${GITHUB_SHA}

# Useful aliases
alias run-dev='make -C $(pwd) run-dev'
alias test='make -C $(pwd) test'
alias lint='make -C $(pwd) lint'
