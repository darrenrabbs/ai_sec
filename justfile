# Development tasks. Run `just --list` to see them.

lint:
    uv run ruff check

test:
    uv run pytest

build:
    rm -rf dist
    uv build

# Install the built wheel into a fresh venv and scan tests/terraform with it.
smoke: build
    #!/usr/bin/env bash
    set -euo pipefail
    venv=$(mktemp -d)/venv
    uv venv -q "$venv"
    uv pip install -q -p "$venv/bin/python" dist/*.whl
    rm -rf build/smoke && mkdir -p build/smoke && cd build/smoke
    PATH="$venv/bin:$PATH" ai_sec run ../../tests/terraform --no-dash 2>/dev/null
    "$venv/bin/python" - <<'PY'
    import json
    report = json.load(open("reports/report.json"))
    for scanner, rows in report["linters"].items():
        failed = [r for r in rows if isinstance(r, dict) and r.get("Severity") != "N/A"]
        print(f"{scanner}: {len(failed)} findings")
    print("report: build/smoke/reports/report.html")
    PY

# Open the most recent report.html.
report:
    python3 -m webbrowser "file://$(ls -t build/smoke/*/report.html */report.html 2>/dev/null | head -1 | xargs realpath)"
