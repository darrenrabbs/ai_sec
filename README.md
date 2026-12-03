# ai_sec

Run the infrastructure-as-code scanners you already have, and get one ranked list of what
they found: file, line, rule and severity. Optionally, AI explains the worst few in plain English.

ai_sec doesn't scan anything itself. It runs [Trivy](https://trivy.dev),
[Checkov](https://www.checkov.io) and [TFLint](https://github.com/terraform-linters/tflint)
(whichever are on your PATH) and merges their results.

## Install

Python 3.11 or newer.

```bash
pipx install ai-sec        # or: uv tool install ai-sec
```

Then install at least one scanner. Start with Trivy, because it gives every finding a severity:

```bash
brew install trivy         # other platforms: https://trivy.dev/docs/latest/getting-started/installation/
```

Checkov and TFLint are optional extras:

```bash
pipx install checkov       # https://www.checkov.io/2.Basics/Installing%20Checkov.html
```

For TFLint, follow https://github.com/terraform-linters/tflint#installation.

Without its AWS plugin (`tflint --init` with a `.tflint.hcl` that enables it), TFLint mostly
reports style issues.

## Run

```bash
ai_sec run .
```

This scans the current folder and writes `ai_sec_report/report.html` and `report.json`. Use
`--out DIR` to write somewhere else (inside or beside the scanned folder); that folder is never
scanned. Here is a run with Trivy on
this repo's test fixture (`ai_sec run tests/fixtures/terraform`):

```
ai_sec 0.2.0 scanning tests/fixtures/terraform
  trivy    0.76.2   ok: 12 findings, 69 passed
  checkov  skipped: checkov not found on PATH (install: https://www.checkov.io/2.Basics/Installing%20Checkov.html)
  tflint   skipped: tflint not found on PATH (install: https://github.com/terraform-linters/tflint#installation)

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

## What the output means

- **Scanner lines** show each scanner's version and whether it ran (`ok`), was `skipped`
  (not on PATH), or `failed` (with its error). A scanner that couldn't parse a file has failed, and
  its findings from the other files are kept. The other scanners still run.
- **Rated findings** are ranked by severity (CRITICAL, HIGH, MEDIUM, LOW, INFO), then file and
  line. Fix from the top. Severities come from the scanners; TFLint's are mapped as error →
  MEDIUM, warning → LOW, notice → INFO.
- **Unrated (Checkov has no open-source severities)** is a separate list, sorted by file and
  line. Open-source Checkov doesn't rate its findings, so they are never mixed into the ranking.
  Run Trivy alongside Checkov to get severities.
- Findings from different scanners on the same line are listed next to each other, not merged.
- `report.html` is one self-contained file: open it offline, attach it to a PR or email it.
  Click a severity to filter, or a column heading to sort.
- The exit code is 0 when at least one scanner is on PATH (even if it failed), and 2 when none is.

## In GitHub Actions

```yaml
- uses: actions/checkout@v7
- uses: darrenrabbs/ai_sec/.github/actions/ai_sec@v0.2.0
  with:
    path: infra            # default: the whole repository
    fail_on: high          # none (default), critical, high, medium or low
```

This runs the `ghcr.io/darrenrabbs/ai_sec` image (ai_sec with Trivy and TFLint), uploads
`report.html` and `report.json` as an artifact, and writes the scanner lines, counts and top 10 to
the job summary. With `fail_on`, the job fails when there is a finding at that severity or above.
For explanations, also pass `explain`, `openai_api_key` and `ai_sec_model`.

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
