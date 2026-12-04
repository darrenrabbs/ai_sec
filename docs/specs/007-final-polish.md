# Spec 7: Final polish (0.2.0)

## Problem
Every run tries all three scanners, and there's no way to leave one out. A
skipped scanner points to a web page even on macOS, where one `brew install`
would do. PyPI shows no project links. The README starts with pipx, which
assumes you already have the scanners, and it has no picture of the report.

## Decision
- **`--scanners`**: a comma-separated list, default `trivy,checkov,tflint`.
  - Scanners you leave out don't appear anywhere: not in the terminal, the JSON
    or the HTML.
  - A chosen scanner that isn't installed still shows as `skipped`.
  - An unknown name exits 2 and lists the valid names.
  - If none of the chosen scanners is installed, the exit code is 2, as it is
    today.
  - The Action gets a matching `scanners` input, passed straight through.
- **Install hints**: each `skipped` line ends with a one-line hint, chosen by
  `platform.system()`. On macOS it's `brew install <name>`; on Linux and
  everywhere else it's the scanner's official install page. The hint is part of
  the scanner's message, so the HTML banner and the Action summary show the same
  text.
- **pyproject.toml**: add `[project.urls]` with Homepage
  (https://darrenrabbitt.com/writing/ai-sec/), Source and Issues.
- **README**:
  - One line under the title on who it's for.
  - Install options, in this order:
    1. Docker, no installs needed: `docker run`.
    2. The GitHub Action, with `fail_on` and `scanners`.
    3. pipx or uv, for people who already have scanners.
  - A screenshot of `report.html` from the Terraform fixture, saved in `docs/`.
  - Document `--scanners`.
  - A CDK note: run `cdk synth`, then `ai_sec run cdk.out`.
  - A closing "Not planned" list.
- **`scripts/install-scanners.sh`**, only if it fits in 30 lines:
  - On macOS, Homebrew.
  - On Linux, Trivy's and TFLint's official installers pinned to the versions
    CI uses, plus Checkov via pipx.
  - CI installs its scanners with this script, so the Linux path is tested and
    there's one place that sets the versions.

## Cut / out of scope
A version bump, a tag, publishing to PyPI, a sixth `just` recipe, and anything
not listed above.

## Bad output
- Hiding a scanner that was asked for but is missing.
- Version caps or pins added to make tests pass.
- Piping an unpinned script into a shell.
- A README that describes anything that doesn't work.

## Stop condition (real runs, plus CI)
1. With all three scanners installed,
   `ai_sec run tests/fixtures/terraform --scanners trivy` reports only Trivy, in
   the terminal, the JSON and the HTML. Its count equals Trivy's count in a full
   run. This is an end-to-end test.
2. `--scanners nope` exits 2 and lists the valid names.
3. With Trivy removed from PATH, `--scanners trivy,checkov` shows Trivy as
   skipped, with the install hint, and still reports Checkov's findings.
4. In `container.yaml`, a step runs the Action with `scanners: trivy`, and its
   report contains only Trivy.
5. `twine check` passes, and the wheel's metadata shows the three project URLs.
6. Every command in the README has been run once and worked. Commands that can't
   run locally are covered in CI.
7. The CI and Container workflows are green on the PR and, after the merge, on
   main.
