# Developer Guide: AI Sec Project

## Setup

Install [uv](https://docs.astral.sh/uv/) and [just](https://just.systems), then:

```bash
uv sync      # create .venv with the package and the dev tools (pytest, ruff)
just test    # run the tests
just smoke   # build the wheel, install it in a fresh venv, scan tests/fixtures/terraform
```

`just --list` shows the other recipes: `lint`, `build` and `report` (opens the
latest `report.html`).

The Makefile and its Docker targets are gone. The Dockerfile is kept but not
updated yet.

## Using Act to test

```bash
colima start
export DOCKER_HOST=$(docker context inspect colima | jq -r '.[0].Endpoints.docker.Host')
act -j run-ai-sec --workflows .github/workflows/run_ai_sec_local.yaml -s GITHUB_TOKEN=<TOKEN>
```
