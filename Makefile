.PHONY: install test unit-test integration-test lint dash clean venv-clean build reinstall install-from-build check-version update-deps codelint

# Versioning based on poetry
VERSION := $(shell poetry version -s)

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
	poetry run infralint run $(INFRA_PATH)

# Run the Dash app using the generated report through infralint
dash:
	@echo "Starting the Dash app with report from: output/report.json"
	poetry run infralint --run-dash --config ~/.infralint/config.yaml --output json:output/report.json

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
	pip install --force-reinstall dist/infralint-$(VERSION)-py3-none-any.whl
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