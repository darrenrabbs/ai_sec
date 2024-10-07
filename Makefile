.PHONY: install test unit-test integration-test lint dash clean build reinstall install-from-build

# Versioning based on poetry
VERSION := $(shell poetry version -s)

# Install project dependencies using Poetry and ensure a new virtual environment is created, including dev dependencies
install:
	# Remove any existing virtual environments
	poetry env remove --all || true
	# Install dependencies (including dev dependencies) and create a new environment
	poetry install --with dev
	# Activate the new virtual environment
	poetry env use python

# Run all tests (unit and integration)
test: unit-test integration-test

# Run unit tests only (with mocks)
unit-test:
	# Verify the pytest is installed and run unit tests
	poetry run which pytest || (echo "pytest not found, check your dependencies"; exit 1)
	poetry run pytest -m "not integration"

# Run integration tests (real subprocesses)
integration-test:
	# Verify the pytest is installed and run integration tests
	poetry run which pytest || (echo "pytest not found, check your dependencies"; exit 1)
	poetry run pytest -m "integration"

# Run linting on the infrastructure path if provided
# Run linting on the infrastructure path if provided
lint:
ifndef INFRA_PATH
	$(error INFRA_PATH is not set. Please specify the path for infrastructure linting.)
endif
	@echo "Running lint on infrastructure at: $(INFRA_PATH)"
	poetry run infralint run $(INFRA_PATH)

# Run the Dash app using the generated report through infralint
dash:
	@echo "Starting the Dash app with report from: output/report.json"
	poetry run infralint --run-dash --config ~/.infralint/config.yaml --output json:output/report.json

# Clean the project by removing unnecessary files
clean:
	poetry env remove --all || true
	rm -rf dist build
	rm -rf .mypy_cache .pytest_cache
	find . -name "__pycache__" -exec rm -rf {} +
	find . -name "*.pyc" -exec rm -rf {} +

# Build the package into a wheel file
build:
	poetry build

# Reinstall the package locally using pip (clean + build + force-reinstall)
reinstall: clean build install-from-build

# Install the package from the build artifacts and include dev dependencies
install-from-build: build
	pip install --force-reinstall dist/infralint-$(VERSION)-py3-none-any.whl
	poetry install --with dev  # Ensure dev dependencies are installed after the build

codelint: install
	poetry run flake8 --config=.flake8 src
	poetry run bandit -r src
	poetry run mypy src tests