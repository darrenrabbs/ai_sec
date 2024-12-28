.PHONY: install test unit-test integration-test lint dash clean venv-clean build reinstall install-from-build check-version update-deps codelint docker-build docker-run docker-clean docker-tag docker-push docker-check-tag

# Versioning based on poetry
VERSION := $(shell poetry version -s)

# Default environment variables
INFRA_DIR ?= ./infra
CONFIG_FILE ?= ./config/config.yaml
DOCKER_DEV_IMAGE := ai_sec_container
DOCKER_PROD_IMAGE := darrendev80/ai_sec
DOCKER_CONTAINER := ai_sec
PLATFORM ?= linux/amd64 # Default platform for production Docker builds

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

# Build the development Docker image for local platform
docker-build-dev:
	docker build -f Dockerfile.dev -t $(DOCKER_DEV_IMAGE) .

# Build the production Docker image for production platform
docker-build-prod:
	docker buildx build --platform $(PLATFORM) -f Dockerfile -t $(DOCKER_PROD_IMAGE):$(VERSION) .

# Push the production Docker image to Docker Hub
docker-push-prod: docker-build-prod
	docker buildx build --platform $(PLATFORM) -f Dockerfile -t $(DOCKER_PROD_IMAGE):$(VERSION) --push .
	docker buildx build --platform $(PLATFORM) -f Dockerfile -t $(DOCKER_PROD_IMAGE):latest --push .

# Tag the production Docker image with version and latest
docker-tag-prod:
	docker tag $(DOCKER_PROD_IMAGE):$(VERSION) $(DOCKER_PROD_IMAGE):latest

# Build, tag, and push the production Docker image
docker-release-prod:
ifndef VERSION
	$(error VERSION is not set. Please define the VERSION variable.)
endif
	@echo "Building production Docker image..."
	docker buildx build --platform $(PLATFORM) -f Dockerfile -t $(DOCKER_PROD_IMAGE):$(VERSION) --push .
	@echo "Tagging production Docker image as latest..."
	docker tag $(DOCKER_PROD_IMAGE):$(VERSION) $(DOCKER_PROD_IMAGE):latest
	@echo "Pushing latest tag to Docker Hub..."
	docker buildx build --platform $(PLATFORM) -f Dockerfile -t $(DOCKER_PROD_IMAGE):latest --push .

# Check if the Docker tag exists remotely
docker-check-tag:
	@if docker manifest inspect $(DOCKER_PROD_IMAGE):$(VERSION) > /dev/null 2>&1; then \
		echo "Error: Tag $(VERSION) already exists on remote. Aborting."; \
		exit 1; \
	fi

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

docker-run-dev-no-dash:
ifndef OPENAI_API_KEY
	$(error OPENAI_API_KEY is not set. Please export your OpenAI API Key.)
endif
	@if [ ! -d "$(INFRA_DIR)" ]; then \
		echo "Error: Specified directory '$(INFRA_DIR)' does not exist."; \
		exit 1; \
	fi
	@echo "Running development Docker container (no dashboard) with INFRA_DIR=$(INFRA_DIR) and CONFIG_FILE=$(CONFIG_FILE)"
	docker run -it --rm \
		-e INFRA_DIR=/app/infra \
		-e OPENAI_API_KEY=$(OPENAI_API_KEY) \
		-v $(abspath $(INFRA_DIR)):/app/infra:ro \
		-v $(abspath $(CONFIG_FILE)):/app/config/config.yaml:ro \
		-p 8050:8050 \
		$(DOCKER_DEV_IMAGE) --no-dash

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
		$(DOCKER_PROD_IMAGE):$(VERSION)

# Stop and clean up Docker containers
docker-clean:
	docker rm -f $(DOCKER_CONTAINER) || true
	docker rmi -f $(DOCKER_DEV_IMAGE) || true
	docker rmi -f $(DOCKER_PROD_IMAGE):$(VERSION) || true
	docker rmi -f $(DOCKER_PROD_IMAGE):latest || true

# Code linting with flake8, bandit, and mypy
codelint: install
	poetry run flake8 --config=.flake8 src
	poetry run bandit -r src
	poetry run mypy src tests