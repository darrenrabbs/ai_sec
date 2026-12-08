# ai-sec specs

This is the record of how ai_sec 0.2.0 was built from 0.0.9, one spec at a time.
Specs 1–8 are done. The baseline and the delete list below describe 0.0.9 as it
was then, not the current code.

The tool does one job: run the IaC scanners you already have, merge what they
find into one ranked list (file, line, rule, severity), and optionally explain
the worst few in plain English.

Build the specs in order, one at a time. After each one: install the built wheel
into a fresh venv, scan `tests/fixtures/terraform` and `tests/fixtures/mixed` (spec 1 uses the existing `tests/terraform`; spec 2 adds the fixtures),
open the HTML report (from spec 3 on), and check the spec's stop condition.

| # | Spec | Ships as |
|---|------|----------|
| 1 | [It installs and runs](001-installs-and-runs.md) | 0.1.0 |
| 1b | [uv and just](001b-uv-and-just.md) | — |
| 2 | [Scanner adapters and one ranked list](002-scanner-adapters.md) | — |
| 3 | [Static HTML report](003-static-report.md) | — |
| 4 | [Optional AI explanations](004-ai-explanations.md) | — |
| 5 | [End-to-end tests, CI, README](005-tests-ci-readme.md) | 0.2.0 |
| 6 | [Container image and GitHub Action](006-container-and-action.md) | image 0.2.0 |
| 7 | [Final polish](007-final-polish.md) | 0.2.0 |
| 8 | [Report filters you can see](008-report-filters.md) | 0.2.1 |
| 9 | [Report restyle](009-report-style.md) | 0.2.2 |

## Baseline: 0.0.9 from PyPI, fresh venv, 3 Dec 2026

Python 3.13, `pip install ai-sec==0.0.9`, checkov 3.4.14 (pulled in as a
dependency). tflint, trivy and tfsec were not on PATH.

| Step | Result |
|------|--------|
| `ai_sec --help` | Crashes: `No module named 'openai'`. Every command fails, because the import chain reaches `openai` at startup. |
| `pip install openai` (3.63.0) | Crashes: `No module named 'openai.error'` (pre-1.0 API). |
| `pip install "openai<1"` | Runs. |
| `pip download --no-binary :all: ai-sec==0.0.9` | The sdist's metadata says version `0.0.0`, so pip rejects it. Only the wheel installs. |
| `ai_sec run <tf> --no-dash`, no key | 26 rows: 15 failed checks, all severity `UNKNOWN`, plus 11 passed checks listed as findings with severity `N/A`. File paths have a leading `/`. Links are empty. The report is written inside the scanned folder (`./reports`). |
| Same folder, `checkov` directly | 15 failed checks, `severity: null` on every one. Open-source Checkov has no severities; they come only with a Prisma Cloud API key. That is why 0.0.9 asked GPT-4 for one. |
| `ai_sec run <tf + cfn> --no-dash` | Detects only `cloudformation` (first file found) and reports 8 findings. Checkov finds 23 (15 Terraform + 8 CloudFormation). The 15 Terraform findings are silently dropped. |
| Missing tflint / tfsec | Logged as `ERROR ... is not installed`, mixed in with INFO log lines; the run continues. |
| Default `ai_sec run .` | Starts a blocking Dash server on :8050 with the reloader forced on (`--use-reloader` is a flag that defaults to True, so it can't be turned off). |

Size today: 3,334 lines of Python, 818 lines of CSS/JS (642 of them custom
Dash CSS). Runtime dependencies: Jinja2, PyYAML, aiofiles, checkov, click, dash,
dash-bootstrap-components, ijson, pandas, pytest-flask, all with caret caps.
openai and pydantic are imported but not declared.

## Decisions (approved 3 Dec 2026)

1. **Unrated findings get their own section.** Checkov has no open-source
   severities. Rated findings are ranked first. Below them comes a separate,
   clearly labelled section, "Unrated (Checkov has no open-source severities)",
   sorted by file and line. This applies in the terminal, in JSON (as a separate
   `unrated` list) and in HTML. Trivy is the first scanner the README
   recommends, and the demo uses Trivy.
2. **TFLint levels map to the common scale** as error→MEDIUM, warning→LOW,
   notice→INFO. This is a fixed table. The README notes that without its AWS
   plugin, TFLint mostly reports style issues.
3. **No de-duplication across scanners.** Findings from different scanners on
   the same file and line sit next to each other.
4. **Python floor goes to 3.11 in spec 5.** Spec 1 keeps `>=3.10`.

The † items in the delete list are confirmed by reading each one before it is
deleted.

## Delete list

Read from the 0.0.9 wheel and the repo listing. Files marked † are stored only
in iCloud, so I haven't read them; I'll confirm each one after the move before
deleting it.

### Modules (src/ai_sec)

| Path | Lines | Why |
|------|------:|-----|
| `reporting/` (dashboard, callbacks, components, app_layout, api, base, data_loader, assets/*, bugfixes.txt) | 1,322 + 667 CSS/JS | Dash dashboard is scrapped; replaced by one static HTML file (spec 3). `api.py` is a Flask blueprint only the dashboard uses. `bugfixes.txt` is notes. |
| `linters/tfsec.py`, `models/tfsec_model.py`, `processor/tfsec_processor.py` | 223 | tfsec is deprecated and folded into Trivy. |
| `models/` (checkov, tflint) | 192 | pydantic models for the scanners' raw output. Adapters read the JSON straight into one `Finding` dataclass. |
| `processor/` (checkov, tflint, lint, ai) | 229 | Existed to attach AI severity and context to each finding. Severity now comes from the scanners, and explanations are one batched call. |
| `ai_assist/issue_handler.py` | 172 | Pre-1.0 openai API, hard-coded `gpt-4`, one call per finding, AI-guessed severity, disk cache in `~/.ai_sec`. Replaced by a small `explain.py` (spec 4). |
| `lint_factory.py` | 78 | Framework→linter routing. Scanners now find frameworks themselves. |
| `utils/infra_utils.py` (`detect_infra_files`) | 62 | Stops at the first file it recognises (drops findings in mixed repos) and matches the word "provider" in any `.json`. Not needed once scanners scan everything. |
| `utils/linter_checker.py` | 40 | Runs `--version` as a separate check. Folded into each adapter's `version()`. |
| `utils/config_utils.py` | 25 | Dead: never imported, and duplicates `config.py`. |
| `utils/file_utils.py` | 73 | Dead: never imported. |
| `utils/report_generator.py`, `report_summary.py`, `report_to_html.py`, `resources/custom_styles.css`, `resources/report.js` | 290 + 151 | Three report writers plus a separate summary file. Replaced by one JSON writer and one HTML writer. |
| `config.py`, `resources/config.yaml`, `export-config` command, `~/.ai_sec/` | 77 | A YAML file to enable linters and set colours. Scanners on PATH decide what runs; `--out` is the only setting left. |

### Features and CLI flags

| Cut | Why |
|-----|-----|
| Interactive Dash dashboard; `--no-dash`, `--host`, `--port`, `--debug`, `--use-reloader` | Heavy, and a server for what is a static report. |
| AI-inferred severity | Severity must come from the scanners. |
| OpenAI response cache | One call per run doesn't need a cache. |
| Configurable colour scheme | Not worth a config file. |
| `--output json:path`, `--config` | Replaced by `--out DIR`, which writes `report.json` and `report.html`. |
| `summary_report.json` | Folded into `report.json`. |
| Passed checks in the output | They were listed as `N/A` findings. The report lists problems only, with a count of passed checks in the summary. |

### Dependencies

| Dependency | Why |
|-----|-----|
| checkov | Becomes an external CLI found on PATH, like the other scanners. It is also the bulk of the install. |
| dash, dash-bootstrap-components, pandas | Dashboard only. |
| pytest-flask | A test plugin shipped as a runtime dependency. |
| ijson, aiofiles | Never imported. |
| Jinja2 | One small template; `string.Template` + `html.escape` is enough. |
| PyYAML | No config file. |
| pydantic (undeclared) | Models removed. |
| openai | Moves to the `ai` extra, `openai>=1`. |
| Dev: black, flake8, pylint, mypy, bandit, safety, types-boto3, types-requests, pytest-mock | Ruff replaces the first three. There is no boto3 or requests to type. Without mocks, pytest-mock goes. mypy, bandit and safety are kept only if you want them. |

Runtime dependencies after spec 4: `click`. Optional: `openai>=1`.

### Repo files (confirm after the move †)

| Path | Why |
|------|-----|
| `j2.out`, `res.out`, `res2.json`, `kub_test2.json`, `checkov.orig` | Scratch output from old runs (100–380 KB each). |
| `requirements.txt` (136 KB) | Looks like a full `pip freeze`. `pyproject.toml` is the source of truth. |
| `output/`, `path/`, `reports/`, `dist/`, `config/`, `infra/` (empty) | Generated output, old builds and empty folders. |
| `.history/`, `.lh/` | VS Code Local History (about 1,800 files). Add both to `.gitignore`. |
| `Dockerfile.dev`, `docker-compose.yml`, `entrypoint_dev.sh`, `README-dev.md` | Dev-container setup for the Dash app. |
| `frontend.md`, `todo.txt` | Notes on the dashboard front end; superseded by these specs. |
| `tests/test_tfsec.py`, `tests/test_api.py` | Test removed code. |
| `tests/test_checkov.py`, `test_tflint.py`, `test_e2e.py` † | Mark `deprecated` for removal in spec 5, once real end-to-end tests replace them. |

Kept but **not updated** (out of scope; will need changes later):
`Dockerfile`, `entrypoint.sh`, `.github/actions/ai_sec/action.yml`,
`.github/workflows/run_ai_sec_*.yaml`. All of them will need tfsec swapped for
trivy, `--output json:path` changed to `--out DIR`, and the scanners installed
in the image, because checkov no longer comes with the package.
