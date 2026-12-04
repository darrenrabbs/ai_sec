# Development tasks. Run `just --list` to see them.

lint:
    uv run ruff check

test:
    uv run pytest

build:
    rm -rf dist
    uv build

# Install the built wheel into a fresh venv and scan tests/fixtures/terraform with it.
smoke: build
    #!/usr/bin/env bash
    set -euo pipefail
    venv=$(mktemp -d)/venv
    uv venv -q "$venv"
    trap 'rm -rf "$(dirname "$venv")"' EXIT
    uv pip install -q -p "$venv/bin/python" dist/*.whl
    PATH="$venv/bin:$PATH" ai_sec run tests/fixtures/terraform --out build/smoke >/dev/null
    "$venv/bin/python" -c 'import json; [print(s["name"], s["status"], s["count"]) for s in json.load(open("build/smoke/report.json"))["scanners"]]'

# Open the most recent report.html.
report:
    python3 -m webbrowser "file://$(ls -t build/smoke/report.html */report.html 2>/dev/null | head -1 | xargs realpath)"
