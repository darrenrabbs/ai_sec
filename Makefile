.PHONY: install test unit-test integration-test lint dash clean venv-clean build reinstall install-from-build check-version update-deps codelint docker-build docker-run docker-clean

# Versioning based on poetry
VERSION := $(shell poetry version -s)

# Default environment variables
INFRA_DIR ?= ./infra
CONFIG_FILE ?= ./config/config.yaml
DOCKER_DEV_IMAGE := ai_sec_dev_container
DOCKER_PROD_IMAGE := ai_sec_prod_container
DOCKER_CONTAINER := ai_sec

# Install project dependencies using Poetry, ensuring they are in sync with pyproject.toml
install:
	@echo "Checking if Poetry is installed..."
	poetry --version || (echo "Poetry is not installed, please install it first"; exit 1)
	poetry install --with dev  # Install all dependencies, including dev

# Recreate the virtual environment from scratch
venv-clean:
	@echo "Removing and recreating the virtual environment..."
	poetry env remove --all || true
	poetry install --with dev
	poetry env use python

# Run all tests (unit and integration)
test: unit-test integration-test

# Run unit tests only (with mocks)
unit-test:
	poetry run which pytest || (echo "pytest not found, check your dependencies"; exit 1)
	poetry run pytest -m "not integration"

# Run integration tests (real subprocesses)
integration-test:
	poetry run which pytest || (echo "pytest not found, check your dependencies"; exit 1)
	poetry run pytest -m "integration"

# Run linting on the infrastructure path if provided
lint:
ifndef INFRA_PATH
	$(error INFRA_PATH is not set. Please specify the path for infrastructure linting.)
endif
	@echo "Running lint on infrastructure at: $(INFRA_PATH)"
	poetry run ai_sec run $(INFRA_PATH)

# Run the Dash app using the generated report through ai_sec
dash:
	@echo "Starting the Dash app with report from: output/report.json"
	poetry run ai_sec --run-dash --config $(CONFIG_FILE) --output json:output/report.json

# Clean the project by removing unnecessary files, but keep the virtual environment
clean:
	rm -rf dist build .tox .coverage .pytest_cache .mypy_cache
	rm -rf .mypy_cache .pytest_cache .tox .coverage .coverage.* .cache .coverage.xml
	rm -rf __pycache__ */__pycache__ */*/__pycache__
	rm -rf .DS_Store
	find . -name "__pycache__" -exec rm -rf {} +
	find . -name "*.pyc" -exec rm -f {} +
	find . -name "*.pyo" -exec rm -f {} +
	find . -name "*.log" -exec rm -f {} +

# Build the package into a wheel file (without running lint)
build: test
	poetry build

# Reinstall the package locally using pip (clean + build + force-reinstall)
reinstall: clean install-from-build

# Install the package from the build artifacts and include dev dependencies
install-from-build: build
	pip install --force-reinstall dist/ai_sec-$(VERSION)-py3-none-any.whl
	poetry install --with dev

# Check poetry dependencies and versions
check-version:
	poetry check
	poetry lock --check

# Update all dependencies to their latest versions
update-deps:
	poetry update

# Run code linting tools on the source code (flake8, bandit, mypy)
codelint: install
	poetry run flake8 --config=.flake8 src
	poetry run bandit -r src
	poetry run mypy src tests

# Build the development Docker image
docker-build-dev:
	docker build -f Dockerfile.dev -t $(DOCKER_DEV_IMAGE) .

# Build the production Docker image
docker-build-prod:
	docker build -f Dockerfile -t $(DOCKER_PROD_IMAGE) .

# Run the development Docker container
docker-run-dev:
ifndef OPENAI_API_KEY
	$(error OPENAI_API_KEY is not set. Please export your OpenAI API Key.)
endif
	@if [ ! -d "$(INFRA_DIR)" ]; then \
		echo "Error: Specified directory '$(INFRA_DIR)' does not exist."; \
		exit 1; \
	fi
	@echo "Running development Docker container with INFRA_DIR=$(INFRA_DIR) and CONFIG_FILE=$(CONFIG_FILE)"
	docker run -it --rm \
		-e INFRA_DIR=/app/infra \
		-e OPENAI_API_KEY=$(OPENAI_API_KEY) \
		-v $(abspath $(INFRA_DIR)):/app/infra:ro \
		-v $(abspath $(CONFIG_FILE)):/app/config/config.yaml:ro \
		-p 8050:8050 \
		$(DOCKER_DEV_IMAGE)

# Run the production Docker container
docker-run-prod:
ifndef OPENAI_API_KEY
	$(error OPENAI_API_KEY is not set. Please export your OpenAI API Key.)
endif
	@if [ ! -d "$(INFRA_DIR)" ]; then \
		echo "Error: Specified directory '$(INFRA_DIR)' does not exist."; \
		exit 1; \
	fi
	@echo "Running production Docker container with INFRA_DIR=$(INFRA_DIR) and CONFIG_FILE=$(CONFIG_FILE)"
	docker run -it --rm \
		-e INFRA_DIR=/app/infra \
		-e OPENAI_API_KEY=$(OPENAI_API_KEY) \
		-v $(abspath $(INFRA_DIR)):/app/infra:ro \
		-v $(abspath $(CONFIG_FILE)):/app/config/config.yaml:ro \
		-p 8050:8050 \
		$(DOCKER_PROD_IMAGE)

# Stop and clean up Docker containers
docker-clean:
	docker rm -f $(DOCKER_CONTAINER) || true
	docker rmi -f $(DOCKER_DEV_IMAGE) || true
	docker rmi -f $(DOCKER_PROD_IMAGE) || true