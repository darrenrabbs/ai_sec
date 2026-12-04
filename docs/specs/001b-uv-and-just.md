# Spec 1b: uv and just

## Problem
The project builds with Poetry, and its tasks live in a Makefile that is mostly
Docker targets for the Dash dev container. It also lists targets that don't
exist (`clean`, `build`, `reinstall` and others). The dev dependencies include
tools nothing runs (black, flake8, pylint, mypy, bandit, safety), type stubs for
libraries the project doesn't use, and pytest-mock. `poetry.lock` was never
committed to the repo, so there's no lock file to work from.

## Decision
- Move `pyproject.toml` to a PEP 621 `[project]` table with the hatchling build
  backend. Keep the name `ai_sec`, version 0.1.0, the `src/` layout, the
  `ai_sec` console script and the `ai` extra.
- Runtime dependencies stay exactly as in spec 1.
- Dev dependencies go in `[dependency-groups] dev`: pytest and ruff only.
- Commit `uv.lock` for development. The sdist and wheel don't include it, and
  the published metadata has lower bounds only.
- Replace the Makefile with a justfile of at most 5 recipes: `lint`, `test`,
  `build`, `smoke` (install the built wheel in a fresh venv and scan
  `tests/terraform`), and `report` (open the latest `report.html`).
- `README-dev.md` shows `uv sync`, `just test` and `just smoke`.

## Cut / out of scope
The Makefile's Docker targets (the Dockerfile is out of scope until it's
updated), `.flake8`, `mypy.ini`, CI changes (spec 5) and the user README
(spec 5).

## Bad output
- Any change to runtime dependencies, version caps or a version bump.
- More than 5 recipes, or recipes that wrap a single command for no reason.
- CI changes.
- Any change under `src/`.

## Stop condition (real run)
1. `just build` produces ai_sec-0.1.0 as a wheel and an sdist. Each one,
   installed in a fresh `uv venv` on Python 3.10 and on the newest Python,
   reports version 0.1.0.
2. The wheel's `Requires-Dist` matches the spec 1 wheel, apart from formatting.
3. `just smoke` reports the same number of failed Checkov checks as
   `checkov -d tests/terraform --framework terraform`.
4. `just lint` and `just test` run. Their results are reported as they are;
   failures in code that spec 2 deletes aren't fixed here.
5. `git diff --stat` touches no file under `src/`.
