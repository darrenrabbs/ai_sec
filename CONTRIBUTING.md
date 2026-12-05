# Contributing

## Setup

Install [uv](https://docs.astral.sh/uv/) and [just](https://just.systems), then:

```bash
uv sync      # create .venv with the package and the dev tools (pytest, ruff)
just test    # run the tests
just smoke   # build the wheel, install it in a fresh venv, scan tests/fixtures/terraform
```

`just --list` shows the other recipes: `lint`, `build` and `report` (opens the
latest `report.html`).

The tests run the real scanners. A test whose scanner isn't on PATH is skipped;
[scripts/install-scanners.sh](scripts/install-scanners.sh) installs all three.

The image (`Dockerfile`) installs the wheel from `dist/`, so run `uv build` first;
`.github/workflows/container.yaml` builds and tests it with the Action in
`.github/actions/ai_sec`.

## How changes are made

Each change starts as a spec in [docs/specs/](docs/specs/): write a new one, or
extend an existing one, in the same shape (Problem, Decision, Cut, Bad output,
Stop condition). The stop conditions are checked against real runs before the
change is merged, and anything skipped is written down.

## Tests against a real model

The explanation tests that call a model are skipped unless the `ai` extra is
installed and both `OPENAI_API_KEY` and `AI_SEC_MODEL` are set. Read the key
inline, in the same command, so it never lands in your shell history, a file or
a commit:

```bash
uv sync --extra ai
OPENAI_API_KEY="$(<command that prints your key>)" AI_SEC_MODEL=gpt-5.4-mini \
  uv run pytest -rs tests/test_explain.py
```

Never commit a key or a `.env` file. CI runs this test only when the
`OPENAI_API_KEY` repository secret is set.

## Releasing

1. Bump `version` in `pyproject.toml` and add a `CHANGELOG.md` entry; merge to
   main with CI and Container green.
2. Build and check: `rm -rf dist && uv build && uvx twine check dist/*`.
3. Publish with a PyPI token scoped to this project only, read inline:
   `UV_PUBLISH_TOKEN="$(<command that prints the token>)" uv publish`.
4. Tag the release commit with an annotated tag and push it:
   `git tag -a vX.Y.Z -m "ai_sec X.Y.Z" && git push origin vX.Y.Z`.
5. The tag runs the Container workflow. Its `publish` job checks that the tag
   matches the wheel's version, then pushes `ghcr.io/darrenrabbs/ai_sec:X.Y.Z`
   and `:latest`.
