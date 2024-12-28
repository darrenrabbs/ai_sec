# Developer Guide: AI Sec Project

This guide provides detailed instructions on using the `Makefile` to streamline common tasks, including building Docker images, running tests, and deploying to Docker Hub. It's intended for developers working on the AI Sec project.

## Makefile Targets

### General Commands

| Target                  | Description                                                   |
| ----------------------- | ------------------------------------------------------------- |
| `make install`          | Installs project dependencies using Poetry.                   |
| `make clean`            | Cleans up unnecessary files from the project directory.       |
| `make venv-clean`       | Recreates the Python virtual environment from scratch.        |
| `make test`             | Runs all tests (unit and integration).                        |
| `make unit-test`        | Runs only unit tests.                                         |
| `make integration-test` | Runs only integration tests.                                  |
| `make codelint`         | Runs linting tools on the source code (flake8, bandit, mypy). |

### Docker Commands

| Target                   | Description                                                                |
| ------------------------ | -------------------------------------------------------------------------- |
| `make docker-build-dev`  | Builds the development Docker image.                                       |
| `make docker-build-prod` | Builds the production Docker image with the platform set to `linux/amd64`. |
| `make docker-tag-prod`   | Tags the production Docker image with both the version and `latest`.       |
| `make docker-push-prod`  | Pushes the production Docker image to Docker Hub with versioned tags.      |
| `make docker-run-dev`    | Runs the development Docker container locally.                             |
| `make docker-run-prod`   | Runs the production Docker container locally.                              |
| `make docker-clean`      | Cleans up all Docker containers and images related to the project.         |

### Environment Variables

| Variable      | Default Value          | Description                                   |
| ------------- | ---------------------- | --------------------------------------------- |
| `INFRA_DIR`   | `./infra`              | Path to the infrastructure directory to lint. |
| `CONFIG_FILE` | `./config/config.yaml` | Path to the configuration file.               |
| `PLATFORM`    | `linux/amd64`          | Target platform for Docker image builds.      |

### Examples

```bash
make docker-build-prod PLATFORM=linux/arm64
make docker-run-prod PLATFORM=linux/arm64
make docker-release-prod
```

### Using Act to test

```bash
colima start
export DOCKER_HOST=$(docker context inspect colima | jq -r '.[0].Endpoints.docker.Host')
act -j run-ai-sec --workflows .github/workflows/run_ai_sec_local.yaml -s GITHUB_TOKEN=<TOKEN>
```
