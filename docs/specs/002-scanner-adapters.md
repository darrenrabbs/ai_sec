# Spec 2: Scanner adapters and one ranked list

## Problem
`detect_infra_files()` picks one framework and stops at the first file it
recognises, so a mixed Terraform + CloudFormation repo loses findings (baseline:
8 of 23 reported). tfsec is deprecated. Checkov ships as a Python dependency.
Each scanner has its own model, processor and output shape, all routed by a
factory. Severity comes from GPT-4.

## Decision
One `Finding` and one small adapter per scanner. No framework detection.

```
Finding(scanner, rule_id, severity, file, line, title, link)
severity ∈ CRITICAL, HIGH, MEDIUM, LOW, INFO, or None (unrated)
file: relative to the scan root, no leading slash
```

Each adapter has a name, a `version()`, and a `run(root, exclude) -> list[Finding]`.
The executable is found with `shutil.which`; none of the scanners is a Python
dependency.

| Scanner | Command | Severity |
|---------|---------|----------|
| checkov | `checkov -d ROOT -o json --quiet --skip-path OUT` (all frameworks) | the `severity` field if set, otherwise unrated |
| trivy | `trivy config --format json --skip-dirs OUT ROOT` | native CRITICAL/HIGH/MEDIUM/LOW |
| tflint | `tflint --recursive --format json --chdir ROOT` | error→MEDIUM, warning→LOW, notice→INFO |

- Non-zero exit codes that mean "found issues" (checkov 1, tflint 2) are
  normal. A scanner has failed only when its stdout isn't valid JSON. A failed
  scanner is shown as `failed: <last stderr line>`, and the other scanners still
  run.
- A missing scanner is shown as `skipped: trivy not found on PATH`, followed by
  the scanner's install URL. If no scanner is found, exit 2 with that message
  for all three. Otherwise exit 0.
- Ranking: rated findings by severity, then file, then line. Unrated findings
  go in a separate section, "Unrated (Checkov has no open-source severities)",
  sorted by file and line, never mixed into the ranked list. Findings from
  different scanners on the same line end up next to each other, and are not
  merged.
- CLI: `ai_sec run [PATH] [--out DIR]`. `--out` defaults to `./ai_sec_report`
  and is excluded from the scan.
- Output: a terminal summary and `report.json`.
  - The terminal summary shows each scanner with its version and status, counts
    by severity, the top 10 rated findings as `SEV  file:line  rule  title`,
    then the unrated section heading with its count and the first 10 unrated
    findings, a one-line hint that Trivy gives severities, and the report path.
  - `report.json` holds the ai-sec version, the scan root, a timestamp, each
    scanner's `{name, version, status, message, count, passed}`, `findings`
    (rated, ranked) and `unrated` (sorted by file and line).
- Kubernetes, Dockerfile and anything else the scanners find comes through for
  free. It isn't advertised.
- Delete as listed in README: tfsec, Dash and `reporting/`, models, processors,
  the factory, framework detection, config, `export-config`, the old report
  writers, and the checkov, dash, dbc, pandas, pydantic, Jinja2 and PyYAML
  dependencies. Delete the AI path too; it comes back in spec 4. HTML is missing
  until spec 3; that's acceptable because nothing between specs ships.

## Cut / out of scope
Merging duplicates across scanners, suppression and baseline files, a
`--fail-on` threshold, SARIF output, and `tflint --init` plugin setup.

## Bad output
- Detecting frameworks in Python.
- Any severity not produced by the scanner or the fixed tflint table.
- Base classes or registries for three adapters.
- Swallowing scanner failures quietly.
- More code than the modules it replaces.

## Stop condition (real run)
Add `tests/fixtures/terraform` (S3 bucket, an SSH-open security group, an EC2
instance) and `tests/fixtures/mixed` (the same Terraform plus a CloudFormation
template). Use a fresh venv from the built wheel, with each scanner available
as a binary on PATH:
1. For each fixture, each scanner's finding count equals a direct run of that
   scanner with the same flags.
2. Every finding has a non-empty `file` that exists under the root, and
   `line >= 1`.
3. `mixed` has findings from both a `.tf` file and a `.yaml` file.
3a. With Checkov only, every finding is in `unrated` and `findings` is empty.
    With Trivy, `findings` is non-empty and sorted by severity.
4. With trivy removed from PATH, the scanner line reads `skipped: trivy not found
   on PATH`, the exit code is 0, and the other scanners' counts are unchanged.
   With no scanners, the exit code is 2.
5. Running the scan twice in a row gives the same counts (the report directory
   isn't scanned).
6. `wc -l src/ai_sec/**/*.py` is below 600.
