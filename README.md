# ai_sec

[![PyPI](https://img.shields.io/pypi/v/ai-sec)](https://pypi.org/project/ai-sec/)
[![CI](https://img.shields.io/github/actions/workflow/status/darrenrabbs/ai_sec/ci.yaml?branch=main&label=CI)](https://github.com/darrenrabbs/ai_sec/actions/workflows/ci.yaml?query=branch%3Amain)
[![Licence: MIT](https://img.shields.io/pypi/l/ai-sec)](https://github.com/darrenrabbs/ai_sec/blob/main/LICENSE)

For people already running Trivy, Checkov or TFLint who want one ranked, shareable report.

Run the infrastructure-as-code scanners you already have, and get one ranked list of what
they found: file, line, rule and severity. Optionally, AI explains the worst few in plain English.

ai_sec doesn't scan anything itself. It runs [Trivy](https://trivy.dev),
[Checkov](https://www.checkov.io) and [TFLint](https://github.com/terraform-linters/tflint)
(whichever are on your PATH) and merges their results.

![How ai_sec works: three scanners feed ai_sec, which writes report.html, report.json and the fail_on gate; AI explanations are optional](https://raw.githubusercontent.com/darrenrabbs/ai_sec/main/docs/how-it-works.svg)

![report.html for this repo's Terraform test fixture, in the dark theme: scanner badges, count tiles by severity, and the ranked findings with the scanner filter](https://raw.githubusercontent.com/darrenrabbs/ai_sec/main/docs/report.png)

## Install

### 1. No installs: Docker

```bash
docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/work" ghcr.io/darrenrabbs/ai_sec run .
```

The image has ai_sec, Trivy and TFLint, and runs as an unprivileged user; `--user` lets it write
the report to `ai_sec_report/` in the current folder.

### 2. GitHub Action

```yaml
- uses: actions/checkout@v7
- uses: darrenrabbs/ai_sec/.github/actions/ai_sec@v0.2.0
  with:
    path: infra              # default: the whole repository
    fail_on: high            # none (default), critical, high, medium or low
    scanners: trivy,tflint   # default: trivy,checkov,tflint (the image has no Checkov)
```

This runs the same image, uploads `report.html` and `report.json` as an artifact, and writes the
scanner lines, counts and top 10 to the job summary. With `fail_on`, the job fails when there is a
finding at that severity or above. For explanations, also pass `explain`, `openai_api_key` and
`ai_sec_model`.

### 3. pipx or uv, if you already have scanners

Python 3.11 or newer.

```bash
pipx install ai-sec        # or: uv tool install ai-sec
```

ai_sec needs at least one scanner. If you don't have any yet, start with Trivy, because it gives
every finding a severity:

```bash
brew install trivy         # other platforms: https://trivy.dev/docs/latest/getting-started/installation/
```

Checkov and TFLint are optional extras:

```bash
pipx install checkov                               # https://www.checkov.io/2.Basics/Installing%20Checkov.html
brew install --cask terraform-linters/tap/tflint   # https://github.com/terraform-linters/tflint#installation
```

Or install all three with [`scripts/install-scanners.sh`](https://github.com/darrenrabbs/ai_sec/blob/main/scripts/install-scanners.sh). It uses
Homebrew on macOS. On Linux it uses Trivy's and TFLint's official installers at the versions CI
uses, plus `pipx` for Checkov.

Without its AWS plugin (`tflint --init` with a `.tflint.hcl` that enables it), TFLint mostly
reports style issues.

## Run

```bash
ai_sec run .
```

This scans the current folder and writes `ai_sec_report/report.html` and `report.json`. Use
`--out DIR` to write somewhere else (inside or beside the scanned folder); that folder is never
scanned. Use `--scanners` to choose which scanners run, for example `--scanners trivy` or
`--scanners trivy,checkov`. Scanners you leave out don't appear in the report. Here is a run with
only Trivy installed, on this repo's test fixture (`ai_sec run tests/fixtures/terraform`):

```
ai_sec 0.2.0 scanning tests/fixtures/terraform
  trivy    0.76.2   ok: 12 findings, 69 passed
  checkov  skipped: checkov not found on PATH (install: brew install checkov)
  tflint   skipped: tflint not found on PATH (install: brew install --cask terraform-linters/tap/tflint)

CRITICAL 0  HIGH 8  MEDIUM 1  LOW 3  INFO 0  Unrated 0

Top 10 of 12 rated findings:
  HIGH      main.tf:9  AWS-0086  S3 Access block should block public ACL
  HIGH      main.tf:9  AWS-0087  S3 Access block should block public policy
  HIGH      main.tf:9  AWS-0091  S3 Access Block should Ignore Public ACL
  HIGH      main.tf:9  AWS-0093  S3 Access block should restrict public bucket to limit access
  HIGH      main.tf:9  AWS-0132  S3 encryption should use Customer Managed Keys
  HIGH      main.tf:21  AWS-0107  Security groups should not allow unrestricted ingress to SSH or RDP from any IP address.
  HIGH      main.tf:25  AWS-0028  aws_instance should activate session tokens for Instance Metadata Service.
  HIGH      main.tf:25  AWS-0131  Instance with unencrypted block device.
  MEDIUM    main.tf:9  AWS-0090  S3 Data should be versioned
  LOW       main.tf:9  AWS-0089  S3 Bucket Logging

Report: ai_sec_report/report.html (data: report.json)
```

### AWS CDK

```bash
cdk synth
ai_sec run cdk.out
```

The scanners read the CloudFormation templates that `cdk synth` writes, so findings point at the
generated template (for example `DemoStack.template.json`), not at your CDK code.

## What the output means

- **Scanner lines** show each scanner's version and whether it ran (`ok`), was `skipped`
  (not on PATH, with a one-line install hint), or `failed` (with its error). A scanner that couldn't parse a file has failed, and
  its findings from the other files are kept. The other scanners still run.
- **Rated findings** are ranked by severity (CRITICAL, HIGH, MEDIUM, LOW, INFO), then file and
  line. Fix from the top. Severities come from the scanners; TFLint's are mapped as error →
  MEDIUM, warning → LOW, notice → INFO.
- **Unrated (Checkov has no open-source severities)** is a separate list, sorted by file and
  line. Open-source Checkov doesn't rate its findings, so they are never mixed into the ranking.
  Run Trivy alongside Checkov to get severities.
- Findings from different scanners on the same line are listed next to each other, not merged.
- `report.html` is one self-contained file: open it offline, attach it to a PR or email it.
  - The scanner badges at the top show a green dot when a scanner ran, grey when it was skipped
    and red when it failed.
  - The count tiles (All, each severity, Unrated) filter by severity.
  - The scanner segments in the "Ranked findings" header filter by scanner, in both sections.
  - Findings stay in ranked order; there are no sortable columns.
  - The Auto, Light and Dark switch next to the title sets the theme. Auto follows your system,
    and the choice is remembered in the browser.
  - With JavaScript off, every finding shows, without the filters or the theme switch.
- The exit code is 0 when at least one of the chosen scanners is on PATH (even if it failed), and
  2 when none is or when `--scanners` names an unknown scanner.

## Optional: AI explanations

```bash
pipx install 'ai-sec[ai]'                 # or: uv tool install 'ai-sec[ai]'
export OPENAI_API_KEY=...                 # your key
export AI_SEC_MODEL=gpt-5.4-mini          # any chat model your endpoint offers; there is no default
export OPENAI_BASE_URL=http://localhost:11434/v1   # optional: any OpenAI-compatible endpoint, e.g. Ollama
ai_sec run .
```

ai_sec makes one request for the top 5 findings (`--explain N` to change it, `--explain 0` to turn
it off) and adds a short "risk, then fix" explanation to each. The top 3 are printed; all of them
are in the report. Explanations never change severity, order or counts. If anything goes wrong
(no extra, bad key, timeout after 60 seconds, unreadable reply) you get one warning line and the
report is written as usual.

**What is sent to the model:** for each of those findings, its rule ID, title, severity,
`file:line`, and up to 20 lines of the source file around that line. Nothing else is sent, and
nothing is sent unless both `OPENAI_API_KEY` and `AI_SEC_MODEL` are set.

## Not planned

- **A scanner written in Python.** Trivy, Checkov and TFLint already have the rules, and they
  keep them up to date.
- **Scanner binaries bundled in the package.** They would go out of date, and the installs would
  get big. The Docker image and the install script cover this.
- **Scanning with AI only.** Findings and severities come from the scanners. AI only explains
  them, and never changes what's found or how it's ranked.

## How this was built

0.2.0 is a specs-first, agent-assisted rebuild of 0.0.9: from 3,334 lines of Python to about 420,
with one runtime dependency (click). Each step was written as a spec with stop conditions, built,
and checked against real scanner runs, followed by an independent review. The specs are in
[docs/specs/](https://github.com/darrenrabbs/ai_sec/tree/main/docs/specs), and the write-up is at
https://darrenrabbitt.com/writing/ai-sec/.

## Third-party tools

ai_sec is [MIT](https://github.com/darrenrabbs/ai_sec/blob/main/LICENSE). The container image also bundles two scanners, and each keeps its own
licence:

- Trivy: [Apache-2.0](https://github.com/aquasecurity/trivy/blob/v0.77.0/LICENSE).
- TFLint: [MPL-2.0](https://github.com/terraform-linters/tflint/blob/v0.66.0/LICENSE), with some
  files under [BUSL-1.1](https://github.com/terraform-linters/tflint/blob/v0.66.0/LICENSE-BUSL).
  TFLint says its release binaries are covered by both.
