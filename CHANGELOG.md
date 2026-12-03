# Changelog

## [0.0.1] - 2024-10-25

Initial commit with changes

## [0.0.2] - 2024-10-26

styling updates

## [0.0.3] - 2024-12-24

Docker and api support

## [0.0.4] - 2024-12-26

Support for github actions

## [0.0.6] - 2024-12-26

Support for summary report

## [0.0.7] - 2024-12-28

Support for html reports using github actions

## [0.0.8] - 2024-12-29

Version 0.0.8: Fixed OpenAI rate-limit handling

## [0.0.9] - 2025-01-05

Version 0.0.9:
• Added JavaScript-based instant filtering by linter in the static HTML report.
Bug Fixes:
• Fixed ordering of issues by severity, ensuring critical issues appear first in the table.
• Addressed display inconsistencies for UNKNOWN and N/A severity rows.

## [0.1.0] - 2026-12-03

Installs and runs again.

- `openai` is imported only when `OPENAI_API_KEY` is set, so `ai_sec` no longer crashes at startup without it.
- Ported to the `openai>=1` client. Install it with the new `ai` extra: `pip install "ai-sec[ai]"`.
- Declared `pydantic>=2`, which was imported but undeclared.
- Removed `pytest-flask`, `ijson` and `aiofiles` from the runtime dependencies.
- Dependencies use lower bounds only.
- Added a build backend, so the sdist reports its real version.

## [0.2.0] - 2026-12-03

A rewrite down to one job: run the IaC scanners you have, merge their findings into one ranked
list, and optionally explain the worst few. About 450 lines of Python instead of 3,334.

Added
- Trivy support. Trivy gives severities, so it is the scanner to start with.
- One ranked list across Trivy, Checkov and TFLint, with Checkov's unrated findings in their own
  section instead of an AI-guessed severity.
- `report.html`: one self-contained file with no server, no CDN and no build step.
- `--explain N`: optional explanations for the top N findings from one call to any
  OpenAI-compatible endpoint (`pip install 'ai-sec[ai]'`, `OPENAI_API_KEY`, `AI_SEC_MODEL`).
- End-to-end tests that run the installed CLI against real scanners, and one CI workflow.

Changed
- The CLI is now `ai_sec run [PATH] [--out DIR] [--explain N]`. The default output folder is
  `./ai_sec_report`, and it is never scanned. It can't be the scanned folder or a parent of it.
- A scanner that reports a file it couldn't parse is shown as failed, not as a clean result.
- Scanners are found on PATH. Checkov is no longer a Python dependency.
- Mixed repositories are scanned completely; 0.0.9 stopped at the first framework it recognised.
- Python 3.11 or newer. Built with hatchling, developed with uv and just.
- The only runtime dependency is click. The `ai` extra adds `openai>=1.55.3` (older versions
  break with current httpx).

Removed, and why
- The Dash dashboard, its Flask API and the `--no-dash`, `--host`, `--port`, `--debug` and
  `--use-reloader` options: a server is too heavy for what is a static report.
- tfsec: deprecated upstream and folded into Trivy.
- AI-inferred severity: severity must come from the scanners.
- The OpenAI response cache in `~/.ai_sec`: one request per run doesn't need one.
- The YAML config file, `--config`, `export-config` and the colour settings: the scanners on PATH
  decide what runs, and `--out` is the only setting left.
- `--output json:path` and `summary_report.json`: replaced by `--out DIR` and one `report.json`.
- Passed checks listed as findings: the report lists problems only, with a passed count per scanner.
- Framework detection, the per-scanner models and processors, and the linter factory: each scanner
  is now one small adapter.
- Dependencies dash, dash-bootstrap-components, pandas, Jinja2, PyYAML, pydantic, checkov, ijson,
  aiofiles and pytest-flask.
- The dev container (`Dockerfile.dev`, `docker-compose.yml`, `entrypoint_dev.sh`), the Makefile and
  the old CI workflow's PyPI release job.

Not updated yet: the Docker image and the GitHub Action
- `Dockerfile` installs `ai_sec==0.0.9` and tfsec. It needs to install this version, Trivy instead
  of tfsec, and Checkov if wanted (Checkov no longer comes with the package). It also copies a
  `config/config.yaml` that no longer exists.
- `entrypoint.sh` passes `--config`, `--host`, `--port` and `--no-dash`, which are gone. It should
  run `ai_sec run "$INFRA_DIR" --out <dir>`.
- `.github/actions/ai_sec/action.yml` and the `run_ai_sec_*` workflows pass `config_path`, cache
  `~/.ai_sec/openai_cache.json`, read `reports/summary_report.json` and upload `reports/`. They need
  `--out`, `report.json` and `report.html` from that folder, `OPENAI_API_KEY` plus `AI_SEC_MODEL`
  for explanations, and the severity counts from `report.json`. The `fail_on_*` inputs have no
  equivalent in the CLI yet.
