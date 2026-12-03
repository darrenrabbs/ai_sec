# Spec 5: End-to-end tests, CI, README (0.2.0)

## Problem
The existing tests mock the scanners and test modules that are now gone. There
is no proof that a stranger can install the tool and get a useful result. The
README describes the old tool.

## Decision
- **Tests** run the installed `ai_sec` CLI as a subprocess against
  `tests/fixtures`, and check properties, not text:
  - finding count per scanner equals a direct scanner run;
  - every finding has a file and a line;
  - mixed has both `.tf` and `.yaml` findings;
  - a missing scanner gives `skipped` and exit 0, and no scanners gives exit 2;
  - with no key, the report is complete;
  - HTML row count equals JSON count;
  - finding text is escaped.

  Tests for a scanner that isn't installed are skipped locally. In CI every
  scanner is installed, so nothing is skipped.
- The tests for each earlier spec land with that spec. This spec wires them into
  CI.
- **Old tests:** mark `test_checkov.py`, `test_tflint.py` and the old
  `test_e2e.py` as `@pytest.mark.deprecated("remove: mocks scanners")`, then
  delete them once the new suite is green in CI.
- **CI:** one workflow.
  - Python: oldest and newest supported.
  - Dependencies: lowest (`uv pip install --resolution lowest-direct`) and
    highest.
  - Scanners: checkov via pipx, trivy and tflint from their official installers.
  - Steps: ruff, build the wheel, install it in a fresh venv, run the tests.
  - The AI test runs only when a repo secret is set.
- **Packaging:** set `requires-python = ">=3.11"`, since 3.10 is end of life.
  Use a hatchling (or poetry-core) build backend with lower bounds only. Version
  0.2.0, with a CHANGELOG entry listing what was cut and why.
- **README:** short and for a stranger.
  - `pipx install ai-sec`
  - install a scanner: Trivy first (it gives severities), then Checkov or
    TFLint as optional extras. Note that without its AWS plugin
    (`tflint --init` with a `.tflint.hcl`), TFLint mostly reports style issues.
  - the demo output in the README comes from a Trivy run
  - `ai_sec run .`
  - what the output means, including the Unrated section
  - `pipx install 'ai-sec[ai]'` and the three environment variables
  - what is sent to the model
- Write a note at the end of the CHANGELOG listing what the Dockerfile and the
  GitHub Action need, and don't build either.

## Cut / out of scope
The Docker image, the GitHub Action, coverage targets, mutation testing, and
pre-commit hooks.

## Bad output
- Mocked unit tests counted as proof.
- Version caps added to make CI pass.
- README sections for features that don't exist.

## Stop condition (real run)
1. In a clean container with only Python, pipx and one scanner, follow the README
   word for word from the built wheel. It gives a ranked list, with and without
   a key.
2. CI is green on all four Python × dependency combinations.
3. Total Python under `src/` is less than a fifth of the 3,334 lines in 0.0.9.
4. After this spec, an independent agent reviews against specs 1–5 and reports
   what's good and bad, and the findings get fixed.
