# Spec 6: Container image and GitHub Action

## Problem
The Dockerfile installs `ai_sec==0.0.9` and tfsec, and copies an entrypoint and a
config file for options that no longer exist. The Action passes `config_path`,
caches the old OpenAI response cache, deploys to GitHub Pages and reads a
`summary_report.json` that is no longer written. None of it works with 0.2.0,
and nothing builds or tests the image.

## Decision
- **Image** (`Dockerfile`, replacing the old one):
  - Base `python:3.12-slim`. ai_sec is installed from the wheel built earlier in
    the same workflow (`COPY dist/*.whl`), so the image is tested before the
    package reaches PyPI.
  - Trivy and TFLint are copied from their official images at pinned versions:
    `COPY --from=aquasec/trivy:<ver>` and
    `COPY --from=ghcr.io/terraform-linters/tflint:<ver>`.
  - Checkov is left out by default. A build argument adds it, and the workflow
    builds that variant once to report what it adds to the image size.
  - `ENTRYPOINT ["ai_sec"]`. No entrypoint script, no config file, no exposed
    port.
- **Action** (`.github/actions/ai_sec/action.yml`, composite):
  - Inputs:
    - `path`, default `.`;
    - `image`, default `ghcr.io/darrenrabbs/ai_sec:<version>`;
    - `fail_on`: `none`, `critical`, `high`, `medium` or `low`, default `none`;
    - `explain`, default `0`;
    - `openai_api_key` and `ai_sec_model`, both optional.
  - Steps:
    1. `docker run` the image on the workspace, writing to `ai_sec_report/`.
    2. Upload `report.html` and `report.json` with `actions/upload-artifact@v4`.
    3. Write a job summary: scanner lines, counts, top 10.
    4. Apply the `fail_on` gate by reading `report.json`. The gate is a few
       lines in the Action, not a CLI feature.
  - Inputs reach the scripts as environment variables, never interpolated into
    shell code.
  - Dropped: the cache step, the GitHub Pages deploy and `config_path`.
- **Workflow** (`.github/workflows/container.yaml`), on push and pull_request:
  - Build the wheel, then `docker build -t ai_sec:test .`.
  - Use the local Action with `image: ai_sec:test` on `tests/fixtures/terraform`
    and `tests/fixtures/mixed`.
  - On a `v*` tag only, push the image to GHCR as `:<version>` and `:latest`
    with `GITHUB_TOKEN` (`packages: write`).
- **Delete**, after checking each one:
  - `entrypoint.sh`, `entrypoint_dev.sh`, `Dockerfile.dev`,
    `docker-compose.yml`, `config/`;
  - the `run_ai_sec_linter.yaml` and `run_ai_sec_local.yaml` workflows.
- Remove the unused `LongID` lookup from the Trivy adapter: Trivy's JSON has no
  such field.

## Cut / out of scope
Publishing to PyPI, multi-arch images, image signing, Checkov in the default
image, SARIF upload, PR comments, and a `--fail-on` option in the CLI.

## Bad output
- An image built from PyPI instead of the wheel under test.
- Scanner versions that float (`latest`, or a download of the newest release).
- A gate that reads the terminal output instead of `report.json`.
- Secrets needed to build, test or run the Action without explanations.

## Stop condition (real run, in GitHub Actions)
1. `ci.yaml` is green on every Python × dependency combination.
2. The image builds; report its size.
3. The Action run on `tests/fixtures/terraform` reports the same Trivy count as
   `trivy config` run directly in the same job.
4. The artifact contains `report.html` and `report.json`, and the job summary
   shows the scanner lines and counts.
5. `fail_on: high` fails the job on the Terraform fixture; `fail_on: none`
   passes.
6. No secrets are needed for any of the above.
