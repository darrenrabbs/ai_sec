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
- `--scanners trivy,checkov,tflint` chooses which scanners run. Scanners you leave out don't
  appear in the report. A chosen scanner that isn't installed shows as skipped, and an unknown
  name exits 2.
- Each skipped scanner gets a one-line install hint: the Homebrew command on macOS, the official
  install page elsewhere. The hint appears in the terminal, the HTML banner and the Action summary.
- `scripts/install-scanners.sh` installs all three scanners: with Homebrew on macOS, and on Linux
  with Trivy's and TFLint's official installers at the versions CI pins, plus pipx for Checkov.
  CI uses it.
- Project URLs on PyPI: Homepage, Source and Issues.

Changed
- The CLI is now `ai_sec run [PATH] [--out DIR] [--explain N] [--scanners LIST]`. The default output folder is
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

Container image and GitHub Action
- `Dockerfile`: `python:3.12-slim` with the ai_sec wheel, Trivy 0.77.0 and TFLint 0.66.0 copied
  from their official images, and `ENTRYPOINT ["ai_sec"]`. Checkov is optional
  (`--build-arg CHECKOV=1`). The old entrypoint script, config file and port are gone.
- `.github/actions/ai_sec`: runs the image on the workspace, uploads `report.html` and
  `report.json`, writes a job summary, and fails the job with `fail_on: critical|high|medium|low`.
  The `scanners` input is passed to `--scanners`.
  The cache, GitHub Pages deploy and `config_path` inputs are gone.
- `.github/workflows/container.yaml` builds and tests the image on every push, and pushes it to
  `ghcr.io/darrenrabbs/ai_sec` as `:<version>` and `:latest` on a `v*` tag.

## [0.2.1] - 2026-12-05

Not published separately; released as part of 0.2.2.

Report filters you can see.

- Severity chips now select: an "All" chip plus one per severity. Clicking a chip shows only that
  severity, and clicking it again, or "All", shows everything. Previously a click hid that severity.
- Scanner chips ("All scanners" plus one per scanner that ran) filter both the ranked and the
  unrated tables, and combine with the severity filter.
- A "Showing N of M findings" line updates on every click.
- The selected chip is filled and marked `aria-pressed="true"`. Chips have a hover state and a
  focus ring, and work from the keyboard.
- With JavaScript off, the chips are hidden and every row shows.

## [0.2.2] - 2026-12-08

Report restyle ([spec 9](docs/specs/009-report-style.md)).

- The report follows the new design: a header with a status badge per scanner, count tiles, and
  findings as cards (severity pill, title, `file:line` and folder, scanner tag and rule link), in
  light and dark themes.
- The count tiles are the severity filter: All, one per severity, and Unrated. The severity
  filter now applies to both sections, so HIGH hides unrated findings and Unrated hides ranked
  ones.
- The scanner filter is a segmented control in the "Ranked findings" header, and still applies to
  both sections. "Showing N of M findings", keyboard use and the no-JavaScript view are unchanged.
- When a filter hides every finding in a section, the section says "No findings match this
  filter" instead of showing an empty table.
- Scanner badges have a status dot: green ran, grey skipped, red failed. The banner for a scanner
  that didn't run stays.
- The Scanner column and click-to-sort are gone; each finding has a scanner tag instead.
- The page is called "ai_sec report" everywhere (it said "ai-sec report").
- A theme switch next to the title: Auto (the default, following the system), Light and Dark.
  The choice is remembered in the browser's local storage when it's available; otherwise the page
  stays on Auto. With JavaScript off there's no switch, and the page follows the system theme.
- `docs/report.png` is retaken from 0.2.2, in the dark theme.
