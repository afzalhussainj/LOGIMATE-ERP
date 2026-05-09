.PHONY: help build up down restart logs shell migrate makemigrations createsuperuser test lint format bootstrap

help:  ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'

build:  ## Build Docker containers
	docker-compose build

up:  ## Start all services
	docker-compose up -d

down:  ## Stop all services
	docker-compose down

restart:  ## Restart all services
	docker-compose restart

logs:  ## View logs
	docker-compose logs -f

shell:  ## Open Django shell
	docker-compose exec api python manage.py shell

bash:  ## Open bash shell in api container
	docker-compose exec api bash

migrate:  ## Run database migrations
	docker-compose exec api python manage.py migrate

makemigrations:  ## Create new migrations
	docker-compose exec api python manage.py makemigrations

createsuperuser:  ## Create a superuser
	docker-compose exec api python manage.py createsuperuser

bootstrap:  ## Bootstrap the database with initial data
	docker-compose exec api python manage.py bootstrap

test:  ## Run tests
	docker-compose exec api pytest

test-cov:  ## Run tests with coverage report
	docker-compose exec api pytest --cov=apps --cov-report=html --cov-report=term

lint:  ## Run linters
	docker-compose exec api ruff check .
	docker-compose exec api mypy apps/

format:  ## Format code
	docker-compose exec api black .
	docker-compose exec api ruff check --fix .

clean:  ## Clean up containers and volumes
	docker-compose down -v
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf htmlcov/ .coverage .pytest_cache/ .mypy_cache/ .ruff_cache/

setup:  ## Initial setup - copy .env, build, migrate, bootstrap
	cp .env.example .env
	docker-compose build
	docker-compose up -d
	sleep 5
	docker-compose exec api python manage.py migrate
	docker-compose exec api python manage.py bootstrap
	@echo ""
	@echo "Setup complete! Access the API at http://localhost:8000/api/v1/"
	@echo "Swagger docs at http://localhost:8000/api/v1/docs/"
